"""Start the model server, a program of its own in the repository mvs-sp: the settings name its folder and its Python
(`modelServer.directory`, `modelServer.python`). This program only asks it over HTTP."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path
from typing import Callable

import config

DEFAULT_HOST = "127.0.0.1"                                    # mvs-sp's own default: this computer only
DEFAULT_PORT = 8791                                           # mvs-sp's own default, the port the container's settings name
REPOSITORY_URL = "https://github.com/khaled-alabsi/mvs-sp"
OWN_SETTINGS_VARIABLE = "MVS_LOCAL_SETTINGS_FILE"             # names THIS program's settings file; mvs-sp reads a file of its own

_process_starter: Callable[..., subprocess.Popen] = subprocess.Popen


def set_process_starter(starter: Callable[..., subprocess.Popen]) -> Callable[..., subprocess.Popen]:
    """Replace how a process is started (a test's stand-in); give back the one replaced."""

    global _process_starter
    replaced, _process_starter = _process_starter, starter

    return replaced


def find_missing_reason() -> str | None:
    """Give me, in plain words, why this program has no model server to start, or None when it has one."""

    directory = config.settings.model_server.directory
    if not directory:
        return f"the settings name no model server to start: set `modelServer.directory` to the folder of mvs-sp ({REPOSITORY_URL})"
    if not (Path(directory).expanduser() / "main.py").is_file():
        return f"`modelServer.directory` is {directory}, which holds no main.py: it must be the folder of mvs-sp ({REPOSITORY_URL})"

    return None


def build_start_command(host: str,
                        port: int) -> list[str]:
    """Give me the command that starts the model server on `host`:`port`."""

    directory = Path(config.settings.model_server.directory).expanduser()
    own_python = directory / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    python = config.settings.model_server.python or str(own_python)

    return [python, str(directory / "main.py"), "serve-models", "--host", host, "--port", str(port)]


def start_model_server(host: str,
                       port: int,
                       log_path: Path,
                       should_outlive_program: bool) -> subprocess.Popen:
    """Start the model server on `host`:`port` as a process of its own, its output in `log_path`. Ask
    `find_missing_reason` first."""

    environment = {name: value for name, value in os.environ.items() if name != OWN_SETTINGS_VARIABLE}
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("ab") as log_file:
        return _process_starter(build_start_command(host=host, port=port),
                                cwd=Path(config.settings.model_server.directory).expanduser(),
                                env=environment,
                                stdout=log_file,
                                stderr=subprocess.STDOUT,
                                start_new_session=should_outlive_program)
