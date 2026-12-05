"""Speak an animation with Zyphra's ZONOS3-Mini (Apache-2.0) in one of its 27 stock voices, or in a voice copied from a saved
sound, with a mood given as emotion numbers.

The model runs in Zyphra's own MLX server (a small web server, `python -m zonos3_mlx`), which the voice server starts as a
child process the first time a line is asked for and ends when it ends. First line spoken downloads the model's files (1.2
GB) into `narration.zonos3.modelDir` and Zyphra's server code (58 MB) into `narration.zonos3.sourceDir`."""

from __future__ import annotations

import atexit
import base64
import io
import os
import socket
import subprocess
import sys
import threading
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import soundfile

import config
from models.model_endpoint import ModelEndpointSpec
from models.model_endpoint_errors import ModelEndpointError
from services import chatterbox_speech_service
from services import model_endpoint_client
from services import model_fetch_service
from services import saved_voice_service
from services import stock_voice_service
from services import voice_personality_service

ZONOS3_ENGINE = "zonos3"                                      # the engine name this voice is spoken under
SEED = 7                                                      # the same line comes out the same, so the cache holds
SERVER_READY_LINE = "Uvicorn running on"
SERVER_START_LIMIT_S = 300                                    # loading the model took 10 s; the limit covers a slow disk
REQUEST_TIMEOUT_S = 600
SERVER_STOP_LIMIT_S = 60
MODEL_FILE_LIST = ("gguf/backbone-ptq.gguf", "gguf/zac-keep2.gguf", "gguf/spk-encoder.gguf", "gguf/steer.gguf")
REFERENCE_FILE_LIST = ("gguf/zac-encoder.gguf", "gguf/ssl-teacher.gguf")   # copying a voice by `reference` needs these too
MODEL_FOLDER = "gguf/"                                        # the folder of the model's files in Zyphra's repository
BACKBONE_FILE = "backbone-ptq.gguf"
# our language code -> Zyphra's text normalisation language; any other code is passed on as it is (`de`, `es`, `tr`)
LANGUAGE_CODE_DICT = {"en": "en_us", "fr": "fr_fr", "pt": "pt_br", "zh": "cmn"}


class Zonos3Unavailable(RuntimeError):
    """ZONOS3-Mini cannot speak this line: the message says why in plain words."""


@dataclass
class _RunningServer:
    """Zyphra's server as this process started it: its process, its address and what its output said."""

    process: subprocess.Popen
    port: int
    is_ready: bool = False
    settled_event: threading.Event | None = None              # set when the ready line came, or the output ended


_running_server: _RunningServer | None = None
_start_lock = threading.Lock()


def find_model_dir() -> Path:
    """Give me the folder of ZONOS3-Mini's GGUF files: `narration.zonos3.modelDir`, or
    `assets/downloaded/models/zonos3-mini/gguf`."""

    configured = config.settings.narration.zonos3.model_dir

    return Path(configured) if configured else config.MODELS_DIR / "zonos3-mini" / "gguf"


def find_source_dir() -> Path:
    """Give me the folder of Zyphra's server code and stock voices: `narration.zonos3.sourceDir`, or
    `assets/downloaded/models/zonos3-mini/src`."""

    configured = config.settings.narration.zonos3.source_dir

    return Path(configured) if configured else config.MODELS_DIR / "zonos3-mini" / "src"


def find_controls(mood: str,
                  personality: str = "") -> dict[str, float]:
    """Give me the emotion numbers ZONOS3-Mini is given for `mood`, from `narration.zonos3.moods` (none for `neutral`), or from
    the voice personality `personality` for the moods it sets."""

    mood_dict = voice_personality_service.find_zonos3_moods(personality=personality)
    if mood not in mood_dict:
        raise Zonos3Unavailable(f"ZONOS3-Mini has no emotion numbers for the mood {mood!r}: set "
                                f"`narration.zonos3.moods.{mood}` in playbook.default.json; set: {sorted(mood_dict)}")

    return mood_dict[mood]


def build_request_body(text: str,
                       language: str,
                       voice: str,
                       mood: str,
                       personality: str = "",
                       controls: dict[str, float] | None = None,
                       seed: int | None = None,
                       control_spans: list[dict] | None = None) -> dict:
    """Give me the body of a `POST /v2/generate` to Zyphra's server for `text` in `voice` (a stock voice, or `clone:<name>`
    for a saved sound) and `mood` of the voice personality `personality` (the default table for none). `controls`, when given,
    are the line's own emotion numbers in place of the mood's; `seed` replaces the program's own; `control_spans` put numbers
    on some words (each `{start, end, controls}` by character place)."""

    zonos_settings = config.settings.narration.zonos3
    body = {"text": text, "language": LANGUAGE_CODE_DICT.get(language, language), "stream": False, "format": "wav",
            "seed": SEED if seed is None else seed}
    if saved_voice_service.is_clone_voice(voice):
        try:
            sound_path = saved_voice_service.find_saved_voice_path(voice=voice)
        except saved_voice_service.SavedVoiceError as missing:
            raise Zonos3Unavailable(str(missing)) from missing
        body["speaker_audio_base64"] = base64.b64encode(sound_path.read_bytes()).decode("ascii")
        body["speaker_mode"] = zonos_settings.clone_mode
    else:
        voice_id = stock_voice_service.find_stock_voice_id(engine=ZONOS3_ENGINE, voice=voice)
        if voice_id is None:
            raise Zonos3Unavailable(f"ZONOS3-Mini has no voice {voice!r}: use a stock voice's id or first name, or "
                                    f"`clone:<name>` for a saved sound")
        body["speaker_embedding_id"] = voice_id
    line_controls = controls if controls is not None else find_controls(mood=mood, personality=personality)
    if line_controls:
        body["controls"] = line_controls
    if control_spans:
        body["control_spans"] = control_spans

    return body


