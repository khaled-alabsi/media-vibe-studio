"""The body of a `POST /v1/audio/speech` request: written by the program that asks for an animation, read by the server that
speaks it, so both sides keep the same fields.

The fields are OpenAI's (`model` is the engine, `voice`, `input`, `speed`, `response_format`) and three of ours that a
provider that does not know them ignores: `language`, `instructions` (the animation's mood), `personality` (the voice
personality whose settings speak that mood) and, for Chatterbox, `exaggeration` and `cfg_weight`.
"""

from __future__ import annotations

from models.speech_request import SpeechRequest
from models.speech_request_errors import SpeechRequestRefusedError

RESPONSE_FORMAT = "wav"                                       # the one format every engine's samples are sent as


def _read_text_field(body: dict,
                     field: str) -> str:
    value = body.get(field)
    if not isinstance(value, str) or not value:
        raise SpeechRequestRefusedError(f"the request has no {field!r}: it must be a non-empty text")

    return value


def _read_optional_text_field(body: dict,
                              field: str) -> str:
    value = body.get(field)
    if value is None:
        return ""
    if not isinstance(value, str):
        raise SpeechRequestRefusedError(f"{field!r} must be a text, not {value!r}")

    return value


def _read_number_field(body: dict,
                       field: str,
                       default: float | None) -> float | None:
    value = body.get(field)
    if value is None:
        return default
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise SpeechRequestRefusedError(f"{field!r} must be a number, not {value!r}")

    return float(value)


def build_speech_request_body(request: SpeechRequest,
                              model: str) -> dict:
    """Give me the JSON body that asks a server for `request`, naming `model` (the engine, unless the provider's own
    model name is set)."""

    body = {"model": model, "voice": request.voice, "input": request.text, "speed": request.speed,
            "response_format": RESPONSE_FORMAT, "language": request.language}
    if request.mood:
        body["instructions"] = request.mood
    if request.exaggeration is not None:
        body["exaggeration"] = request.exaggeration
    if request.cfg_weight is not None:
        body["cfg_weight"] = request.cfg_weight
    if request.personality:
        body["personality"] = request.personality

    return body


def read_speech_request_body(body: dict) -> SpeechRequest:
    """Give me the animation of speech a request body asks for; a missing or wrong field is refused by its name."""

    response_format = body.get("response_format", RESPONSE_FORMAT)
    if response_format != RESPONSE_FORMAT:
        raise SpeechRequestRefusedError(f"'response_format' {response_format!r} is not served: this server sends "
                                        f"{RESPONSE_FORMAT!r}")

    return SpeechRequest(engine=_read_text_field(body=body, field="model"),
                         voice=_read_text_field(body=body, field="voice"),
                         text=_read_text_field(body=body, field="input"),
                         speed=_read_number_field(body=body, field="speed", default=1.0),
                         language=_read_text_field(body=body, field="language"),
                         mood=_read_optional_text_field(body=body, field="instructions"),
                         exaggeration=_read_number_field(body=body, field="exaggeration", default=None),
                         cfg_weight=_read_number_field(body=body, field="cfg_weight", default=None),
                         personality=_read_optional_text_field(body=body, field="personality"))
