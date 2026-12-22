"""The voice server the studio starts by itself: when the settings name no server for speech but the folder of the model
server mvs-sp (`modelServer.directory`), the studio runs it beside itself and sends its voices there, so the fast preview
speaks with no server started by hand. The program itself still runs no model (ARCHITECTURE.md): the voices stay a server."""

from __future__ import annotations

import socket
import subprocess
from pathlib import Path

from services import model_server_process_service


def is_port_answering(port: int) -> bool:
    """Tell me whether a program listens on `port` of this computer."""

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.settimeout(1.0)
        return probe.connect_ex(("127.0.0.1", port)) == 0


def name_voice_server(config_module,
                      url: str) -> None:
    """Name the studio's voice server for speech, and for writing down what the voice said (mvs-sp serves a
    speech-to-text model too) unless the settings already name a server for that."""

    config_module.settings.providers.speech.url = url
    if not config_module.settings.providers.transcription.url:
        config_module.settings.providers.transcription.url = url


def start_voice_server(config_module,
                       endpoints: list,
                       log_file: Path,
                       port: int = model_server_process_service.DEFAULT_PORT) -> tuple[subprocess.Popen | None, str]:
    """Give me the voice server the studio started (None when it started none) and one plain line saying where the
    voices come from. A server named in the settings is used as it is; a program already on `port` is taken for a
    voice server the person started; with no mvs-sp folder nothing starts, and the line says the preview cannot speak."""

    if endpoints:
        return None, f"Voices: the server named in the settings, {endpoints[0].base_url}"
    url = f"http://127.0.0.1:{port}/v1"
    if is_port_answering(port):
        name_voice_server(config_module=config_module, url=url)
        return None, f"Voices: the server already running on port {port}"
    missing_reason = model_server_process_service.find_missing_reason()
    if missing_reason is not None:
        return None, f"Voices: none, so the fast preview cannot speak. No voice server is named, and {missing_reason}"
    process = model_server_process_service.start_model_server(host=model_server_process_service.DEFAULT_HOST,
                                                              port=port,
                                                              log_path=log_file,
                                                              should_outlive_program=False)
    name_voice_server(config_module=config_module, url=url)
    return process, f"Voices: started the voice server on port {port} (its log: {log_file})"
