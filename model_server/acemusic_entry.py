"""The music maker's own process for ACE Music V1 Flash: it starts the `acemusic` program's service on the weights of the
models folder, has it make one piece of instrumental music from a description, writes it as a WAV, and stops the service, so
the model's memory is freed when the piece is done.

It runs with the server's own Python and imports only the standard library: the `acemusic` program keeps its own
environment. It is started by `music_generation_service` for each piece.

    python model_server/acemusic_entry.py --acemusic <the acemusic program> --models <folder with lm-int4, dit, decoder> \
        --description "calm piano" --seconds 30 --output music.wav"""

from __future__ import annotations

import argparse
import os
import socket
import subprocess
import sys
from pathlib import Path

SEED = 7                                      # the same description and length make the same music
LOCAL_HOST = "127.0.0.1"                      # the service listens on this machine only
# what ACE Music's lyrics take for music with no voice (bench-lab's run_acemusic_pc.ps1 gave it for the instrumentals)
INSTRUMENTAL_LYRICS = "[Instrumental]"


def _parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Make instrumental music from a description with ACE Music V1 Flash.")
    parser.add_argument("--acemusic", required=True, help="the `acemusic` program")
    parser.add_argument("--models", required=True, help="the folder that holds its weights: lm-int4, dit and decoder")
    parser.add_argument("--description", required=True, help="the music's style and mood")
    parser.add_argument("--seconds", type=float, required=True, help="how long the music lasts")
    parser.add_argument("--output", required=True, help="where the WAV is written")

    return parser.parse_args()


def _find_free_port() -> int:
    """Give me a port of this machine that no program listens on now."""

    with socket.socket() as probe:
        probe.bind((LOCAL_HOST, 0))

        return probe.getsockname()[1]


def _run_acemusic(command: list[str],
                  environment: dict[str, str]) -> subprocess.CompletedProcess:

    return subprocess.run(command, env=environment, capture_output=True, text=True, check=False)


def _find_last_line(finished: subprocess.CompletedProcess) -> str:
    line_list = (finished.stderr or finished.stdout).strip().splitlines()

    return line_list[-1] if line_list else "no output"


def main() -> int:
    args = _parse_arguments()
    port = _find_free_port()
    # `acemusic` finds its service by this address, so every call below reaches the one service started here
    environment = {**os.environ, "ACEMUSIC_HOST": f"http://{LOCAL_HOST}:{port}"}

    # 1. start the service on the models folder's weights, with its song library in the work folder
    start_command = [args.acemusic, "service", "start", "--quiet", "--port", str(port), "--models", args.models,
                     "--out", str(Path(args.output).parent)]
    started = _run_acemusic(command=start_command, environment=environment)
    if started.returncode != 0:
        print(f"ACE Music did not start: {_find_last_line(finished=started)}", file=sys.stderr)

        return 1

    # 2. make the piece, then stop the service whatever happened, which frees the model's memory
    run_command = [args.acemusic, "run", "--quiet", "--json", "--lyrics", INSTRUMENTAL_LYRICS, "--duration",
                   f"{args.seconds:g}", "--seed", str(SEED), "--format", "wav", "-o", args.output, args.description]
    try:
        made = _run_acemusic(command=run_command, environment=environment)
    finally:
        _run_acemusic(command=[args.acemusic, "service", "stop"], environment=environment)
    if made.returncode != 0:
        print(f"ACE Music made no music: {_find_last_line(finished=made)}", file=sys.stderr)

        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
