"""The answer to each request the model server takes, in the known providers' shapes: a model list for `GET /v1/models`
and a WAV file for `POST /v1/audio/speech`; a refusal is `{"error": {"message", "type"}}` with the HTTP status that fits."""

from __future__ import annotations

import io
import json
import threading
from typing import Callable

import numpy as np
import soundfile

from model_server.host_device import HostDevice
from model_server.route_reply import RouteReply
from models.speech_request import SpeechRequest
from models.speech_request_errors import SpeechRequestRefusedError
from services import speech_wire_service

JSON_TYPE = "application/json"
OWNER_NAME = "media-vibe-studio"                              # `owned_by` of every model this server lists


def build_error_reply(status: int,
                      error_type: str,
                      message: str) -> RouteReply:
    """Give me the refusal a provider sends: HTTP `status` and `{"error": {"message", "type"}}`."""

    body = json.dumps({"error": {"message": message, "type": error_type}}).encode("utf-8")

    return RouteReply(status=status, content_type=JSON_TYPE, body=body)


def build_models_reply(speech_engine_name_list: list[str],
                       device: HostDevice) -> RouteReply:
    """Give me the list of the models this server speaks with, as `GET /v1/models` answers it."""

    model_list = [{"id": engine, "object": "model", "owned_by": OWNER_NAME, "kind": "speech", "device": device.backend}
                  for engine in speech_engine_name_list]
    body = json.dumps({"object": "list", "data": model_list}).encode("utf-8")

    return RouteReply(status=200, content_type=JSON_TYPE, body=body)


def build_speech_reply(request_body: bytes,
                       speech_engine_name_list: list[str],
                       speak: Callable[[SpeechRequest], tuple[np.ndarray, int]],
                       model_lock: threading.Lock) -> RouteReply:
    """Give me the WAV of the beat a `POST /v1/audio/speech` body asks for, spoken by `speak` while no other request
    holds a model; a body that is not JSON, names no engine or misses a field is refused."""

    try:
        body = json.loads(request_body)
    except json.JSONDecodeError as not_json:
        return build_error_reply(status=400, error_type="invalid_request_error",
                                 message=f"the request body is not JSON: {not_json}")
    if not isinstance(body, dict):
        return build_error_reply(status=400, error_type="invalid_request_error",
                                 message="the request body must be a JSON object")
    try:
        request = speech_wire_service.read_speech_request_body(body=body)
    except SpeechRequestRefusedError as refused:
        return build_error_reply(status=400, error_type="invalid_request_error", message=str(refused))
    if request.engine not in speech_engine_name_list:
        return build_error_reply(status=404, error_type="model_not_found",
                                 message=f"no model {request.engine!r}: the speech models are {speech_engine_name_list}")
    with model_lock:
        samples, sample_rate = speak(request)
    buffer = io.BytesIO()
    soundfile.write(file=buffer, data=samples, samplerate=sample_rate, format="WAV", subtype="PCM_16")

    return RouteReply(status=200, content_type="audio/wav", body=buffer.getvalue())
