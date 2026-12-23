"""The answer to each request the model server takes, in the known providers' shapes: a model list for `GET /v1/models`,
a WAV file for `POST /v1/audio/speech`, the stock voices and saved sounds for `GET /v1/voices` and the new voice
`{"id"}` for `POST /v1/voices`, `{"text"}` for `/v1/audio/transcriptions`, `{"data": [{"b64_json"}]}` for
`/v1/images/generations`, `/v1/images/background-removal` and `/v1/images/upscale`, `{"data": [{"label", "x", "y"}]}` for
`/v1/images/points`, `{"data": [{"svg"}]}` for `/v1/images/svg`, a WAV file of new music for `/v1/audio/music`, and a job for `/v1/videos`; a refusal is `{"error":
{"message", "type"}}` with the HTTP status that fits: 404 for a model the server does not know, 503 for one it serves
but this machine has not installed."""

from __future__ import annotations

import base64
import io
import json
import threading
import time
import urllib.parse
from pathlib import Path
from typing import Callable

import numpy as np
import soundfile
from PIL import Image

from model_server import idle_unloader
from model_server.host_device import HostDeviceSpec
from model_server.host_handles import HostHandles
from model_server.model_residency import OTHER_PROGRAM_CONTROL
from model_server.model_residency import SERVER_CONTROL
from model_server.multipart_form import MultipartFormRefusedError
from model_server.multipart_form import MultipartFormResult
from model_server.multipart_form import read_multipart_form
from model_server.route_reply import RouteReply
from model_server.route_request import RouteRequest
from model_server.video_job_registry import COMPLETED
from model_server.video_job_registry import FAILED
from model_server.video_job_registry import VideoJobRegistry
from model_server.video_job_registry import VideoJobState
from models.picture_request import PictureRequest
from models.picture_request_errors import PictureRequestRefusedError
from models.speech_request import SpeechRequest
from models.speech_request_errors import SpeechRequestRefusedError
from models.video_shot_request import VideoShotRequest
from services import image_wire_service
from services import singer_mask_service
from services import speech_wire_service
from services import video_generation_service
from services.saved_voice_service import SavedVoiceError

JSON_TYPE = "application/json"
MODELS_PATH = "/v1/models"
OWNER_NAME = "media-vibe-studio"                              # `owned_by` of every model this server lists
VIDEOS_PREFIX = "/v1/videos/"                                 # the path of one job: `/v1/videos/<id>`, `/v1/videos/<id>/content`
SETUP_COMMAND = "mvs-sp setup-model-server"                   # the command that installs a model this machine lacks
CUTOUT_OUTPUT = "cutout"                                      # the background remover's answer: the picture with its background clear
MASK_OUTPUT = "mask"                                          # or the singer's mask, white where she is


def build_error_reply(status: int,
                      error_type: str,
                      message: str) -> RouteReply:
    """Give me the refusal a provider sends: HTTP `status` and `{"error": {"message", "type"}}`."""

    body = json.dumps({"error": {"message": message, "type": error_type}}).encode("utf-8")

    return RouteReply(status=status, content_type=JSON_TYPE, body=body)


def build_missing_model_reply(kind: str,
                              model: str) -> RouteReply:
    """Give me the refusal of a request for a model the server serves but this machine has not installed: HTTP 503
    naming the model and the command that installs it."""

    return build_error_reply(status=503, error_type="model_not_installed",
                             message=f"the {kind} model {model!r} is not installed on this machine: install it with "
                                     f"`{SETUP_COMMAND}`")


def _build_json_reply(body: dict) -> RouteReply:
    return RouteReply(status=200, content_type=JSON_TYPE, body=json.dumps(body).encode("utf-8"))


def _build_bad_request_reply(message: str) -> RouteReply:
    return build_error_reply(status=400, error_type="invalid_request_error", message=message)


def _parse_json_object(request_body: bytes) -> dict:
    """Give me the JSON object a request body holds; ValueError saying what is wrong when it holds none."""

    try:
        body = json.loads(request_body)
    except json.JSONDecodeError as not_json:
        raise ValueError(f"the request body is not JSON: {not_json}") from not_json
    if not isinstance(body, dict):
        raise ValueError("the request body must be a JSON object")

    return body


def _build_picture_item_reply(picture: Image.Image) -> RouteReply:
    """Give me the answer that carries a picture the providers' way: its PNG, base64-coded, in the first item of `data`."""

    buffer = io.BytesIO()
    picture.save(buffer, format="PNG")
    encoded = base64.b64encode(buffer.getvalue()).decode("ascii")

    return _build_json_reply({"created": int(time.time()), "data": [{"b64_json": encoded}]})


def _list_installed_kind_by_name(handles: HostHandles) -> list[tuple[str, str]]:
    """Give me `(id, kind)` of every model the server lists by default: every voice engine, every installed image model, and
    the transcription, presenter, background removal, photo enlarger, pointing, SVG drawing and music models when they are
    served (and, for the last five, installed)."""

    kind_by_name_list = [(engine, "speech") for engine in handles.speech_engine_name_list]
    if handles.transcribe is not None:
        kind_by_name_list.append((handles.transcription_model_name, "transcription"))
    kind_by_name_list.extend((model, "image") for model in handles.picture_model_name_list)
    if handles.make_clip is not None:
        kind_by_name_list.extend((model, "presenter") for model in handles.presenter_model_name_list
                                 if model not in handles.missing_model_name_list)
    if handles.remove_background is not None and handles.background_removal_model_name not in handles.missing_model_name_list:
        kind_by_name_list.append((handles.background_removal_model_name, "background-removal"))
    if handles.upscale is not None and handles.upscale_model_name not in handles.missing_model_name_list:
        kind_by_name_list.append((handles.upscale_model_name, "upscale"))
    if handles.find_points is not None and handles.pointing_model_name not in handles.missing_model_name_list:
        kind_by_name_list.append((handles.pointing_model_name, "pointing"))
    if handles.draw_svg is not None and handles.svg_drawing_model_name not in handles.missing_model_name_list:
        kind_by_name_list.append((handles.svg_drawing_model_name, "svg-drawing"))
    if handles.make_music is not None:
        kind_by_name_list.extend((model, "music") for model in handles.music_model_name_list
                                 if model not in handles.missing_model_name_list)
    if handles.make_video is not None:
        kind_by_name_list.extend((model, "video") for model in handles.video_model_name_list
                                 if model not in handles.missing_model_name_list)
    if handles.split_voice is not None and handles.audio_separation_model_name not in handles.missing_model_name_list:
        kind_by_name_list.append((handles.audio_separation_model_name, "audio-separation"))

    return kind_by_name_list


