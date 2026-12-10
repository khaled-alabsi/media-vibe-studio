"""Speak an animation with Zyphra's ZONOS3-Mini (Apache-2.0) in one of its 27 stock voices, or in a voice copied from a saved
sound, with a mood given as emotion numbers.

The model runs in a small web server of its own, which the voice server starts as a child process the first time a line is
asked for and ends when it ends: Zyphra's MLX server (`python -m zonos3_mlx`) on a Mac with Apple silicon, and the program's
`model_server/zonos3_cuda_server.py` on a computer with an NVIDIA card. Both take the same request. First line spoken
downloads the model's files and Zyphra's server code (58 MB) into `narration.zonos3.sourceDir`: on a Mac the model's GGUF files
(1.2 GB) into `narration.zonos3.modelDir`, on an NVIDIA card its PyTorch files (10.3 GB) into `narration.zonos3.cudaModelDir`."""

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
from models.server_launch_settings import ServerLaunchSettings
from models.speech_request import SpeechRequest
from services import chatterbox_speech_service
from services import memory_release_service
from services import model_endpoint_client
from services import model_fetch_service
from services import saved_voice_service
from services import stock_voice_service
from services import voice_personality_service

# `model_server/` is the repository's folder beside `src/`, found once the repository's folder is on the path
sys.path.append(str(config.PLAYBOOK_ROOT))

from model_server import device_service  # noqa: E402

ZONOS3_ENGINE = "zonos3"                                      # the engine name this voice is spoken under
SEED = 7                                                      # the same line comes out the same, so the cache holds
MLX_BACKEND = "mlx"                                           # a Mac with Apple silicon: Zyphra's MLX server
CUDA_BACKEND = "cuda"                                         # a computer with an NVIDIA card: `model_server/zonos3_cuda_server.py`
MLX_READY_LINE = "Uvicorn running on"
CUDA_READY_LINE = "ZONOS3 CUDA server ready"                  # the words `model_server/zonos3_cuda_server.py` prints when it is up
CUDA_SERVER_PATH = config.PLAYBOOK_ROOT / "model_server" / "zonos3_cuda_server.py"
CUDA_REVISION = "2921b8821772b0bd10a04456863d21abf9d2f283"   # the release of the Hugging Face repository the PyTorch files come from
# the files of that release a stock or copied voice needs (10.3 GB), at their paths in the repository
CUDA_FILE_LIST = ("autoencoder/generator.pt",
                  "autoencoder/heads/keep2_plain/config_full_unfreezeall_mr_drop30_4x10.json",
                  "autoencoder/heads/keep2_plain/step_0050000.pt",
                  "lm/zonos3_mini/model.pth",
                  "lm/zonos3_mini/params.json",
                  "lm/zonos3_mini/text_rows/pause_tokens_s5000.json",
                  "lm/zonos3_mini/text_rows/pause_tokens_s5000.pt",
                  "lm/zonos3_mini/tokenizer/superbpe8192.json",
                  "registries/codec_registry.json",
                  "registries/codec_registry_keep2_plain.json",
                  "registries/silence_frame_opus_dual_3n_600k_sched600k_r4096_step600000.json",
                  "registries/speaker_encoder_registry.json",
                  "speaker_encoders/ownmect_s2/ckpt_0037.pth")
CUDA_LM_FOLDER = "lm/zonos3_mini"
SERVER_LOG_PATH = config.PLAYBOOK_ROOT / ".cache" / "zonos3-server.log"   # what the child server printed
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
    ready_line: str                                           # the words of its output that say it is up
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


def find_backend() -> str:
    """Give me `mlx` on a Mac with Apple silicon and `cuda` on a computer with an NVIDIA card; no other computer speaks with
    ZONOS3-Mini."""

    backend = device_service.detect_device().backend
    if backend not in (MLX_BACKEND, CUDA_BACKEND):
        raise Zonos3Unavailable("ZONOS3-Mini runs on a Mac with Apple silicon or on a computer with an NVIDIA card, and this "
                                "computer has neither: set another voice")

    return backend


