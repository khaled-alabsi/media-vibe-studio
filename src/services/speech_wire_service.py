"""The body of a `POST /v1/audio/speech` request: written by the program that asks for an animation, read by the server that
speaks it, so both sides keep the same fields.

The fields are OpenAI's (`model` is the engine, `voice`, `input`, `speed`, `response_format`) and three of ours that a
provider that does not know them ignores: `language`, `instructions` (the animation's mood), `personality` (the voice
personality whose settings speak that mood) and, for Chatterbox, `exaggeration` and `cfg_weight`. ZONOS3-Mini's `controls`, `seed`, `controlSpans` and `steer` (`{hold, onsetSeconds,
rampSeconds}`, how its numbers are released over the line) are optional too.
"""

from __future__ import annotations

from pydantic import ValidationError

from models.speech_request import SpeechRequest
from models.speech_request_errors import SpeechRequestRefusedError
from models.zonos3_steer_settings import Zonos3SteerSettings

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
    if request.controls is not None:
        body["controls"] = request.controls
    if request.seed is not None:
        body["seed"] = request.seed
    if request.control_spans is not None:
        body["controlSpans"] = request.control_spans
    if request.steer is not None:
        body["steer"] = request.steer.model_dump(by_alias=True, exclude_none=True)

    return body


def _read_controls_field(body: dict,
                         field: str) -> dict[str, float] | None:
    value = body.get(field)
    if value is None:
        return None
    if not isinstance(value, dict) or any(isinstance(number, bool) or not isinstance(number, (int, float))
                                          for number in value.values()):
        raise SpeechRequestRefusedError(f"{field!r} must be an object of voice numbers, not {value!r}")

    return {name: float(number) for name, number in value.items()}


def _read_span_list_field(body: dict) -> list[dict] | None:
    value = body.get("controlSpans")
    if value is None:
        return None
    is_span_list = isinstance(value, list) and all(
        isinstance(span, dict) and isinstance(span.get("start"), int) and isinstance(span.get("end"), int)
        and isinstance(span.get("controls"), dict) for span in value)
    if not is_span_list:
        raise SpeechRequestRefusedError(f"'controlSpans' must be a list of {{start, end, controls}}, not {value!r}")

    return value


def _read_seed_field(body: dict) -> int | None:
    seed = _read_number_field(body=body, field="seed", default=None)

    return None if seed is None else int(seed)


def _read_steer_field(body: dict) -> Zonos3SteerSettings | None:
    value = body.get("steer")
    if value is None:
        return None
    try:
        return Zonos3SteerSettings.model_validate(value)
    except ValidationError as wrong:
        raise SpeechRequestRefusedError(f"'steer' must be an object of {{hold (0 to 1), onsetSeconds, rampSeconds (0 to 600)}}, "
                                        f"not {value!r}: {wrong.errors()[0]['msg']}") from wrong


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
                         personality=_read_optional_text_field(body=body, field="personality"),
                         controls=_read_controls_field(body=body, field="controls"),
                         seed=_read_seed_field(body=body),
                         control_spans=_read_span_list_field(body=body),
                         steer=_read_steer_field(body=body))