def _describe_model(handles: HostHandles,
                    model_id: str) -> dict | None:
    """Give me what the host knows of the model `model_id`, or None when it describes no such model."""

    return handles.describe_model(model_id) if handles.describe_model is not None else None


def _find_unavailable_reason(handles: HostHandles,
                             model_id: str,
                             is_installed: bool) -> str | None:
    """Give me why the model cannot be used on this machine, in plain words, or None when it can: what the host says about
    this machine's chip or setup comes first, since installing a model the machine cannot run is no help; then the model
    not being installed (a model whose files are gated says its licence must be accepted first)."""

    host_reason = handles.find_unavailable_reason(model_id) if handles.find_unavailable_reason is not None else None
    if host_reason is not None:
        return host_reason
    if is_installed:
        return None
    facts = _describe_model(handles=handles, model_id=model_id) or {}
    gated_note = (" Its licence must be accepted on Hugging Face first, with a token that accepted it."
                  if facts.get("is_gated") else "")

    return f"not installed: run `{SETUP_COMMAND}` on the machine that runs the server.{gated_note}"


def _build_model_entry(handles: HostHandles,
                       device: HostDeviceSpec,
                       model_id: str,
                       kind: str,
                       is_installed: bool) -> dict:
    """Give me one model of the list: its id, kind, device, whether this machine has it, whether it can run here and if not
    why, whether it is in memory now (null when the server cannot tell) and who controls its memory."""

    residency = handles.residency_dict.get(model_id)
    is_loaded = residency.is_loaded() if residency is not None and is_installed else None
    unavailable_reason = _find_unavailable_reason(handles=handles, model_id=model_id, is_installed=is_installed)
    is_freed_when_idle = residency is not None and residency.memory_control == SERVER_CONTROL and handles.idle_policy is not None
    idle_minutes = idle_unloader.find_idle_minutes(model_id=model_id, policy=handles.idle_policy) if is_freed_when_idle else None
    last_use = handles.use_clock.find_last_use(model_id=model_id)
    unused_seconds = round(time.time() - last_use) if is_loaded is True and last_use is not None else None

    # idle_minutes: how long it may stay in memory unused before the server frees it (0: never; null: not the server's
    # to free); unused_seconds: how long it has been in memory unused (null when it is not in memory); running: a request
    # runs it now, which also holds a model that runs in a program of its own in memory
    return {"id": model_id, "object": "model", "owned_by": OWNER_NAME, "kind": kind, "device": device.backend,
            "installed": is_installed, "available": unavailable_reason is None, "unavailable_reason": unavailable_reason,
            "loaded": is_loaded,
            "memory_control": residency.memory_control if residency is not None else OTHER_PROGRAM_CONTROL,
            "idle_minutes": idle_minutes, "unused_seconds": unused_seconds,
            "running": handles.use_clock.is_running(model_id=model_id)}


def _list_model_entry_list(handles: HostHandles,
                           device: HostDeviceSpec,
                           is_every_model_listed: bool) -> list[dict]:
    """Give me the models of the list: the ones this machine has, and with `is_every_model_listed` the ones the server
    serves but this machine lacks as well, each with `"installed": false`."""

    entry_list = []
    for model_id, kind in _list_installed_kind_by_name(handles=handles):
        install_name = (_describe_model(handles=handles, model_id=model_id) or {}).get("install_name", model_id)
        entry_list.append(_build_model_entry(handles=handles, device=device, model_id=model_id, kind=kind,
                                             is_installed=install_name not in handles.missing_model_name_list))
    if is_every_model_listed:
        listed_id_list = [entry["id"] for entry in entry_list]
        for name in handles.missing_model_name_list:
            facts = _describe_model(handles=handles, model_id=name)
            if facts is not None and name not in listed_id_list:
                entry_list.append(_build_model_entry(handles=handles, device=device, model_id=name, kind=facts["kind"],
                                                     is_installed=False))

    return entry_list


def build_models_reply(handles: HostHandles,
                       device: HostDeviceSpec,
                       query: str = "") -> RouteReply:
    """Give me the list of the models this server serves, as `GET /v1/models` answers it: every voice engine, every
    image model, and the transcription, presenter, background removal, pointing, SVG drawing and music models when they
    are served and installed, each saying whether it can be used here and why not. The query `installed=all` lists the
    models this machine lacks too; any other value of `installed` is refused."""

    installed_value = urllib.parse.parse_qs(query).get("installed", [""])[0]
    if installed_value not in ("", "all"):
        return _build_bad_request_reply(message=f"installed must be 'all' to list the models this machine lacks too, "
                                                f"not {installed_value!r}")
    entry_list = _list_model_entry_list(handles=handles, device=device, is_every_model_listed=installed_value == "all")

    return _build_json_reply({"object": "list", "data": entry_list})


