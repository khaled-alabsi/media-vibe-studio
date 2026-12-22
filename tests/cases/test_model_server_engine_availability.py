"""The speech engines that need something set up first (Pocket TTS Turkish: its model downloaded, Ming: its program named in the
settings, Nano: its server running) are listed as not available with the reason, and a speech request for them is HTTP 503
`model_not_available`. Pocket never downloads its model on a request. Every model and server is a stand-in: nothing is loaded
and nothing is downloaded."""

from __future__ import annotations

import os
import socket
import sys
import tempfile
import time
import types
from pathlib import Path

import numpy as np

from support import harness
from support import model_server_fakes

import config
from cli import serve_models_command
from model_server import http_server
from model_server.host_handles import HostHandles
from models.host_device import HostDeviceSpec
from models.model_endpoint import ModelEndpointSpec
from models.model_endpoint_errors import ModelEndpointError
from services import model_endpoint_client
from services import ming_speech_service
from services import nano_speech_service
from services import pocket_speech_service
from services import tts_service
from services import velvet_speech_service

TURKISH_REVISION = "0123456789abcdef"
MODEL_FILE_LIST = ["config.yaml", "model.safetensors", "tokenizer.model"]
FROM_PRETRAINED_CALL_LIST: list = []                          # the `source` each stand-in Turkish model was loaded from


def _build_hub(is_downloaded: bool) -> str:
    """Give me a Hugging Face folder that holds the Turkish Pocket model, or nothing when it is not `is_downloaded`."""

    hub_dir = Path(tempfile.mkdtemp()) / "hub"
    hub_dir.mkdir()
    if is_downloaded:
        repository_dir = hub_dir / "models--wite-tech--pocket-tts-turkish"
        (repository_dir / "refs").mkdir(parents=True)
        (repository_dir / "refs" / "main").write_text(TURKISH_REVISION, encoding="utf-8")
        snapshot_dir = repository_dir / "snapshots" / TURKISH_REVISION
        (snapshot_dir / "voices").mkdir(parents=True)
        for name in MODEL_FILE_LIST:
            (snapshot_dir / name).write_bytes(b"x")
        (snapshot_dir / "voices" / "female_1.wav").write_bytes(b"x")

    return str(hub_dir)


def _from_pretrained_stand_in(source=None, **keywords):
    FROM_PRETRAINED_CALL_LIST.append(source)

    return types.SimpleNamespace(sample_rate=24000, generate=lambda text, voice, emotion, seed: np.zeros(100, dtype=np.float32))


class _PocketMachine:
    """The Turkish Pocket model's folder (`hub_dir`) and its package, a stand-in that writes down where it was loaded from,
    put in the places the program reads and put back by `restore`."""

    def __init__(self,
                 is_downloaded: bool) -> None:
        self.saved_hub_dir = pocket_speech_service.HUB_CACHE_DIR
        self.saved_module = sys.modules.get("pocket_tts_turkish")
        pocket_speech_service.HUB_CACHE_DIR = _build_hub(is_downloaded=is_downloaded)
        sys.modules["pocket_tts_turkish"] = types.SimpleNamespace(
            TurkishTTS=types.SimpleNamespace(from_pretrained=_from_pretrained_stand_in))
        pocket_speech_service._load_pocket.cache_clear()
        FROM_PRETRAINED_CALL_LIST.clear()

    def restore(self) -> None:
        pocket_speech_service.HUB_CACHE_DIR = self.saved_hub_dir
        if self.saved_module is None:
            sys.modules.pop("pocket_tts_turkish", None)
        else:
            sys.modules["pocket_tts_turkish"] = self.saved_module
        pocket_speech_service._load_pocket.cache_clear()


def _set_nano_url(url: str | None) -> str | None:
    """Make Nano's server address `url` (None: the program's own), and give me the address that was set before."""

    before = os.environ.get(nano_speech_service.NANO_URL_ENV)
    if url is None:
        os.environ.pop(nano_speech_service.NANO_URL_ENV, None)
    else:
        os.environ[nano_speech_service.NANO_URL_ENV] = url

    return before


def _find_closed_url() -> str:
    """Give me a server address on this machine where nothing listens."""

    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]

    return f"http://127.0.0.1:{port}/v1"