def find_cuda_model_dir() -> Path:
    """Give me the Hugging Face cache folder of ZONOS3-Mini's PyTorch files: `narration.zonos3.cudaModelDir`, or
    `assets/downloaded/models/zonos3-mini/hf`."""

    configured = config.settings.narration.zonos3.cuda_model_dir

    return Path(configured) if configured else config.MODELS_DIR / "zonos3-mini" / "hf"


def find_cuda_snapshot_dir() -> Path:
    """Give me the folder of the release inside the cache folder, where the PyTorch files lie at their paths in the
    repository."""

    repository_folder = "models--" + config.settings.narration.zonos3.repository.replace("/", "--")

    return find_cuda_model_dir() / "hub" / repository_folder / "snapshots" / CUDA_REVISION


def find_cuda_python() -> Path:
    """Give me the Python that holds ZONOS3's packages for an NVIDIA card: `narration.zonos3.cudaPython`, or the one
    `scripts/setup_zonos3_cuda.py` makes in `assets/downloaded/models/zonos3-mini/venv`."""

    configured = config.settings.narration.zonos3.cuda_python
    if configured:
        python_path = Path(configured)
    else:
        python_name = "Scripts/python.exe" if sys.platform == "win32" else "bin/python"
        python_path = config.MODELS_DIR / "zonos3-mini" / "venv" / python_name
    if not python_path.is_file():
        raise Zonos3Unavailable(f"ZONOS3-Mini on an NVIDIA card needs a Python with its packages, and {python_path} is not "
                                f"there: run `python scripts/setup_zonos3_cuda.py`, or set `narration.zonos3.cudaPython` to "
                                f"such a Python")

    return python_path


def find_controls(mood: str,
                  personality: str = "") -> dict[str, float]:
    """Give me the emotion numbers ZONOS3-Mini is given for `mood`, from `narration.zonos3.moods` (none for `neutral`), or from
    the voice personality `personality` for the moods it sets."""

    mood_dict = voice_personality_service.find_zonos3_moods(personality=personality)
    if mood not in mood_dict:
        raise Zonos3Unavailable(f"ZONOS3-Mini has no emotion numbers for the mood {mood!r}: set "
                                f"`narration.zonos3.moods.{mood}` in playbook.default.json; set: {sorted(mood_dict)}")

    return mood_dict[mood]


def build_request_body(request: SpeechRequest) -> dict:
    """Give me the body of a `POST /v2/generate` to the ZONOS3-Mini server for the request's text in its voice (a stock voice,
    or `clone:<name>` for a saved sound) and mood of its voice personality (the default table for none). The request's
    `controls`, when given, are the line's own emotion numbers in place of the mood's; its `seed` replaces the program's own;
    its `control_spans` put numbers on some words (each `{start, end, controls}` by character place). The request's `steer`, else
    the voice personality's, else `narration.zonos3.steer`, sets how the numbers are released over the line (`steer_hold`,
    `steer_onset_seconds`, `steer_ramp_seconds`); with none of them set, none is sent."""

    zonos_settings = config.settings.narration.zonos3
    body = {"text": request.text, "language": LANGUAGE_CODE_DICT.get(request.language, request.language), "stream": False,
            "format": "wav", "seed": SEED if request.seed is None else request.seed}
    if saved_voice_service.is_clone_voice(request.voice):
        try:
            sound_path = saved_voice_service.find_saved_voice_path(voice=request.voice)
        except saved_voice_service.SavedVoiceError as missing:
            raise Zonos3Unavailable(str(missing)) from missing
        body["speaker_audio_base64"] = base64.b64encode(sound_path.read_bytes()).decode("ascii")
        body["speaker_mode"] = zonos_settings.clone_mode
    else:
        voice_id = stock_voice_service.find_stock_voice_id(engine=ZONOS3_ENGINE, voice=request.voice)
        if voice_id is None:
            raise Zonos3Unavailable(f"ZONOS3-Mini has no voice {request.voice!r}: use a stock voice's id or first name, or "
                                    f"`clone:<name>` for a saved sound")
        body["speaker_embedding_id"] = voice_id
    if request.controls is not None:
        line_controls = request.controls
    else:
        line_controls = find_controls(mood=request.mood, personality=request.personality)
    if line_controls:
        body["controls"] = line_controls
    if request.control_spans:
        body["control_spans"] = request.control_spans
    steer = request.steer if request.steer is not None else voice_personality_service.find_zonos3_steer(
        personality=request.personality)
    if steer is not None:
        # Zyphra's "steer then hold": a number left out is the server's own default for it
        for field, value in (("steer_hold", steer.hold), ("steer_onset_seconds", steer.onset_seconds),
                             ("steer_ramp_seconds", steer.ramp_seconds)):
            if value is not None:
                body[field] = value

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