def _find_model_entry(handles: HostHandles,
                      device: HostDeviceSpec,
                      model_id: str) -> dict | None:
    """Give me the entry of the model `model_id` among every model the server serves, or None when it serves none."""

    entry_list = _list_model_entry_list(handles=handles, device=device, is_every_model_listed=True)

    return next((entry for entry in entry_list if entry["id"] == model_id), None)


def _build_unknown_model_reply(model_id: str) -> RouteReply:
    return build_error_reply(status=404, error_type="model_not_found",
                             message=f"no model {model_id!r}: GET {MODELS_PATH} lists the models of this server")


def _build_model_record(handles: HostHandles,
                        entry: dict) -> dict:
    """Give me the whole record of a model: its entry of the list, what the host knows of it and the note on its loading."""

    facts = _describe_model(handles=handles, model_id=entry["id"]) or {}
    residency = handles.residency_dict.get(entry["id"])

    return {**entry,
            "name": facts.get("name"), "maker": facts.get("maker"), "repository": facts.get("repository"),
            "huggingface_url": facts.get("huggingface_url"), "licence": facts.get("licence"), "does": facts.get("does"),
            "size_on_disk_bytes": facts.get("size_on_disk_bytes"), "memory_gb": facts.get("memory_gb"),
            "seconds_per_item": facts.get("seconds_per_item"),
            "load_note": (residency.load_note or None) if residency is not None else None,
            "details": facts.get("details", {})}


def build_model_reply(handles: HostHandles,
                      device: HostDeviceSpec,
                      model_id: str) -> RouteReply:
    """Give me the whole record of the model `model_id` as `GET /v1/models/{id}` answers it, whether this machine has it or
    not: the entry of the list and what the host knows of the model; HTTP 404 for an id the server does not serve."""

    entry = _find_model_entry(handles=handles, device=device, model_id=model_id)
    if entry is None:
        return _build_unknown_model_reply(model_id=model_id)

    return _build_json_reply(_build_model_record(handles=handles, entry=entry))


def _read_model_change_body(request_body: bytes) -> tuple[bool, bool]:
    """Give me `(loaded, keep_others)` of a `PATCH /v1/models/{id}` body: `{"loaded": true, "keep_others": false}` loads the
    model and first frees the others of its kind, `keep_others` true keeps them, and `{"loaded": false}` frees the model;
    ValueError naming the field that is wrong."""

    body = _parse_json_object(request_body=request_body)
    unknown_name_list = [name for name in body if name not in ("loaded", "keep_others")]
    if unknown_name_list:
        raise ValueError(f"the request has no field {unknown_name_list[0]!r}: its fields are 'loaded' and 'keep_others'")
    if not isinstance(body.get("loaded"), bool):
        raise ValueError("the request needs 'loaded': true to load the model or false to free it")
    if "keep_others" in body and not isinstance(body["keep_others"], bool):
        raise ValueError("'keep_others' must be true or false")
    if "keep_others" in body and not body["loaded"]:
        raise ValueError("'keep_others' goes with 'loaded': true: it says whether the other models of the kind stay")

    return body["loaded"], body.get("keep_others", False)


def build_model_change_reply(request: RouteRequest,
                             model_id: str,
                             handles: HostHandles,
                             device: HostDeviceSpec,
                             model_lock: threading.Lock) -> RouteReply:
    """Give me the answer of `PATCH /v1/models/{id}`: with `{"loaded": true}` the model is loaded after the other loaded
    models of its kind are freed (not with `"keep_others": true`), with `{"loaded": false}` it is freed, all while no other
    request holds a model; the answer is the model's record with `"unloaded"`, the ids that were freed. HTTP 404 for an id
    the server does not serve, 400 for a wrong body, 503 for a model this machine lacks or cannot run (to load it), 409 for
    a model whose memory the server does not control."""

    entry = _find_model_entry(handles=handles, device=device, model_id=model_id)
    if entry is None:
        return _build_unknown_model_reply(model_id=model_id)
    try:
        is_loaded_wanted, is_keeping_others = _read_model_change_body(request_body=request.body)
    except ValueError as refused:
        return _build_bad_request_reply(message=str(refused))
    if not entry["installed"]:
        return build_missing_model_reply(kind=entry["kind"], model=model_id)
    residency = handles.residency_dict.get(model_id)
    if residency is None or residency.memory_control != SERVER_CONTROL:
        return build_error_reply(status=409, error_type="model_not_controllable",
                                 message=f"the memory of {model_id!r} is not the server's to control "
                                         f"({residency.memory_control if residency else OTHER_PROGRAM_CONTROL}): "
                                         f"it cannot be loaded or freed here")
    if is_loaded_wanted and not entry["available"]:
        return build_error_reply(status=503, error_type="model_not_available",
                                 message=f"the {entry['kind']} model {model_id!r} cannot run on this machine: "
                                         f"{entry['unavailable_reason']}")
    unloaded_list = []
    with model_lock:
        if is_loaded_wanted:
            other_list = [other for other in handles.residency_dict.values()
                          if other.kind == residency.kind and other.model_id != model_id
                          and other.memory_control == SERVER_CONTROL and other.is_loaded()]
            to_free_list = [] if is_keeping_others else other_list
            to_keep_list = [residency, *other_list] if is_keeping_others else []
            for other in to_free_list:
                other.unload()
                unloaded_list.append(other.model_id)
            if residency.load is not None:
                residency.load()
            for kept in to_keep_list:
                if kept.keep is not None:
                    kept.keep()
        elif residency.is_loaded():
            residency.unload()
            unloaded_list.append(model_id)
    changed_entry = _find_model_entry(handles=handles, device=device, model_id=model_id)

    return _build_json_reply({**_build_model_record(handles=handles, entry=changed_entry), "unloaded": unloaded_list})