def test_pocket_that_is_not_downloaded_says_so_and_a_request_never_downloads_it_defect():
    # Defect: a speech request for Pocket TTS Turkish on a machine that never downloaded it made the model server fetch the
    # whole model (442 MB) from Hugging Face, and the model list called it available.
    # Fix: the model is read from the models folder only, a missing one is `not available` with its reason, and a request
    # for it is refused without a download.
    machine = _PocketMachine(is_downloaded=False)
    try:
        reason = pocket_speech_service.find_unavailable_reason()
        refusal = ""
        try:
            pocket_speech_service.speak_pocket(text="Merhaba.", voice="female_1", mood="calm")
        except pocket_speech_service.PocketUnavailable as refused:
            refusal = str(refused)
        download_list = list(FROM_PRETRAINED_CALL_LIST)
    finally:
        machine.restore()
    harness.check("the reason says the model is not downloaded and names its repository",
                  reason is not None and "not downloaded" in reason and pocket_speech_service.MODEL_REPOSITORY in reason,
                  str(reason))
    harness.check("a request is refused with the same reason", refusal == reason, refusal)
    harness.check("the model was never asked for from the internet", download_list == [], str(download_list))


def test_pocket_that_is_downloaded_is_loaded_from_its_folder_in_the_models_folder():
    machine = _PocketMachine(is_downloaded=True)
    try:
        reason = pocket_speech_service.find_unavailable_reason()
        samples, sample_rate = pocket_speech_service.speak_pocket(text="Merhaba.", voice="female_1", mood="calm")
        source_list = list(FROM_PRETRAINED_CALL_LIST)
    finally:
        machine.restore()
    harness.check("a downloaded model has no reason", reason is None, str(reason))
    harness.check("it speaks", len(samples) == 100 and sample_rate == 24000, f"{len(samples)} {sample_rate}")
    harness.check("it was loaded from a folder of the models folder, not by its repository name",
                  len(source_list) == 1 and Path(str(source_list[0])).is_dir(), str(source_list))


def test_ming_that_is_not_set_up_says_which_settings_to_fill_and_a_request_gives_the_same_sentence_defect():
    # Defect: the model list called Ming available on a machine whose settings name no program for it.
    # Fix: the list gives the reason the engine itself gives when it is asked to speak.
    saved = config.settings.narration
    try:
        config.settings.narration = saved.model_copy(update={"ming": config.MingSettings(voices={"kawaii": "x"})})
        reason = ming_speech_service.find_unavailable_reason(ming_settings=config.settings.narration.ming)
        refusal = ""
        try:
            tts_service.ENGINES["ming"](text="Hello.", voice="kawaii", speed=1.0, language="en", mood="calm")
        except tts_service.NarrationUnavailable as refused:
            refusal = str(refused)
        config.settings.narration = saved.model_copy(update={"ming": config.MingSettings(python="p", repository_dir="r")})
        set_up_reason = ming_speech_service.find_unavailable_reason(ming_settings=config.settings.narration.ming)
    finally:
        config.settings.narration = saved
    harness.check("not set up: the reason names both settings and the file",
                  reason is not None and "narration.ming.python" in reason and "narration.ming.repositoryDir" in reason
                  and "playbook.local.json" in reason, str(reason))
    harness.check("the engine refuses a line with the same sentence", refusal.removeprefix("NarrationUnavailable: ") == reason,
                  refusal)
    harness.check("with both settings named it can run", set_up_reason is None, str(set_up_reason))


def test_nano_whose_server_does_not_answer_says_where_to_start_it_without_waiting_defect():
    # Defect: the model list called Nano available while its server on port 8793 was not running, and a request ended in
    # HTTP 500 "Connection refused".
    # Fix: the list asks the configured address with a short timeout and says the server does not answer.
    closed_url = _find_closed_url()
    open_server = model_server_fakes.build_json_server(status=200, answer={"object": "list", "data": []})
    saved_url = _set_nano_url(url=None)
    try:
        with model_server_fakes.serving(open_server):
            _set_nano_url(url=open_server.build_url())
            answering_reason = nano_speech_service.find_unavailable_reason()
        _set_nano_url(url=closed_url)
        started = time.monotonic()
        silent_reason = nano_speech_service.find_unavailable_reason()
        seconds = time.monotonic() - started
    finally:
        _set_nano_url(url=saved_url)
    harness.check("a server that answers has no reason", answering_reason is None, str(answering_reason))
    harness.check("a server that does not answer is named with its address and how to start it",
                  silent_reason is not None and closed_url in silent_reason and "serve-nano" in silent_reason,
                  str(silent_reason))
    harness.check("the check took under 3 seconds", seconds < 3.0, f"{seconds:.2f} s")


