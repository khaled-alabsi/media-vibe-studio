"""`mvs serve-models --port 8791`: run the model server on this machine, so the program in a container calls the host's
models by URL (`providers.speech.url` and the others of `playbook.default.json`)."""

from __future__ import annotations

import argparse
import sys

import config
from services import tts_service

# `model_server/` is the repository's folder beside `src/`, so a program started through the installed `mvs` finds it
# only once the repository's folder is on the path
sys.path.append(str(config.PLAYBOOK_ROOT))

from model_server import device_service  # noqa: E402
from model_server import http_server  # noqa: E402
from model_server.host_device import HostDevice  # noqa: E402

DEFAULT_PORT = 8791                                           # the port the container's settings name
DEFAULT_HOST = "127.0.0.1"                                    # this machine only; `0.0.0.0` lets the network reach it


def add_serve_models_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--host", default=DEFAULT_HOST,
                        help="the address to listen on (default this machine only; 0.0.0.0 for every machine that can "
                             "reach it, such as a container on Linux)")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT,
                        help="the port to listen on (default 8791); 0 takes a free one")


def build_models_server(args: argparse.Namespace,
                        device: HostDevice) -> http_server.ModelServer:
    """Give me the model server bound to the command line's host and port, with this machine's voice engines, not yet
    taking requests."""

    return http_server.build_model_server(host=args.host,
                                          port=args.port,
                                          speech_engine_name_list=sorted(tts_service.ENGINES),
                                          speak=tts_service.synthesize_speech,
                                          device=device)


def cmd_serve_models(args: argparse.Namespace) -> int:
    """Serve until stopped with Ctrl-C; print the address to put in the container's settings."""

    device = device_service.detect_device()
    server = build_models_server(args=args, device=device)
    host, port = server.server_address[:2]
    print(f"model server on http://{host}:{port}/v1 (models run on {device.backend}); Ctrl-C stops it", flush=True)
    try:
        server.serve_forever()
    finally:
        server.server_close()

    return 0
