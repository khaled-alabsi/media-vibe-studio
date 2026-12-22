"""`mvs serve-models --port 8791`: run the model server on this machine, so the program in a container calls the host's
models by URL (`providers.speech.url` and the others of `playbook.default.json`).

It serves the voices, new music, pictures, background removal (the singer's mask too), pointing and SVG drawings (both on a
Mac), presenter clips, video shots of Wan 2.1, the voice split of Demucs of this machine and voice-to-text,
through the known providers' REST requests. Its own settings must name no URL for these kinds: a server whose
`providers.*.url` points at itself would ask itself.

It starts with the models this machine holds: a model `mvs setup-model-server` can install but has not is named in one
warning line at the start, and a request for it answers HTTP 503 naming the setup command.
"""

from __future__ import annotations

import argparse
import functools
import signal
import sys
import threading
from http.server import ThreadingHTTPServer

import config
from models.host_device import HostDeviceSpec
from models.image_model_spec import ImageModelSpec
from models.server_model_spec import ServerModelSpec
from services import background_removal_service
from services import chatterbox_speech_service
from services import device_service
from services import ideogram_image_service
from services import image_generation_service
from services import ming_speech_service
from services import model_facts_service
from services import music_generation_service
from services import higgs_speech_service
from services import nano_speech_service
from services import photo_upscale_service
from services import pocket_english_speech_service
from services import pocket_speech_service
from services import pointing_service
from services import presenter_service
from services import presenter_wire_service
from services import saved_voice_service
from services import server_model_service
from services import svg_drawing_service
from services import tiny_voca_speech_service
from services import transcription_service
from services import transcription_wire_service
from services import tts_service
from services import velvet_speech_service
from services import video_generation_service
from services import vidu_avatar_service
from services import voice_catalogue_service
from services import voice_split_service
from services import zonos3_speech_service

# `model_server/` is the repository's folder beside `src/`, so a program started through the installed `mvs` finds it
# only once the repository's folder is on the path
sys.path.append(str(config.PLAYBOOK_ROOT))

from model_server import http_server # noqa: E402
from model_server import idle_unloader  # noqa: E402
from model_server.idle_unloader import IdlePolicy  # noqa: E402
from model_server import model_residency  # noqa: E402
from model_server.host_handles import HostHandles  # noqa: E402
from model_server.model_residency import ModelResidencySpec  # noqa: E402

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


def _find_unavailable_reason(model_id: str,
                             backend: str) -> str | None:
    """Give me why this machine cannot run the model `model_id`, or None: only a music model or Ideogram can need a chip or
    a program this machine lacks, the presenters need FlashHead's or Wan2GP's folder named in the settings, Pocket TTS
    Turkish its downloaded model, Ming its program named in the settings, Nano its server running and Velvet its package."""

    ideogram_name_list = [spec.name for spec in image_generation_service.MODEL_LIST if spec.runner == "ideogram"]
    if model_id in ideogram_name_list:
        return ideogram_image_service.find_unavailable_reason(backend=backend)
    if model_id == presenter_wire_service.PRESENTER_MODEL:
        return presenter_service.find_flashhead_unavailable_reason()
    if model_id == vidu_avatar_service.VIDU_AVATAR_MODEL.name:
        return vidu_avatar_service.find_unavailable_reason()
    if model_id in [model.name for model in video_generation_service.VIDEO_MODEL_LIST]:
        return video_generation_service.find_unavailable_reason()
    if model_id == voice_split_service.DEMUCS_MODEL.name:
        return voice_split_service.find_unavailable_reason()
    if model_id == pocket_speech_service.POCKET_ENGINE:
        return pocket_speech_service.find_unavailable_reason()
    if model_id == ming_speech_service.MING_ENGINE:
        return ming_speech_service.find_unavailable_reason(ming_settings=config.settings.narration.ming)
    if model_id == nano_speech_service.NANO_ENGINE:
        return nano_speech_service.find_unavailable_reason()
    if model_id == higgs_speech_service.HIGGS_ENGINE:
        return higgs_speech_service.find_unavailable_reason()
    if model_id == velvet_speech_service.VELVET_ENGINE:
        return velvet_speech_service.find_unavailable_reason()
    if model_id not in music_generation_service.MAX_SECONDS_DICT:
        return None

    return music_generation_service.find_unavailable_reason(model=model_id, backend=backend)