def build_speech_reply(request_body: bytes,
                       speech_engine_name_list: list[str],
                       speak: Callable[[SpeechRequest], tuple[np.ndarray, int]],
                       model_lock: threading.Lock,
                       find_unavailable_reason: Callable[[str], str | None] | None = None) -> RouteReply:
    """Give me the WAV of the animation a `POST /v1/audio/speech` body asks for, spoken by `speak` while no other request
    holds a model; a body that is not JSON, names no engine or misses a field is refused, and an engine this machine cannot
    run (`find_unavailable_reason` gives its reason) is HTTP 503 `model_not_available` with the reason."""

    try:
        body = _parse_json_object(request_body=request_body)
        request = speech_wire_service.read_speech_request_body(body=body)
    except (ValueError, SpeechRequestRefusedError) as refused:
        return _build_bad_request_reply(message=str(refused))
    if request.engine not in speech_engine_name_list:
        return build_error_reply(status=404, error_type="model_not_found",
                                 message=f"no model {request.engine!r}: the speech models are {speech_engine_name_list}")
    host_reason = find_unavailable_reason(request.engine) if find_unavailable_reason is not None else None
    if host_reason is not None:
        return build_error_reply(status=503, error_type="model_not_available",
                                 message=f"the speech model {request.engine!r} cannot run on this machine: {host_reason}")
    with model_lock:
        samples, sample_rate = speak(request)
    buffer = io.BytesIO()
    soundfile.write(file=buffer, data=samples, samplerate=sample_rate, format="WAV", subtype="PCM_16")

    return RouteReply(status=200, content_type="audio/wav", body=buffer.getvalue())


def _read_form(request: RouteRequest,
               file_name_list: list[str]) -> MultipartFormResult:
    """Give me the form of a multipart request; MultipartFormRefusedError naming the part that is missing."""

    form = read_multipart_form(content_type=request.content_type, body=request.body)
    for name in file_name_list:
        if name not in form.file_dict:
            raise MultipartFormRefusedError(f"the request has no file part {name!r}")

    return form


def build_voices_reply(list_voices: Callable[[], list[dict]]) -> RouteReply:
    """Give me the voices of `GET /v1/voices`: `{"object": "list", "data": [{"engine", "id", "label", "language", "kind"}]}`,
    the stock voices of the engines that ship their own and the sounds saved to copy a voice from."""

    return _build_json_reply({"object": "list", "data": list_voices()})


def build_voice_save_reply(request: RouteRequest,
                           save_voice: Callable[[str, str, bytes], str],
                           describe_voice: Callable[[str], bytes] | None = None,
                           describing_model_name: str = "",
                           missing_model_name_list: list[str] | None = None,
                           model_lock: threading.Lock | None = None) -> RouteReply:
    """Give me the answer of `POST /v1/voices`: a sound saved under the form's `name` field, answered as
    `{"id": "clone:<name>"}`. The sound is the form's `file` part, or, with no file, a voice `describe_voice` makes from the
    form's `description` field ("a calm older man, slow, warm"), while no other request holds a model. A form with no name,
    no file and no description, a sound that cannot be saved or a description that makes no voice is refused with its
    reason; a description where the describing model is not installed is HTTP 503."""

    try:
        form = _read_form(request=request, file_name_list=[])
        description = form.field_dict.get("description", "").strip()
        if "file" in form.file_dict:
            sound = form.file_dict["file"]
            file_name, content = sound.file_name, sound.content
        elif not description:
            raise MultipartFormRefusedError("the request has no file part 'file' and no 'description' field")
        elif describe_voice is None:
            return _build_bad_request_reply(message="this server makes no voice from a description: send a 'file'")
        elif describing_model_name in (missing_model_name_list or []):
            return build_missing_model_reply(kind="speech", model=describing_model_name)
        elif not form.field_dict.get("name", "").strip():
            raise MultipartFormRefusedError("a voice made from a description needs a 'name' to be saved under")
        else:
            with model_lock or threading.Lock():
                file_name, content = "voice.wav", describe_voice(description)
        voice = save_voice(form.field_dict.get("name", ""), file_name, content)
    except (MultipartFormRefusedError, SavedVoiceError, ValueError) as refused:
        return _build_bad_request_reply(message=str(refused))

    return _build_json_reply({"id": voice})


def _asks_for_word_times(field_dict: dict[str, str]) -> bool:
    """Say whether a transcription form asks for word times: OpenAI's `timestamp_granularities[]=word` (also without the
    brackets), or the short `words=1`."""

    granularity = field_dict.get("timestamp_granularities[]") or field_dict.get("timestamp_granularities") or ""
    return "word" in [part.strip() for part in granularity.split(",")] or field_dict.get("words", "").lower() in ("1", "true")