def test_a_speech_engine_this_machine_cannot_run_is_listed_not_available_and_a_request_for_it_is_refused_with_503_defect():
    # Defect: a request for Ming, Nano or Pocket on a machine that cannot run it ended in HTTP 500 `server_error` after the
    # server had tried.
    # Fix: the request is HTTP 503 `model_not_available` with the reason, in the one error shape, and no engine is called.
    reason = "Ming-3.0-tts is not set up on this machine: set `narration.ming.python`"
    call_list: list = []

    def speak(request):
        call_list.append(request.engine)

        return np.zeros(10, dtype=np.float32), 24000

    handles = HostHandles(speech_engine_name_list=["kokoro", "ming"], speak=speak,
                          find_unavailable_reason={"ming": reason}.get)
    server = http_server.build_model_server(host="127.0.0.1", port=0, handles=handles, device=HostDeviceSpec("cpu", "cpu"))
    server.log = lambda line: None
    body = {"model": "ming", "voice": "kawaii", "input": "Hello.", "language": "en", "response_format": "wav"}
    with model_server_fakes.serving(server):
        endpoint = ModelEndpointSpec(base_url=f"http://127.0.0.1:{server.server_address[1]}/v1", api_key_env="", timeout_s=10)
        listed = model_endpoint_client.get_json(endpoint=endpoint, path="models")
        try:
            model_endpoint_client.send_json_for_bytes(endpoint=endpoint, path="audio/speech", body=body)
            refused = None
        except ModelEndpointError as refusal:
            refused = refusal
        model_endpoint_client.send_json_for_bytes(endpoint=endpoint, path="audio/speech", body={**body, "model": "kokoro"})
    entry_by_id = {entry["id"]: entry for entry in listed["data"]}
    harness.check("the list says Ming is not available, with the reason",
                  entry_by_id["ming"]["available"] is False and entry_by_id["ming"]["unavailable_reason"] == reason,
                  str(entry_by_id["ming"]))
    harness.check("the request is HTTP 503 and says the model cannot run on this machine, with the reason",
                  refused is not None and refused.status == 503 and "cannot run on this machine" in str(refused)
                  and reason in str(refused), str(refused))
    harness.check("only the engine that can run was called", call_list == ["kokoro"], str(call_list))


def test_velvet_whose_package_is_missing_says_which_package_and_where_it_is_pinned_defect():
    # Defect: the model list called Velvet available on a machine whose environment lacked `velvet_tts`, and every line
    # ended in HTTP 500 "No module named 'velvet_tts'".
    # Fix: the list asks whether the package can be imported and names it with the file that pins it.
    saved_package = velvet_speech_service.VELVET_PACKAGE
    velvet_speech_service.VELVET_PACKAGE = "velvet_tts_missing_stand_in"
    try:
        missing_reason = serve_models_command._find_unavailable_reason(model_id="velvet", backend="cuda")
    finally:
        velvet_speech_service.VELVET_PACKAGE = saved_package
    velvet_speech_service.VELVET_PACKAGE = "json"                # a package every Python has
    try:
        present_reason = velvet_speech_service.find_unavailable_reason()
    finally:
        velvet_speech_service.VELVET_PACKAGE = saved_package
    harness.check("a missing package is named with the file that pins it",
                  missing_reason is not None and "velvet_tts_missing_stand_in" in missing_reason
                  and "requirements-host.txt" in missing_reason,
                  str(missing_reason))
    harness.check("an installed package gives no reason", present_reason is None, str(present_reason))


def test_the_serve_models_command_asks_each_engine_whether_it_can_run_here():
    saved_narration = config.settings.narration
    machine = _PocketMachine(is_downloaded=False)
    saved_url = _set_nano_url(url=_find_closed_url())
    config.settings.narration = saved_narration.model_copy(update={"ming": config.MingSettings()})
    try:
        reason_by_model = {model: serve_models_command._find_unavailable_reason(model_id=model, backend="mlx")
                           for model in ("pocket", "ming", "nano", "kokoro")}
    finally:
        config.settings.narration = saved_narration
        machine.restore()
        _set_nano_url(url=saved_url)
    harness.check("Pocket, Ming and Nano each give a reason, and Kokoro none",
                  all(reason_by_model[model] for model in ("pocket", "ming", "nano")) and reason_by_model["kokoro"] is None,
                  str(reason_by_model))