def _build_own_process_residency(model_id: str,
                                 kind: str,
                                 load_note: str) -> ModelResidencySpec:
    """Give me the residency of a model that runs as a program of its own and holds no memory between requests."""

    return ModelResidencySpec(model_id=model_id, kind=kind, memory_control=model_residency.OWN_PROCESS_CONTROL,
                              is_loaded=lambda: None, load_note=load_note)


def _build_image_residency(spec: ImageModelSpec,
                           device: HostDeviceSpec) -> ModelResidencySpec:
    """Give me the residency of an image model: a diffusers pipeline is held by this server, an mflux model draws in a program
    of its own."""

    if spec.runner == "mflux":
        return _build_own_process_residency(model_id=spec.name, kind="image",
                                            load_note=f"{spec.name} draws in a program of its own for each picture, so "
                                                      f"it holds no memory between pictures")

    return ModelResidencySpec(model_id=spec.name, kind="image", memory_control=model_residency.SERVER_CONTROL,
                              is_loaded=functools.partial(image_generation_service.is_image_model_loaded, name=spec.name),
                              load=functools.partial(image_generation_service.load_image_model, name=spec.name,
                                                     device=device.torch_device),
                              unload=functools.partial(image_generation_service.release_image_model, name=spec.name),
                              keep=functools.partial(image_generation_service.keep_image_model, name=spec.name))