def fetch_cuda_files_if_missing() -> None:
    """Fetch the model's PyTorch files and Zyphra's server code that this machine does not hold yet, the files laid out as a
    Hugging Face cache holds them so the model finds them with no network."""

    zonos_settings = config.settings.narration.zonos3
    snapshot_dir, source_dir = find_cuda_snapshot_dir(), find_source_dir()
    model_fetch_service.fetch_repository_files(repository=zonos_settings.repository,
                                               file_name_list=list(CUDA_FILE_LIST),
                                               target_dir=snapshot_dir,
                                               revision=CUDA_REVISION)
    reference_path = snapshot_dir.parents[1] / "refs" / "main"
    if not reference_path.is_file():
        reference_path.parent.mkdir(parents=True, exist_ok=True)
        reference_path.write_text(CUDA_REVISION, encoding="utf-8")
    if not (source_dir / "model" / "src" / "zonos3").is_dir():
        model_fetch_service.fetch_archive(url=zonos_settings.source_url, target_dir=source_dir)


def build_mlx_launch(port: int) -> ServerLaunchSettings:
    """Give me what starts Zyphra's MLX server on `port`, on the GGUF files and the source folder."""

    source_dir = find_source_dir()
    environment = dict(os.environ, PYTHONPATH=os.pathsep.join([str(source_dir / "model" / "src"),
                                                               str(source_dir / "servers" / "mlx" / "src")]))
    command = [sys.executable, "-m", "zonos3_mlx", str(find_model_dir() / BACKBONE_FILE), "--host", "127.0.0.1",
               "--port", str(port), "--tts-default-voices-dir", str(source_dir / "assets" / "default_voices")]

    return ServerLaunchSettings(command=command, environment=environment, working_dir=source_dir, ready_line=MLX_READY_LINE)


def build_cuda_launch(port: int) -> ServerLaunchSettings:
    """Give me what starts the program's ZONOS3-Mini server for an NVIDIA card on `port`, in the Python that holds the
    model's packages, with the model's files found in the cache folder and no network."""

    source_dir, cuda_model_dir = find_source_dir(), find_cuda_model_dir()
    environment = dict(os.environ, PYTHONPATH=str(source_dir / "model" / "src"), HF_HOME=str(cuda_model_dir),
                       HF_HUB_CACHE=str(cuda_model_dir / "hub"), HF_HUB_OFFLINE="1", PYTHONIOENCODING="utf-8",
                       PYTHONUNBUFFERED="1")
    command = [str(find_cuda_python()), str(CUDA_SERVER_PATH), "--host", "127.0.0.1", "--port", str(port),
               "--lm-dir", str(find_cuda_snapshot_dir() / CUDA_LM_FOLDER),
               "--steer-bundle", str(source_dir / "assets" / "steering" / "studio_bundle_mect60k_x10.json"),
               "--default-voices-dir", str(source_dir / "assets" / "default_voices")]

    return ServerLaunchSettings(command=command, environment=environment, working_dir=source_dir, ready_line=CUDA_READY_LINE)


def _find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.bind(("127.0.0.1", 0))

        return probe.getsockname()[1]


def _copy_server_output(server: _RunningServer,
                        log_path: Path) -> None:
    """Copy the server's output into `log_path` line by line, and settle the server's start at its ready line or its end."""

    try:
        with log_path.open(mode="w", encoding="utf-8") as log_file:
            for line in server.process.stdout:
                try:
                    log_file.write(line)
                    log_file.flush()
                except OSError:
                    pass                      # keep draining the pipe: a full pipe would freeze the server
                if server.ready_line in line:
                    server.is_ready = True
                    server.settled_event.set()
    finally:
        server.settled_event.set()           # a log file that cannot be written must not leave the start waiting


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


