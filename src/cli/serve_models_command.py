"""`mvs serve-models --port 8791`: run the model server on this machine, so the program in a container calls the host's
models by URL (`providers.speech.url` and the others of `playbook.default.json`).

It serves the voices, new music, pictures, background removal, pointing and SVG drawings (both on a Mac) and presenter clips of
this machine and the
studio's voice-to-text,
through the known providers' REST requests. Its own settings must name no URL for these kinds: a server whose
`providers.*.url` points at itself would ask itself.

It starts with the models this machine holds: a model `mvs setup-model-server` can install but has not is named in one
warning line at the start, and a request for it answers HTTP 503 naming the setup command.
"""

from __future__ import annotations

import argparse
import functools
import importlib
import sys

import config
from models.server_model_spec import ServerModelSpec
from services import background_removal_service
from services import image_generation_service
from services import model_facts_service
from services import music_generation_service
from services import pointing_service
from services import presenter_service
from services import presenter_wire_service
from services import saved_voice_service
from services import server_model_service
from services import svg_drawing_service
from services import transcription_wire_service
from services import tts_service
from services import velvet_speech_service
from services import voice_catalogue_service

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


def _describe_voice(description: str) -> bytes:
    # the route answers a ValueError as HTTP 400 with its reason
    try:
        return velvet_speech_service.make_voice_from_description(description=description)
    except velvet_speech_service.VelvetUnavailable as refused:
        raise ValueError(str(refused)) from refused


def build_host_handles(device: HostDevice,
                       missing_model_list: list[ServerModelSpec]) -> HostHandles:
    """Give me what this machine serves: every voice engine of the program, the image models it holds, BEN3's
    background removal, the presenter's clip and Whisper, each run on this machine and on `device`. The models of
    `missing_model_list` are not here: their requests answer that they are not installed."""

    # imported by name here: the voice-to-text module loads av and faster-whisper, which no other command needs, and it is
    # found only once its folder is on the path
    transcription_service = importlib.import_module("transcription_service")
    missing_name_list = [model.name for model in missing_model_list]
    picture_model_name_list = [model.name for model in server_model_service.list_server_models()
                               if model.kind == "image" and model.name not in missing_name_list]

    return HostHandles(speech_engine_name_list=sorted(tts_service.ENGINES),
                       speak=tts_service.synthesize_speech,
                       transcribe=lambda audio_bytes, language: transcription_service.transcribe_audio_here(
                           audio_bytes=audio_bytes, language=language),
                       transcribe_words=lambda audio_bytes, language: transcription_service.transcribe_words_here(
                           audio_bytes=audio_bytes, language=language),
                       transcription_model_name=transcription_wire_service.TRANSCRIPTION_MODEL,
                       picture_model_name_list=picture_model_name_list,
                       draw_picture=functools.partial(image_generation_service.synthesize_picture,
                                                      device=device.torch_device),
                       background_removal_model_name=background_removal_service.BEN3_MODEL.name,
                       remove_background=functools.partial(background_removal_service.remove_background,
                                                           device=device.torch_device),
                       # Molmo 3 runs on Apple's MLX, which exists on macOS only: elsewhere there is no points route
                       pointing_model_name=pointing_service.MOLMO3_MODEL.name if sys.platform == "darwin" else "",
                       find_points=pointing_service.find_points if sys.platform == "darwin" else None,
                       # Unlimited SVG runs on MLX too
                       svg_drawing_model_name=svg_drawing_service.UNLIMITED_SVG_MODEL.name if sys.platform == "darwin" else "",
                       draw_svg=svg_drawing_service.draw_svg if sys.platform == "darwin" else None,
                       music_model_name=music_generation_service.MUSICGEN_MODEL.name,
                       make_music=functools.partial(music_generation_service.make_music, device=device.torch_device),
                       make_clip=presenter_service.make_clip_here,
                       presenter_model_name=presenter_wire_service.PRESENTER_MODEL,
                       list_voices=voice_catalogue_service.list_voices,
                       save_voice=saved_voice_service.save_voice,
                       voice_describing_model_name=velvet_speech_service.VELVETVOICE_MODEL.name,
                       describe_voice=_describe_voice,
                       missing_model_name_list=missing_name_list,
                       describe_model=model_facts_service.describe_model)


def build_models_server(args: argparse.Namespace,
                        device: HostDevice,
                        missing_model_list: list[ServerModelSpec]) -> http_server.ModelServer:
    """Give me the model server bound to the command line's host and port, with this machine's models, not yet taking
    requests."""

    return http_server.build_model_server(host=args.host,
                                          port=args.port,
                                          handles=build_host_handles(device=device,
                                                                     missing_model_list=missing_model_list),
                                          device=device)


def build_missing_model_warning(model: ServerModelSpec) -> str:
    """Give me the line the server prints at its start for a model this machine has not installed."""

    return (f"warning: the {model.kind} model {model.name!r} is not installed on this machine; its requests answer "
            f"HTTP 503 until `mvs setup-model-server` installs it")


def cmd_serve_models(args: argparse.Namespace) -> int:
    """Serve until stopped with Ctrl-C; print the address to put in the container's settings, and one warning line per
    model this machine has not installed."""

    device = device_service.detect_device()
    missing_model_list = server_model_service.list_missing_models(model_list=server_model_service.list_server_models())
    for model in missing_model_list:
        print(build_missing_model_warning(model=model), flush=True)
    server = build_models_server(args=args, device=device, missing_model_list=missing_model_list)
    host, port = server.server_address[:2]
    print(f"model server on http://{host}:{port}/v1 (models run on {device.backend}); Ctrl-C stops it", flush=True)
    try:
        server.serve_forever()
    finally:
        server.server_close()

    return 0