def build_residency_dict(device: HostDeviceSpec) -> dict[str, ModelResidencySpec]:
    """Give me what the server does about each model's place in memory, by the model's id: the models it holds itself can
    be loaded and freed, the ones that run as a program of their own cannot, and Nano is another program's."""

    server_control = model_residency.SERVER_CONTROL
    residency_list = [
        ModelResidencySpec(model_id="kokoro", kind="speech", memory_control=server_control,
                           is_loaded=tts_service.is_kokoro_loaded, load=tts_service.load_kokoro,
                           unload=tts_service.release_kokoro),
        ModelResidencySpec(model_id="piper", kind="speech", memory_control=server_control,
                           is_loaded=tts_service.is_piper_loaded, unload=tts_service.release_piper,
                           load_note="Piper loads each voice when that voice first speaks, so it cannot be loaded ahead: "
                                     "loading it frees the other speech models and its first line loads the voice"),
        ModelResidencySpec(model_id="chatterbox", kind="speech", memory_control=server_control,
                           is_loaded=chatterbox_speech_service.is_chatterbox_loaded,
                           load=chatterbox_speech_service.load_chatterbox, unload=chatterbox_speech_service.release_chatterbox,
                           load_note="Loading holds Chatterbox's Multilingual model; the English model, used to copy a voice "
                                     "in English, is loaded by its first line"),
        ModelResidencySpec(model_id="pocket", kind="speech", memory_control=server_control,
                           is_loaded=pocket_speech_service.is_pocket_loaded, load=pocket_speech_service.load_pocket,
                           unload=pocket_speech_service.release_pocket),
        ModelResidencySpec(model_id="pocket_en", kind="speech", memory_control=server_control,
                           is_loaded=pocket_english_speech_service.is_pocket_english_loaded,
                           load=pocket_english_speech_service.load_pocket_english,
                           unload=pocket_english_speech_service.release_pocket_english),
        ModelResidencySpec(model_id="tiny-voca", kind="speech", memory_control=server_control,
                           is_loaded=tiny_voca_speech_service.is_tiny_voca_loaded, load=tiny_voca_speech_service.load_tiny_voca,
                           unload=tiny_voca_speech_service.release_tiny_voca),
        ModelResidencySpec(model_id="velvet", kind="speech", memory_control=server_control,
                           is_loaded=velvet_speech_service.is_velvet_loaded, load=velvet_speech_service.load_velvet,
                           unload=velvet_speech_service.release_velvet,
                           load_note="Loading holds the speaker; the maker of voices from a description is loaded when one "
                                     "is asked for"),
        ModelResidencySpec(model_id="zonos3", kind="speech", memory_control=server_control,
                           is_loaded=zonos3_speech_service.is_zonos3_loaded, load=zonos3_speech_service.load_zonos3,
                           unload=zonos3_speech_service.release_zonos3,
                           load_note="ZONOS3-Mini runs as a server program of its own that this server starts and ends"),
        _build_own_process_residency(model_id="ming", kind="speech",
                                     load_note="Ming runs as a program of its own for each line, so it holds no memory "
                                               "between lines"),
        ModelResidencySpec(model_id="nano", kind="speech", memory_control=model_residency.OTHER_PROGRAM_CONTROL,
                           is_loaded=lambda: None,
                           load_note="Nano runs in a separate server program (`mvs serve-nano`) that this server cannot "
                                     "load or free"),
        ModelResidencySpec(model_id="higgs", kind="speech", memory_control=model_residency.OTHER_PROGRAM_CONTROL,
                           is_loaded=lambda: None,
                           load_note="Higgs runs in a separate server program (`mvs serve-higgs`) that this server cannot "
                                     "load or free"),
        ModelResidencySpec(model_id=transcription_wire_service.TRANSCRIPTION_MODEL, kind="transcription",
                           memory_control=server_control, is_loaded=transcription_service.is_whisper_loaded,
                           load=transcription_service.load_whisper, unload=transcription_service.release_whisper),
        _build_own_process_residency(model_id=presenter_wire_service.PRESENTER_MODEL, kind="presenter",
                                     load_note="FlashHead runs as a program of its own for each clip, so it holds no memory "
                                               "between clips"),
        _build_own_process_residency(model_id=vidu_avatar_service.VIDU_AVATAR_MODEL.name, kind="presenter",
                                     load_note="Vidu S3 Avatar runs in Wan2GP, a program of its own for each clip, so it "
                                               "holds no memory between clips"),
        *[_build_own_process_residency(model_id=model.name, kind="video",
                                       load_note=f"{model.full_name} runs in Wan2GP, a program of its own for each shot, "
                                                 f"so it holds no memory between shots")
          for model in video_generation_service.VIDEO_MODEL_LIST],
        _build_own_process_residency(model_id=voice_split_service.DEMUCS_MODEL.name, kind="audio-separation",
                                     load_note="Demucs runs as a program of its own for each song, on the processor, so it "
                                               "holds no memory between songs"),
        ModelResidencySpec(model_id=background_removal_service.BEN3_MODEL.name, kind="background-removal",
                           memory_control=server_control, is_loaded=background_removal_service.is_ben3_loaded,
                           load=functools.partial(background_removal_service.load_ben3, device=device.torch_device),
                           unload=background_removal_service.release_ben3),
        ModelResidencySpec(model_id=photo_upscale_service.NOMOS_MODEL.name, kind="upscale",
                           memory_control=server_control, is_loaded=photo_upscale_service.is_nomos_loaded,
                           load=functools.partial(photo_upscale_service.load_nomos, device=device.torch_device),
                           unload=photo_upscale_service.release_nomos),
        ModelResidencySpec(model_id=pointing_service.MOLMO3_MODEL.name, kind="pointing", memory_control=server_control,
                           is_loaded=pointing_service.is_molmo3_loaded, load=pointing_service.load_molmo3,
                           unload=pointing_service.release_molmo3),
        _build_own_process_residency(model_id=svg_drawing_service.UNLIMITED_SVG_MODEL.name, kind="svg-drawing",
                                     load_note="Unlimited SVG draws in a program of its own for each picture, so it holds no "
                                               "memory between pictures"),
        *[_build_own_process_residency(model_id=model.name, kind="music",
                                       load_note=f"{model.full_name} runs as a program of its own for each piece, so it "
                                                 f"holds no memory between pieces")
          for model in music_generation_service.MUSIC_MODEL_LIST],
        *[_build_image_residency(spec=spec, device=device) for spec in image_generation_service.MODEL_LIST]]

    return {residency.model_id: residency for residency in residency_list}