def is_zonos3_loaded() -> bool:
    """Is the ZONOS3-Mini server this process started running?"""

    return _running_server is not None and _running_server.process.poll() is None


def _are_files_fetched() -> bool:
    if find_backend() == CUDA_BACKEND:
        return all((find_cuda_snapshot_dir() / name).is_file() for name in CUDA_FILE_LIST)

    return (all((find_model_dir() / Path(name).name).is_file() for name in MODEL_FILE_LIST)
            and (find_source_dir() / "servers" / "mlx").is_dir())


def load_zonos3() -> None:
    """Start the ZONOS3-Mini server now, so its next line starts at once; Zonos3Unavailable when this computer holds no
    files of the model yet (the first line spoken fetches them, and loading never does)."""

    if not _are_files_fetched():
        raise Zonos3Unavailable("ZONOS3-Mini's files are not on this computer yet: the first line spoken with it fetches them")
    find_server_url()


def release_zonos3() -> None:
    """End the ZONOS3-Mini server this process started and free the memory it holds."""

    stop_server()
    memory_release_service.release_unused_memory()


def _start_server() -> _RunningServer:
    """Start the ZONOS3-Mini server this computer can run (Zyphra's on a Mac, the program's on an NVIDIA card) on the model's
    files and wait until it says it is ready."""

    backend = find_backend()
    port = _find_free_port()
    if backend == CUDA_BACKEND:
        launch = build_cuda_launch(port=port)             # first: a missing Python is said before 10.3 GB are fetched
        fetch_cuda_files_if_missing()
        needs_hint = "it needs the packages `python scripts/setup_zonos3_cuda.py` installs"
    else:
        fetch_files_if_missing()
        launch = build_mlx_launch(port=port)
        needs_hint = "it needs the model's packages: `pip install -e \".[host]\"`"
    process = subprocess.Popen(args=launch.command, env=launch.environment, cwd=launch.working_dir, stdout=subprocess.PIPE,
                               stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
    server = _RunningServer(process=process, port=port, ready_line=launch.ready_line, settled_event=threading.Event())
    log_path = SERVER_LOG_PATH
    log_path.parent.mkdir(parents=True, exist_ok=True)
    threading.Thread(target=_copy_server_output, kwargs={"server": server, "log_path": log_path}, daemon=True).start()
    server.settled_event.wait(timeout=SERVER_START_LIMIT_S)
    if not server.is_ready:
        process.kill()
        raise Zonos3Unavailable(f"the ZONOS3-Mini server did not come up (see {log_path}); {needs_hint}")
    atexit.register(stop_server)

    return server


def find_server_url() -> str:
    """Give me the address of the ZONOS3-Mini server, started now when none runs."""

    global _running_server
    with _start_lock:
        if _running_server is None or _running_server.process.poll() is not None:
            _running_server = _start_server()

        return f"http://127.0.0.1:{_running_server.port}"


def speak_zonos3(request: SpeechRequest) -> tuple[np.ndarray, int]:
    """Give me the request's animation spoken by ZONOS3-Mini in its voice and mood of its voice personality (the default
    table for none) as mono samples and their rate; a speed other than 1.0 is applied afterwards, since the model has none.
    The request's `controls`, `seed` and `control_spans` are the line's own numbers, seed and word spans
    ("build_request_body")."""

    body = build_request_body(request=request)
    endpoint = ModelEndpointSpec(base_url=find_server_url(), api_key_env="", timeout_s=REQUEST_TIMEOUT_S)
    try:
        wav = model_endpoint_client.send_json_for_bytes(endpoint=endpoint, path="v2/generate", body=body)
    except ModelEndpointError as refused:
        raise Zonos3Unavailable(f"Zyphra's server refused the line: {refused}") from refused
    samples, sample_rate = soundfile.read(file=io.BytesIO(wav), dtype="float32")
    if samples.ndim > 1:
        samples = samples.mean(axis=1)
    if request.speed != 1.0:
        samples = chatterbox_speech_service.apply_speech_speed(samples=samples, sample_rate=int(sample_rate),
                                                               speed=request.speed)

    return samples, int(sample_rate)
