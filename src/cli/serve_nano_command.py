"""`mvs serve-nano --port 8793`: run the MOSS-TTS Nano voice server in the Python of its own environment.

Nano needs torch and transformers, which the program's environment does not hold, so the server is a separate program
(`model_server/nano_voice_server.py`) started with the Nano environment's Python. The model server on port 8791 asks it
for every line spoken in a Nano voice (`owner-nano`).
"""

from __future__ import annotations

import argparse
import subprocess
import sys

import config

NANO_PYTHON = "C:/Users/Khale/tp/tts-test-venv/Scripts/python.exe"   # the environment that holds torch and Nano's packages
DEFAULT_PORT = 8793
SERVER_FILE = config.PLAYBOOK_ROOT / "model_server" / "nano_voice_server.py"


def add_serve_nano_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--host", default="127.0.0.1", help="the address to listen on (default this machine only)")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help="the port to listen on (default 8793)")
    parser.add_argument("--python", default=NANO_PYTHON, help="the Python of the Nano environment")


def cmd_serve_nano(args: argparse.Namespace) -> int:
    """Run the Nano server until it is stopped; its exit code is this command's."""

    command = [args.python, str(SERVER_FILE), "--host", args.host, "--port", str(args.port)]
    try:
        return subprocess.run(command, check=False).returncode
    except KeyboardInterrupt:
        return 0
    except OSError as cannot_start:
        args.logger.error(f"serve-nano: cannot start {args.python}: {cannot_start}")
        return 1