def build_host_handles(device: HostDeviceSpec,
                       missing_model_list: list[ServerModelSpec]) -> HostHandles:
    """Give me what this machine serves: every voice engine of the program, the image models it holds, BEN3's
    background removal, 4xNomos8kDAT's photo enlarging, the presenter's clip and Whisper, each run on this machine and on `device`. The models of
    `missing_model_list` are not here: their requests answer that they are not installed."""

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
                       reference_model_name_list=[name for name in picture_model_name_list
                                                  if image_generation_service.find_model(name=name).can_take_reference_picture],
                       draw_picture=functools.partial(image_generation_service.synthesize_picture,
                                                      device=device.torch_device),
                       background_removal_model_name=background_removal_service.BEN3_MODEL.name,
                       remove_background=functools.partial(background_removal_service.remove_background,
                                                           device=device.torch_device),
                       upscale_model_name=photo_upscale_service.NOMOS_MODEL.name,
                       upscale=functools.partial(photo_upscale_service.upscale, device=device.torch_device),
                       # Molmo 3 runs on Apple's MLX, which exists on macOS only: elsewhere there is no points route
                       pointing_model_name=pointing_service.MOLMO3_MODEL.name if sys.platform == "darwin" else "",
                       find_points=pointing_service.find_points if sys.platform == "darwin" else None,
                       # Unlimited SVG runs on MLX too
                       svg_drawing_model_name=svg_drawing_service.UNLIMITED_SVG_MODEL.name if sys.platform == "darwin" else "",
                       draw_svg=svg_drawing_service.draw_svg if sys.platform == "darwin" else None,
                       music_model_name_list=[model.name for model in music_generation_service.MUSIC_MODEL_LIST],
                       make_music=music_generation_service.make_music,
                       find_unavailable_reason=functools.partial(_find_unavailable_reason, backend=device.backend),
                       make_clip=presenter_service.make_clip_here,
                       presenter_model_name_list=presenter_service.PRESENTER_MODEL_NAME_LIST,
                       video_model_name_list=[model.name for model in video_generation_service.VIDEO_MODEL_LIST],
                       make_video=video_generation_service.make_video,
                       audio_separation_model_name=voice_split_service.DEMUCS_MODEL.name,
                       split_voice=voice_split_service.split_voice,
                       list_voices=voice_catalogue_service.list_voices,
                       save_voice=saved_voice_service.save_voice,
                       voice_describing_model_name=velvet_speech_service.VELVETVOICE_MODEL.name,
                       describe_voice=_describe_voice,
                       missing_model_name_list=missing_name_list,
                       describe_model=model_facts_service.describe_model,
                       residency_dict=build_residency_dict(device=device),
                       idle_policy=build_idle_policy())


def build_idle_policy() -> IdlePolicy:
    """Give me how long an unused model stays in memory, from the settings file's `modelServer` block."""

    return IdlePolicy(default_minutes=config.settings.model_server.idle_minutes,
                      minutes_by_model=dict(config.settings.model_server.idle_minutes_by_model))


def build_models_server(args: argparse.Namespace,
                        device: HostDeviceSpec,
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

    ideogram_image_service.prepare_environment()            # before transformers loads
    device = device_service.detect_device()
    missing_model_list = server_model_service.list_missing_models(model_list=server_model_service.list_server_models())
    for model in missing_model_list:
        print(build_missing_model_warning(model=model), flush=True)
    server = build_models_server(args=args, device=device, missing_model_list=missing_model_list)
    host, port = server.server_address[:2]
    print(f"model server on http://{host}:{port}/v1 (models run on {device.backend}); Ctrl-C stops it", flush=True)
    policy = server.handles.idle_policy
    if policy is not None:
        idle_unloader.start_idle_watch(residency_dict=server.handles.residency_dict, use_clock=server.handles.use_clock,
                                       policy=policy, model_lock=server.model_lock, log=server.log)
        print(f"an unused model is freed from memory after {policy.default_minutes:g} min "
              f"({len(policy.minutes_by_model)} models with their own time)", flush=True)
    signal.signal(signal.SIGTERM, functools.partial(_stop_on_signal, server=server))
    try:
        server.serve_forever()
    finally:
        print("stopping: no new requests; every running request is answered first", flush=True)
        server.server_close()
        print("stopped", flush=True)

    return 0


def _stop_on_signal(signal_number: int,
                    frame: object,
                    server: ThreadingHTTPServer) -> None:
    """A stop sent with `kill` ends the wait for new requests; `server_close` then waits for the running ones.
    `shutdown` waits for `serve_forever` to return, so it runs in its own thread, never in the loop it ends."""

    threading.Thread(target=server.shutdown, name="model-server-stop", daemon=True).start()
