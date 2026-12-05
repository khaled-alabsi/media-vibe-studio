"""A speech request may carry the voice numbers of one line (`controls`), its `seed` and numbers on some words
(`controlSpans`): the announcer opening needs them, since each line of it is spoken with its own. A request that carries
none is sent and read as it always was."""

from __future__ import annotations

import json

from support import harness
from support import model_server_fakes

import config
from models.speech_request import SpeechRequest
from models.speech_request_errors import SpeechRequestRefusedError
from services import speech_wire_service
from services import tts_service
from services import zonos3_speech_service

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


def test_zonos3_is_asked_for_the_numbers_the_line_names_in_place_of_its_mood_and_with_its_seed_and_spans():
    body = zonos3_speech_service.build_request_body(request=SpeechRequest(engine="zonos3", voice="Thaddeus",
                                                                          text="Qwhen... three point six!", speed=1.0,
                                                                          language="en", mood="",
                                                                          controls={"delivery.loud": 4.0}, seed=52,
                                                                          control_spans=SPAN_LIST))
    harness.check("the body has the line's numbers, its seed and its spans, and Thaddeus's id",
                  body["controls"] == {"delivery.loud": 4.0} and body["seed"] == 52 and body["control_spans"] == SPAN_LIST
                  and body["speaker_embedding_id"] == "default_3c00e421e684f949", str(body))
    plain = zonos3_speech_service.build_request_body(request=SpeechRequest(engine="zonos3", voice="Thaddeus", text="Hi.",
                                                                           speed=1.0, language="en", mood="sad"))
    harness.check("a mood with no numbers given still uses the mood table, with the program's seed",
                  plain["controls"] == {"emotions.sad": 5} and plain["seed"] == zonos3_speech_service.SEED
                  and "control_spans" not in plain, str(plain))


def test_the_voice_server_hands_a_controlled_request_to_zonos3_and_refuses_it_for_another_engine():
    call_list: list[dict] = []
    saved_speaker = zonos3_speech_service.speak_zonos3

    def stand_in(request: SpeechRequest):
        call_list.append({"controls": request.controls, "seed": request.seed, "control_spans": request.control_spans})

        return model_server_fakes.build_tone(seconds=0.2), model_server_fakes.SAMPLE_RATE

    zonos3_speech_service.speak_zonos3 = stand_in
    try:
        tts_service.synthesize_speech(request=_build_controlled_request())
        try:
            tts_service.synthesize_speech(request=SpeechRequest(engine="kokoro", voice="af_heart", text="Hi.", speed=1.0,
                                                                language="en", mood="", controls={"delivery.loud": 4.0}))
            harness.check("another engine is refused", False, "it was spoken")
        except tts_service.NarrationUnavailable as refused:
            harness.check("another engine is refused, saying only ZONOS3-Mini takes them", "ZONOS3-Mini" in str(refused), str(refused))
    finally:
        zonos3_speech_service.speak_zonos3 = saved_speaker
    harness.check("zonos3 got the numbers, the seed and the spans",
                  len(call_list) == 1 and call_list[0]["controls"] == {"delivery.loud": 4.0} and call_list[0]["seed"] == 52
                  and call_list[0]["control_spans"] == SPAN_LIST, str(call_list))
    harness.check("the playbook's own settings were not touched", config.settings.narration.zonos3.moods["sad"] == {"emotions.sad": 5})
