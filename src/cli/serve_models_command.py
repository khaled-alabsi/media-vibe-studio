"""`mvs serve-models --port 8791`: run the model server on this machine, so the program in a container calls the host's
models by URL (`providers.speech.url` and the others of `playbook.default.json`).

It serves the voices, pictures, cut-outs and presenter clips of this machine and the studio's voice-to-text, through the
known providers' REST requests. Its own settings must name no URL for these kinds: a server whose `providers.*.url` points
at itself would ask itself.
"""

from __future__ import annotations

import argparse
import functools
import importlib
import sys

import config
from services import image_cutout_service
from services import image_generation_service
from services import image_wire_service
from services import presenter_service
from services import presenter_wire_service
from services import transcription_wire_service
from services import tts_service

# `model_server/` is the repository's folder beside `src/`, so a program started through the installed `mvs` finds it
# only once the repository's folder is on the path; the studio's voice-to-text sits in `studio/server/`
sys.path.append(str(config.PLAYBOOK_ROOT))
sys.path.append(str(config.PLAYBOOK_ROOT / "studio" / "server"))

from model_server import device_service  # noqa: E402
from model_server import http_server  # noqa: E402
from model_server.host_device import HostDevice  # noqa: E402
from model_server.host_handles import HostHandles  # noqa: E402

DEFAULT_PORT = 8791                                           # the port the container's settings name
DEFAULT_HOST = "127.0.0.1"                                    # this machine only; `0.0.0.0` lets the network reach it


def add_serve_models_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--host", default=DEFAULT_HOST,
                        help="the address to listen on (default this machine only; 0.0.0.0 for every machine that can "
                             "reach it, such as a container on Linux)")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT,
                        help="the port to listen on (default 8791); 0 takes a free one")


def build_host_handles(device: HostDevice) -> HostHandles:
    """Give me what this machine serves: every voice engine of the program, the image models it holds, the cut-out, the
    presenter's clip and Whisper, each run on this machine and on `device`."""

    # imported by name here: the voice-to-text module loads av and faster-whisper, which no other command needs, and it is
    # found only once its folder is on the path
    transcription_service = importlib.import_module("transcription_service")
    installed_name_set = image_generation_service.read_machine_state().installed_model_names

    return HostHandles(speech_engine_name_list=sorted(tts_service.ENGINES),
                       speak=tts_service.synthesize_speech,
                       transcribe=lambda audio_bytes, language: transcription_service.transcribe_audio_here(
                           audio_bytes=audio_bytes, language=language),
                       transcription_model_name=transcription_wire_service.TRANSCRIPTION_MODEL,
                       picture_model_name_list=[spec.name for spec in image_generation_service.MODEL_LIST
                                                if spec.name in installed_name_set],
                       draw_picture=functools.partial(image_generation_service.synthesize_picture,
                                                      device=device.torch_device),
                       cut_out=image_cutout_service.synthesize_cutout,
                       cutout_model_name=image_wire_service.CUTOUT_MODEL,
                       make_clip=presenter_service.make_clip_here,
                       presenter_model_name=presenter_wire_service.PRESENTER_MODEL)


def build_models_server(args: argparse.Namespace,
                        device: HostDevice) -> http_server.ModelServer:
    """Give me the model server bound to the command line's host and port, with this machine's models, not yet taking
    requests."""

    return http_server.build_model_server(host=args.host,
                                          port=args.port,
                                          handles=build_host_handles(device=device),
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