def build_transcription_reply(request: RouteRequest,
                              transcribe: Callable[[bytes, str], str],
                              model_lock: threading.Lock,
                              transcribe_words: Callable[[bytes, str], dict] | None = None) -> RouteReply:
    """Give me the words of the recording a `POST /v1/audio/transcriptions` request carries as its `file`, written down
    by `transcribe` while no other request holds a model, answered as `{"text": "..."}`. A form that asks for word times
    (`timestamp_granularities[]=word` or `words=1`) is answered with the document `transcribe_words` gives instead: the
    verbose JSON with `words` and `segments`; a server with no such function refuses it. A recording the model cannot read is
    refused with its reason."""

    try:
        form = _read_form(request=request, file_name_list=["file"])
    except MultipartFormRefusedError as refused:
        return _build_bad_request_reply(message=str(refused))
    is_words_request = _asks_for_word_times(form.field_dict)
    if is_words_request and transcribe_words is None:
        return _build_bad_request_reply(message="this server gives no word times: ask for the plain text")
    try:
        with model_lock:
            if is_words_request:
                answer = transcribe_words(form.file_dict["file"].content, form.field_dict.get("language", ""))
            else:
                answer = {"text": transcribe(form.file_dict["file"].content, form.field_dict.get("language", ""))}
    except ValueError as unreadable:
        # the transcription function refuses a recording that is empty, too long or no sound with a ValueError whose
        # message the person who recorded it reads
        return _build_bad_request_reply(message=str(unreadable))

    return _build_json_reply(answer)


def _build_unavailable_picture_reply(model: str,
                                     find_unavailable_reason: Callable[[str], str | None] | None) -> RouteReply | None:
    """Give me the refusal of a picture request for an image model this machine cannot run (HTTP 503 `model_not_available`
    with the reason), or None when it can."""

    host_reason = find_unavailable_reason(model) if find_unavailable_reason is not None else None
    if host_reason is None:
        return None

    return build_error_reply(status=503, error_type="model_not_available",
                             message=f"the image model {model!r} cannot run on this machine: {host_reason}")


def build_images_reply(request_body: bytes,
                       picture_model_name_list: list[str],
                       missing_model_name_list: list[str],
                       draw_picture: Callable[[PictureRequest], Image.Image],
                       model_lock: threading.Lock,
                       find_unavailable_reason: Callable[[str], str | None] | None = None) -> RouteReply:
    """Give me the picture a `POST /v1/images/generations` body asks for, drawn by `draw_picture` while no other request
    holds a model; a body that is not JSON, names no served model or misses a field is refused, a size the model refuses
    is HTTP 400, and a model this machine cannot run (`find_unavailable_reason` gives its reason) is HTTP 503
    `model_not_available` with the reason."""

    try:
        request = image_wire_service.read_picture_request_body(body=_parse_json_object(request_body=request_body))
    except (ValueError, PictureRequestRefusedError) as refused:
        return _build_bad_request_reply(message=str(refused))
    if request.model not in picture_model_name_list and request.model not in missing_model_name_list:
        return build_error_reply(status=404, error_type="model_not_found",
                                 message=f"no model {request.model!r}: the image models are {picture_model_name_list}")
    unavailable_reply = _build_unavailable_picture_reply(model=request.model, find_unavailable_reason=find_unavailable_reason)
    if unavailable_reply is not None:
        return unavailable_reply
    if request.model in missing_model_name_list:
        return build_missing_model_reply(kind="image", model=request.model)
    try:
        with model_lock:
            picture = draw_picture(request)
    except ValueError as refused:
        # the model refuses a size it cannot draw with a ValueError whose message says so
        return _build_bad_request_reply(message=str(refused))

    return _build_picture_item_reply(picture=picture)


def build_image_edits_reply(request: RouteRequest,
                            picture_model_name_list: list[str],
                            reference_model_name_list: list[str],
                            missing_model_name_list: list[str],
                            draw_picture: Callable[[PictureRequest], Image.Image],
                            model_lock: threading.Lock,
                            find_unavailable_reason: Callable[[str], str | None] | None = None) -> RouteReply:
    """Give me the picture a `POST /v1/images/edits` form asks for, drawn from its words and the reference pictures it
    carries as `image[]`, while no other request holds a model; a model that takes no reference pictures is refused,
    naming the ones that do, and a model this machine cannot run (`find_unavailable_reason` gives its reason) is HTTP 503
    `model_not_available` with the reason."""

    try:
        form = read_multipart_form(content_type=request.content_type, body=request.body)
        reference_list = tuple(part.content for name, part in form.file_list
                               if name in image_wire_service.REFERENCE_FILE_NAMES)
        picture_request = image_wire_service.read_picture_form(field_dict=form.field_dict, reference_list=reference_list)
    except (MultipartFormRefusedError, PictureRequestRefusedError) as refused:
        return _build_bad_request_reply(message=str(refused))
    if picture_request.model not in picture_model_name_list and picture_request.model not in missing_model_name_list:
        return build_error_reply(status=404, error_type="model_not_found",
                                 message=f"no model {picture_request.model!r}: the image models are {picture_model_name_list}")
    unavailable_reply = _build_unavailable_picture_reply(model=picture_request.model,
                                                         find_unavailable_reason=find_unavailable_reason)
    if unavailable_reply is not None:
        return unavailable_reply
    if picture_request.model in missing_model_name_list:
        return build_missing_model_reply(kind="image", model=picture_request.model)
    if picture_request.model not in reference_model_name_list:
        return _build_bad_request_reply(message=f"{picture_request.model!r} draws from words only: the models that take "
                                                f"reference pictures are {reference_model_name_list}")
    try:
        with model_lock:
            picture = draw_picture(picture_request)
    except ValueError as unreadable:
        # a reference that is no picture is refused by the drawing with a ValueError whose message says so
        return _build_bad_request_reply(message=str(unreadable))

    return _build_picture_item_reply(picture=picture)