def fetch_files_if_missing() -> None:
    """Fetch the model's GGUF files and Zyphra's server code that this machine does not hold yet."""

    zonos_settings = config.settings.narration.zonos3
    model_dir, source_dir = find_model_dir(), find_source_dir()
    file_name_list = list(MODEL_FILE_LIST)
    if zonos_settings.clone_mode == "reference":
        file_name_list.extend(REFERENCE_FILE_LIST)
    model_fetch_service.fetch_repository_files(repository=zonos_settings.repository,
                                               file_name_list=file_name_list,
                                               target_dir=model_dir,
                                               folder_in_repository=MODEL_FOLDER)
    if not (source_dir / "servers" / "mlx").is_dir():
        model_fetch_service.fetch_archive(url=zonos_settings.source_url, target_dir=source_dir)


def _find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.bind(("127.0.0.1", 0))

        return probe.getsockname()[1]


def _copy_server_output(server: _RunningServer,
                        log_path: Path) -> None:
    """Copy the server's output into `log_path` line by line, and settle the server's start at its ready line or its end."""

    with log_path.open(mode="w", encoding="utf-8") as log_file:
        for line in server.process.stdout:
            log_file.write(line)
            log_file.flush()
            if SERVER_READY_LINE in line:
                server.is_ready = True
                server.settled_event.set()
    server.settled_event.set()


def stop_server() -> None:
    """End the child server this process started, if one runs."""

    global _running_server
    server, _running_server = _running_server, None
    if server is None or server.process.poll() is not None:
        return
    server.process.terminate()
    try:
        server.process.wait(timeout=SERVER_STOP_LIMIT_S)
    except subprocess.TimeoutExpired:
        server.process.kill()


def _start_server() -> _RunningServer:
    """Start Zyphra's server on the model's files and wait until it says it is ready."""

    fetch_files_if_missing()
    source_dir = find_source_dir()
    port = _find_free_port()
    environment = dict(os.environ, PYTHONPATH=os.pathsep.join([str(source_dir / "model" / "src"),
                                                               str(source_dir / "servers" / "mlx" / "src")]))
    command = [sys.executable, "-m", "zonos3_mlx", str(find_model_dir() / BACKBONE_FILE), "--host", "127.0.0.1",
               "--port", str(port), "--tts-default-voices-dir", str(source_dir / "assets" / "default_voices")]
    process = subprocess.Popen(args=command, env=environment, cwd=source_dir, stdout=subprocess.PIPE,
                               stderr=subprocess.STDOUT, text=True)
    server = _RunningServer(process=process, port=port, settled_event=threading.Event())
    log_path = config.PLAYBOOK_ROOT / ".cache" / "zonos3-server.log"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    threading.Thread(target=_copy_server_output, kwargs={"server": server, "log_path": log_path}, daemon=True).start()
    server.settled_event.wait(timeout=SERVER_START_LIMIT_S)
    if not server.is_ready:
        process.kill()
        raise Zonos3Unavailable(f"Zyphra's server did not come up (see {log_path}); it needs the model's packages: "
                                f"`pip install -e \".[host]\"`")
    atexit.register(stop_server)

    return server


def find_server_url() -> str:
    """Give me the address of Zyphra's server, started now when none runs."""

    global _running_server
    with _start_lock:
        if _running_server is None or _running_server.process.poll() is not None:
            _running_server = _start_server()

        return f"http://127.0.0.1:{_running_server.port}"


def speak_zonos3(text: str,
                 voice: str,
                 speed: float,
                 language: str,
                 mood: str,
                 personality: str = "",
                 controls: dict[str, float] | None = None,
                 seed: int | None = None,
                 control_spans: list[dict] | None = None) -> tuple[np.ndarray, int]:
    """Give me the animation spoken by ZONOS3-Mini in `voice` and `mood` of the voice personality `personality` (the default
    table for none) as mono samples and their rate; a speed other than 1.0 is applied afterwards, since the model has none.
    `controls`, `seed` and `control_spans` are the line's own numbers, seed and word spans ("build_request_body")."""

    body = build_request_body(text=text, language=language, voice=voice, mood=mood, personality=personality,
                              controls=controls, seed=seed, control_spans=control_spans)
    endpoint = ModelEndpointSpec(base_url=find_server_url(), api_key_env="", timeout_s=REQUEST_TIMEOUT_S)
    try:
        wav = model_endpoint_client.send_json_for_bytes(endpoint=endpoint, path="v2/generate", body=body)
    except ModelEndpointError as refused:
        raise Zonos3Unavailable(f"Zyphra's server refused the line: {refused}") from refused
    samples, sample_rate = soundfile.read(file=io.BytesIO(wav), dtype="float32")
    if samples.ndim > 1:
        samples = samples.mean(axis=1)
    if speed != 1.0:
        samples = chatterbox_speech_service.apply_speech_speed(samples=samples, sample_rate=int(sample_rate), speed=speed)

    return samples, int(sample_rate)
