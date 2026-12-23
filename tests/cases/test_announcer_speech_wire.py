"""A speech request may carry the voice numbers of one line (`controls`), its `seed` and numbers on some words
(`controlSpans`): the announcer opening needs them, since each line of it is spoken with its own. A request that carries
none is sent and read as it always was."""

from __future__ import annotations

import json

from support import harness

from models.speech_request import SpeechRequest
from models.speech_request_errors import SpeechRequestRefusedError
from services import speech_wire_service

SPAN_LIST = [{"start": 0, "end": 5, "controls": {"emotions.angry": 3.0}}]


def _build_controlled_request() -> SpeechRequest:
    return SpeechRequest(engine="zonos3", voice="Thaddeus", text="Qwhen... three point six!", speed=1.0, language="en", mood="",
                         controls={"delivery.loud": 4.0}, seed=52, control_spans=SPAN_LIST)


def test_a_request_with_voice_numbers_a_seed_and_spans_travels_through_the_wire_and_back():
    body = speech_wire_service.build_speech_request_body(request=_build_controlled_request(), model="zonos3")
    harness.check("the body carries the numbers, the seed and the spans",
                  body["controls"] == {"delivery.loud": 4.0} and body["seed"] == 52 and body["controlSpans"] == SPAN_LIST, str(body))
    read = speech_wire_service.read_speech_request_body(body=json.loads(json.dumps(body)))
    harness.check("the server reads the same request back", read == _build_controlled_request(), str(read))


def test_a_request_without_voice_numbers_is_sent_and_read_as_it_always_was():
    request = SpeechRequest(engine="zonos3", voice="Wyatt", text="Hello.", speed=1.0, language="en", mood="calm")
    body = speech_wire_service.build_speech_request_body(request=request, model="zonos3")
    harness.check("no numbers, seed or spans in the body", not {"controls", "seed", "controlSpans"} & set(body), str(body))
    read = speech_wire_service.read_speech_request_body(body=body)
    harness.check("the request reads back with none", (read.controls, read.seed, read.control_spans) == (None, None, None), str(read))


def test_a_body_with_numbers_that_are_not_numbers_is_refused_by_name():
    for field, value in (("controls", {"delivery.loud": "loud"}), ("controls", ["x"]), ("seed", "seven"),
                         ("controlSpans", [{"start": 0}]), ("controlSpans", "all")):
        body = {"model": "zonos3", "voice": "Wyatt", "input": "Hi.", "language": "en", field: value}
        try:
            speech_wire_service.read_speech_request_body(body=body)
            harness.check(f"{field}={value!r} is refused", False, "it was read")
        except SpeechRequestRefusedError as refused:
            harness.check(f"{field}={value!r} is refused and the field is named", field in str(refused), str(refused))
