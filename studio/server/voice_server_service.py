"""The voice server the studio starts by itself: when the settings name no server for speech and this computer has the
voice packages, the studio runs `mvs serve-models` beside itself and sends its voices there, so the fast preview speaks
with no server started by hand. The program itself still runs no model (ARCHITECTURE.md): the voices stay a server."""

from __future__ import annotations

import importlib.util
import socket
import subprocess
import sys
from pathlib import Path

import repo_paths

VOICE_PACKAGE = "kokoro_onnx"                 # the package the model server speaks Kokoro with; only a computer with the host extras has it
DEFAULT_VOICE_PORT = 8791                     # `mvs serve-models`' own default port


def is_port_answering(port: int) -> bool:
    """Tell me whether a program listens on `port` of this computer."""

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.settimeout(1.0)
        return probe.connect_ex(("127.0.0.1", port)) == 0


def name_voice_server(config_module,
                      url: str) -> None:
    """Name the studio's voice server for speech, and for writing down what the voice said (`mvs serve-models` serves a
    speech-to-text model too) unless the settings already name a server for that."""

    config_module.settings.providers.speech.url = url
    if not config_module.settings.providers.transcription.url:
        config_module.settings.providers.transcription.url = url


def start_voice_server(config_module,
                       endpoints: list,
                       log_file: Path,
                       port: int = DEFAULT_VOICE_PORT) -> tuple[subprocess.Popen | None, str]:
    """Give me the voice server the studio started (None when it started none) and one plain line saying where the
    voices come from. A server named in the settings is used as it is; a program already on `port` is taken for a
    voice server the person started; with no voice package nothing starts, and the line says the preview cannot speak."""

    if endpoints:
        return None, f"Voices: the server named in the settings, {endpoints[0].base_url}"
    url = f"http://127.0.0.1:{port}/v1"
    if is_port_answering(port):
        name_voice_server(config_module=config_module, url=url)
        return None, f"Voices: the server already running on port {port}"
    if importlib.util.find_spec(VOICE_PACKAGE) is None:
        return None, ("Voices: none. This computer has no voice package and the settings name no voice server, "
                      "so the fast preview cannot speak")
    log_file.parent.mkdir(parents=True, exist_ok=True)
    with log_file.open("ab") as log:
        process = subprocess.Popen([sys.executable, str(repo_paths.D2V_DIR / "main.py"), "serve-models", "--port", str(port)],
                                   cwd=repo_paths.D2V_DIR, stdout=log, stderr=subprocess.STDOUT)
    name_voice_server(config_module=config_module, url=url)
    return process, f"Voices: started the voice server on port {port} (its log: {log_file})"