def build_background_removal_reply(request: RouteRequest,
                                   model_name: str,
                                   missing_model_name_list: list[str],
                                   remove_background: Callable[[bytes], Image.Image],
                                   model_lock: threading.Lock) -> RouteReply:
    """Give me the cut-out of the picture a `POST /v1/images/background-removal` request carries as its `image`, made by
    `remove_background` while no other request holds a model, as a PNG with its background clear; the form's `model`
    field may name the model, and a form with no picture or a file that is no picture is refused with its reason. The form's
    `output` field is `cutout` (the default) or `mask`: the singer's mask, white where she is, grown by `grow` pixels and
    softened over `soften` pixels at its edge, as a grey PNG in the same answer."""

    try:
        form = _read_form(request=request, file_name_list=["image"])
        output = form.field_dict.get("output", CUTOUT_OUTPUT)
        if output not in (CUTOUT_OUTPUT, MASK_OUTPUT):
            raise ValueError(f"`output` must be {CUTOUT_OUTPUT!r} or {MASK_OUTPUT!r}, not {output!r}")
        grow = int(form.field_dict.get("grow", singer_mask_service.GROW_PIXELS))
        soften = int(form.field_dict.get("soften", singer_mask_service.SOFTEN_PIXELS))
        if grow < 0 or soften < 0:
            raise ValueError("`grow` and `soften` are a number of pixels, 0 or more")
    except (MultipartFormRefusedError, ValueError) as refused:
        return _build_bad_request_reply(message=str(refused))
    model = form.field_dict.get("model") or model_name
    if model in missing_model_name_list:
        return build_missing_model_reply(kind="background-removal", model=model)
    if model != model_name:
        return build_error_reply(status=404, error_type="model_not_found",
                                 message=f"no model {model!r}: the background removal model is {model_name!r}")
    try:
        with model_lock:
            cutout = remove_background(form.file_dict["image"].content)
    except ValueError as unreadable:
        # the remover refuses a file it cannot open as a picture with a ValueError whose message says so
        return _build_bad_request_reply(message=str(unreadable))
    if output == MASK_OUTPUT:
        cutout = singer_mask_service.build_singer_mask(cutout=cutout, grow_pixels=grow, soften_pixels=soften)

    return _build_picture_item_reply(picture=cutout)


def build_voice_split_reply(request: RouteRequest,
                            model_name: str,
                            missing_model_name_list: list[str],
                            split_voice: Callable[[bytes, str], bytes],
                            model_lock: threading.Lock,
                            find_unavailable_reason: Callable[[str], str | None] | None = None) -> RouteReply:
    """Give me the WAV of one part of the song a `POST /v1/audio/separations` request carries as its `file`, split by
    `split_voice` while no other request holds a model; the form's `stem` field names the part (`vocals`, `drums`, `bass` or
    `other`, default `vocals`) and its `model` field the model. A form with no song or a part the model does not give is
    refused with its reason, an unknown model is HTTP 404, a model this machine cannot run is HTTP 503 `model_not_available`
    and a model it has not installed is HTTP 503 `model_not_installed`."""

    try:
        form = _read_form(request=request, file_name_list=["file"])
    except MultipartFormRefusedError as refused:
        return _build_bad_request_reply(message=str(refused))
    model = form.field_dict.get("model") or model_name
    if model != model_name:
        return build_error_reply(status=404, error_type="model_not_found",
                                 message=f"no model {model!r}: the voice split model is {model_name!r}")
    host_reason = find_unavailable_reason(model) if find_unavailable_reason is not None else None
    if host_reason is not None:
        return build_error_reply(status=503, error_type="model_not_available",
                                 message=f"the voice split model {model!r} cannot run on this machine: {host_reason}")
    if model in missing_model_name_list:
        return build_missing_model_reply(kind="audio-separation", model=model)
    try:
        with model_lock:
            part_bytes = split_voice(form.file_dict["file"].content, form.field_dict.get("stem", "vocals"))
    except ValueError as refused:
        # the splitter refuses a part it does not give with a ValueError whose message says so
        return _build_bad_request_reply(message=str(refused))

    return RouteReply(status=200, content_type="audio/wav", body=part_bytes)


def build_upscale_reply(request: RouteRequest,
                        model_name: str,
                        missing_model_name_list: list[str],
                        upscale: Callable[[bytes], Image.Image],
                        model_lock: threading.Lock) -> RouteReply:
    """Give me the photo a `POST /v1/images/upscale` request carries as its `image`, four times as wide and as tall, made
    by `upscale` while no other request holds a model, as a PNG; the form's `model` field may name the model, and a form
    with no picture or a file that is no picture is refused with its reason."""

    try:
        form = _read_form(request=request, file_name_list=["image"])
    except MultipartFormRefusedError as refused:
        return _build_bad_request_reply(message=str(refused))
    model = form.field_dict.get("model") or model_name
    if model in missing_model_name_list:
        return build_missing_model_reply(kind="upscale", model=model)
    if model != model_name:
        return build_error_reply(status=404, error_type="model_not_found",
                                 message=f"no model {model!r}: the photo enlarger is {model_name!r}")
    try:
        with model_lock:
            enlarged = upscale(form.file_dict["image"].content)
    except ValueError as unreadable:
        # the enlarger refuses a file it cannot open as a picture with a ValueError whose message says so
        return _build_bad_request_reply(message=str(unreadable))

    return _build_picture_item_reply(picture=enlarged)


