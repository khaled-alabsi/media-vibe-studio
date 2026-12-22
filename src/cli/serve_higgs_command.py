"""`mvs serve-higgs --port 8794`: run the Higgs TTS 3 voice server in the Python of its own environment.

Higgs needs torch and transformers on an NVIDIA card, which the program's environment does not hold, so the server is a
separate program (`model_server/higgs_voice_server.py`) started with the Higgs environment's Python. The model server on
port 8791 asks it for every line spoken in a Higgs voice (`higgs:arabic-thaddeus`).
"""

from __future__ import annotations

import argparse
import subprocess

import config

HIGGS_PYTHON = "C:/Users/Khale/arabic-tts/higgs/Scripts/python.exe"   # the environment that holds torch and Higgs's packages
DEFAULT_PORT = 8794
SERVER_FILE = config.PLAYBOOK_ROOT / "model_server" / "higgs_voice_server.py"


def add_serve_higgs_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--host", default="127.0.0.1", help="the address to listen on (default this machine only)")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help="the port to listen on (default 8794)")
    parser.add_argument("--python", default=HIGGS_PYTHON, help="the Python of the Higgs environment")


def cmd_serve_higgs(args: argparse.Namespace) -> int:
    """Run the Higgs server until it is stopped; its exit code is this command's."""

    command = [args.python, str(SERVER_FILE), "--host", args.host, "--port", str(args.port)]
    try:
        return subprocess.run(command, check=False).returncode
    except KeyboardInterrupt:
        return 0
    except OSError as cannot_start:
        args.logger.error(f"serve-higgs: cannot start {args.python}: {cannot_start}")
        return 1