def build_points_reply(request: RouteRequest,
                       model_name: str,
                       missing_model_name_list: list[str],
                       find_points: Callable[[bytes, str], list[dict]],
                       model_lock: threading.Lock) -> RouteReply:
    """Give me the points of the picture a `POST /v1/images/points` request carries as its `image` that its `prompt`
    names ("Point to each engine."), found by `find_points` while no other request holds a model, as `{"created",
    "model", "data": [{"label", "x", "y"}]}` in the picture's pixels; the form's `model` field may name the model, and a
    form with no picture, no sentence or a file that is no picture is refused with its reason."""

    try:
        form = _read_form(request=request, file_name_list=["image"])
    except MultipartFormRefusedError as refused:
        return _build_bad_request_reply(message=str(refused))
    prompt = form.field_dict.get("prompt", "").strip()
    if not prompt:
        return _build_bad_request_reply(message="the form has no 'prompt': the sentence naming what to point at, "
                                                "such as \"Point to each engine.\"")
    model = form.field_dict.get("model") or model_name
    if model in missing_model_name_list:
        return build_missing_model_reply(kind="pointing", model=model)
    if model != model_name:
        return build_error_reply(status=404, error_type="model_not_found",
                                 message=f"no model {model!r}: the pointing model is {model_name!r}")
    try:
        with model_lock:
            point_list = find_points(form.file_dict["image"].content, prompt)
    except ValueError as unreadable:
        # the pointer refuses a file it cannot open as a picture with a ValueError whose message says so
        return _build_bad_request_reply(message=str(unreadable))

    return _build_json_reply({"created": int(time.time()), "model": model, "data": point_list})


def build_svg_reply(request: RouteRequest,
                    model_name: str,
                    missing_model_name_list: list[str],
                    draw_svg: Callable[[bytes], str],
                    model_lock: threading.Lock) -> RouteReply:
    """Give me the picture a `POST /v1/images/svg` request carries as its `image`, redrawn by `draw_svg` while no other
    request holds a model, as `{"created", "model", "data": [{"svg"}]}`; the form's `model` field may name the model,
    and a form with no picture or a file that is no picture is refused with its reason."""

    try:
        form = _read_form(request=request, file_name_list=["image"])
    except MultipartFormRefusedError as refused:
        return _build_bad_request_reply(message=str(refused))
    model = form.field_dict.get("model") or model_name
    if model in missing_model_name_list:
        return build_missing_model_reply(kind="svg-drawing", model=model)
    if model != model_name:
        return build_error_reply(status=404, error_type="model_not_found",
                                 message=f"no model {model!r}: the SVG drawing model is {model_name!r}")
    try:
        with model_lock:
            svg_text = draw_svg(form.file_dict["image"].content)
    except ValueError as unreadable:
        # the drawer refuses a file it cannot open as a picture with a ValueError whose message says so
        return _build_bad_request_reply(message=str(unreadable))

    return _build_json_reply({"created": int(time.time()), "model": model, "data": [{"svg": svg_text}]})


def _read_music_request(body: dict,
                        model_name: str) -> tuple[str, str, float]:
    """Give me the model, the description and the seconds a `POST /v1/audio/music` body asks for; ValueError saying what
    is wrong."""

    description = body.get("input")
    if not isinstance(description, str) or not description.strip():
        raise ValueError("the request needs `input`: a description of the music's style and mood")
    seconds = body.get("seconds")
    if isinstance(seconds, bool) or not isinstance(seconds, (int, float)):
        raise ValueError("the request needs `seconds`: how long the music lasts, a number")

    return str(body.get("model") or model_name), description, float(seconds)


def build_music_reply(request: RouteRequest,
                      handles: HostHandles,
                      model_lock: threading.Lock) -> RouteReply:
    """Give me the WAV of the new music a `POST /v1/audio/music` body `{"model", "input", "seconds"}` asks for, made by
    `handles.make_music` while no other request holds a model (the model is the first music model when the body names
    none); a body that is not JSON, has no description, or asks for a length the maker refuses is refused with its
    reason, an unknown model is HTTP 404, a model this machine cannot run is HTTP 503 `model_not_available` with the reason
    and a model it has not installed is HTTP 503 `model_not_installed`."""

    try:
        body = _parse_json_object(request_body=request.body)
        model, description, seconds = _read_music_request(body=body, model_name=handles.music_model_name_list[0])
    except ValueError as refused:
        return _build_bad_request_reply(message=str(refused))
    if model not in handles.music_model_name_list:
        return build_error_reply(status=404, error_type="model_not_found",
                                 message=f"no model {model!r}: the music models are {handles.music_model_name_list}")
    host_reason = handles.find_unavailable_reason(model) if handles.find_unavailable_reason is not None else None
    if host_reason is not None:
        return build_error_reply(status=503, error_type="model_not_available",
                                 message=f"the music model {model!r} cannot run on this machine: {host_reason}")
    if model in handles.missing_model_name_list:
        return build_missing_model_reply(kind="music", model=model)
    try:
        with model_lock:
            samples, sample_rate = handles.make_music(model, description, seconds)
    except ValueError as refused:
        # the maker refuses a length out of its range with a ValueError whose message says so
        return _build_bad_request_reply(message=str(refused))
    buffer = io.BytesIO()
    soundfile.write(file=buffer, data=samples, samplerate=sample_rate, format="WAV", subtype="PCM_16")

    return RouteReply(status=200, content_type="audio/wav", body=buffer.getvalue())


def _build_job_reply(job: VideoJobState) -> RouteReply:
    body = {"id": job.job_id, "object": "video", "model": job.model, "status": job.status}
    if job.seconds is not None:
        body.update({"seconds": f"{job.seconds:g}", "size": job.size})
    if job.status == FAILED:
        body["error"] = {"message": job.error, "type": "server_error"}

    return _build_json_reply(body)


def _read_shot_request(form: MultipartFormResult,
                       model: str) -> VideoShotRequest:
    """Give me the shot a `POST /v1/videos` form asks a video model for: the `prompt`, the `seconds` (default 5), the
    `size` (default 480x832), the `seed` (default 7), the `negative_prompt` and the `model_path` of weights to use; ValueError
    saying what is wrong. The reference picture is a file part, not read here."""

    prompt = form.field_dict.get("prompt", "").strip()
    if not prompt:
        raise ValueError("the request needs `prompt`: what the shot shows, in words")
    try:
        seconds = float(form.field_dict.get("seconds", video_generation_service.MAX_SECONDS))
        seed = int(form.field_dict.get("seed", video_generation_service.DEFAULT_SEED))
    except ValueError as not_number:
        raise ValueError("`seconds` must be a number and `seed` a whole number") from not_number
    video_generation_service.calculate_frame_count(seconds=seconds)
    width, height = video_generation_service.parse_size(size=form.field_dict.get("size", video_generation_service.DEFAULT_SIZE))
    model_path_text = form.field_dict.get("model_path", "").strip()
    model_path = Path(model_path_text).expanduser() if model_path_text else None
    if model_path is not None and not model_path.exists():
        raise ValueError(f"`model_path` names no file or folder on this machine: {model_path_text!r}")

    return VideoShotRequest(model=model, prompt=prompt, negative_prompt=form.field_dict.get("negative_prompt", "").strip(),
                            seconds=seconds, width=width, height=height, seed=seed, model_path=model_path)


def _build_shot_create_reply(form: MultipartFormResult,
                             model: str,
                             registry: VideoJobRegistry,
                             handles: HostHandles) -> RouteReply:
    """Give me the job in which the video model `model` makes the shot the form asks for."""

    try:
        shot = _read_shot_request(form=form, model=model)
    except ValueError as refused:
        return _build_bad_request_reply(message=str(refused))
    reference = form.file_dict.get("input_reference")
    if reference is not None and model not in video_generation_service.REFERENCE_MODEL_NAME_LIST:
        return _build_bad_request_reply(message=f"the model {model!r} takes no reference picture: send `input_reference` "
                                                f"to {video_generation_service.REFERENCE_MODEL_NAME_LIST}")
    host_reason = handles.find_unavailable_reason(model) if handles.find_unavailable_reason is not None else None
    if host_reason is not None:
        return build_error_reply(status=503, error_type="model_not_available",
                                 message=f"the video model {model!r} cannot run on this machine: {host_reason}")
    if model in handles.missing_model_name_list and shot.model_path is None:
        return build_missing_model_reply(kind="video", model=model)

    return _build_job_reply(job=registry.start_shot_job(shot=shot, reference=reference))


def build_video_create_reply(request: RouteRequest,
                             registry: VideoJobRegistry,
                             handles: HostHandles) -> RouteReply:
    """Give me the job a `POST /v1/videos` request starts, on a thread of its own; the answer comes at once, with the job's
    id. A presenter model (the first one when the request names none) makes the face (`input_reference`) speak the narration
    (`audio`); a video model makes a shot from the `prompt`, the `seconds`, the `size`, the `seed` and, for a model that takes
    one, a reference picture (`input_reference`), from the weights of the file or folder `model_path` names when it names one.
    A request that is wrong is HTTP 400, an unknown model HTTP 404, and a model this machine cannot run or has not installed
    is HTTP 503 (`model_not_available` with the reason, `model_not_installed` naming the setup command), with no job
    started."""

    try:
        form = _read_form(request=request, file_name_list=[])
    except MultipartFormRefusedError as refused:
        return _build_bad_request_reply(message=str(refused))
    model_name_list = [*handles.presenter_model_name_list, *handles.video_model_name_list]
    model = form.field_dict.get("model") or model_name_list[0]
    if model in handles.video_model_name_list:
        return _build_shot_create_reply(form=form, model=model, registry=registry, handles=handles)
    if model not in handles.presenter_model_name_list:
        return build_error_reply(status=404, error_type="model_not_found",
                                 message=f"no model {model!r}: the presenter and video models are {model_name_list}")
    missing_part_list = [name for name in ("input_reference", "audio") if name not in form.file_dict]
    if missing_part_list:
        return _build_bad_request_reply(message=f"the request has no file part {missing_part_list[0]!r}")
    host_reason = handles.find_unavailable_reason(model) if handles.find_unavailable_reason is not None else None
    if host_reason is not None:
        return build_error_reply(status=503, error_type="model_not_available",
                                 message=f"the presenter model {model!r} cannot run on this machine: {host_reason}")
    if model in handles.missing_model_name_list:
        return build_missing_model_reply(kind="presenter", model=model)
    job = registry.start_job(model=model, face=form.file_dict["input_reference"], audio=form.file_dict["audio"],
                             prompt=form.field_dict.get("prompt", ""))

    return _build_job_reply(job=job)


def build_video_reply(request: RouteRequest,
                      registry: VideoJobRegistry) -> RouteReply:
    """Give me the answer of `GET /v1/videos/{id}` (the job, after it has ended when the query says `wait=1`) or of
    `GET /v1/videos/{id}/content` (the clip of a completed job, which is fetched once)."""

    job_id, _, tail = request.path[len(VIDEOS_PREFIX):].partition("/")
    job = registry.find_job(job_id=job_id)
    if job is None:
        return build_error_reply(status=404, error_type="not_found", message=f"no video job {job_id!r}")
    if tail == "content":
        if job.status != COMPLETED:
            return build_error_reply(status=409, error_type="invalid_request_error",
                                     message=f"the video job {job_id!r} is {job.status}: it has no clip to fetch")

        try:
            clip = registry.take_clip(job=job)
        except KeyError:
            return build_error_reply(status=404, error_type="not_found", message=f"the clip of the video job {job_id!r} was already fetched")

        return RouteReply(status=200, content_type="video/mp4", body=clip)
    if tail:
        return build_error_reply(status=404, error_type="not_found", message=f"{request.path} is not served")
    if "wait=1" in request.query.split("&"):
        job.is_over.wait()

    return _build_job_reply(job=job)
