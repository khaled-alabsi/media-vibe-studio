"""ZONOS3-Mini's emotion numbers can be released over a line ("steer then hold"): full strength at the start, then a ramp down
to a share of it, so a strong mood stops climbing in pitch and loudness towards shouting. A personality, the program's
default and one controlled line may each set it; with none set, the request is the one it always was. The Mac's request
carries it to the voice server. No model is loaded here."""

from __future__ import annotations

import contextlib
import json
import shutil
import tempfile
from pathlib import Path

from support import harness

import config
from config import Zonos3SteerSettings
from models.controlled_line_spec import ControlledLineSpec
from models.speech_request import SpeechRequest
from models.speech_request_errors import SpeechRequestRefusedError
from services import model_endpoint_client
from services import speech_wire_service
from services import tts_service
from services import voice_personality_service

CALM_STEER = Zonos3SteerSettings(hold=0.35, onset_seconds=0.5, ramp_seconds=0.7)
PERSONALITY_STEER = Zonos3SteerSettings(hold=0.5, onset_seconds=1.0, ramp_seconds=2.0)
LINE_STEER = Zonos3SteerSettings(hold=0.2, onset_seconds=0.25, ramp_seconds=0.5)


@contextlib.contextmanager
def _zonos3_settings_with(**update):
    """The ZONOS3-Mini settings with `update` set (snake_case field names) for the length of the block."""

    saved = config.settings.narration
    config.settings.narration = saved.model_copy(update={"zonos3": saved.zonos3.model_copy(update=update)})
    try:
        yield
    finally:
        config.settings.narration = saved


@contextlib.contextmanager
def _personality_folder_with_steer(steer_dict: dict):
    """A personality `stepper` (a copy of Wren with `zonos3Steer` set to `steer_dict`) and the personality `plain` (Wren as it is)
    in a folder of their own, which is the personalities' folder for the length of the block."""

    folder = Path(tempfile.mkdtemp(prefix="steer-personalities-"))
    wren_text = (voice_personality_service.PERSONALITY_DIR / "wren.json").read_text(encoding="utf-8")
    (folder / "plain.json").write_text(wren_text.replace('"id": "wren"', '"id": "plain"'), encoding="utf-8")
    stepper = json.loads(wren_text)
    stepper["id"] = "stepper"
    stepper["zonos3Steer"] = steer_dict
    (folder / "stepper.json").write_text(json.dumps(stepper), encoding="utf-8")
    saved_folder = voice_personality_service.PERSONALITY_DIR
    voice_personality_service.PERSONALITY_DIR = folder
    voice_personality_service._read_personality_file.cache_clear()
    try:
        yield
    finally:
        voice_personality_service.PERSONALITY_DIR = saved_folder
        voice_personality_service._read_personality_file.cache_clear()
        shutil.rmtree(folder, ignore_errors=True)


def _build_request(**fields) -> SpeechRequest:
    return SpeechRequest(engine="zonos3", voice="Thaddeus", text="Qwhen... three point six!", speed=1.0, language="en",
                         **{"mood": "happy", **fields})


def _find_steer(personality: str) -> Zonos3SteerSettings | None:
    return voice_personality_service.find_zonos3_steer(personality=personality)


def test_a_personalitys_steer_wins_over_the_programs_default_and_a_personality_without_one_uses_the_default():
    harness.check("the program's default table has no steer", config.settings.narration.zonos3.steer is None,
                  str(config.settings.narration.zonos3.steer))
    with _personality_folder_with_steer(steer_dict={"hold": 0.5, "onsetSeconds": 1.0, "rampSeconds": 2.0}):
        with _zonos3_settings_with(steer=CALM_STEER):
            own, plain, custom = _find_steer("stepper"), _find_steer("plain"), _find_steer("custom")
        none_set = _find_steer("plain")
    harness.check("the personality's own three numbers win", own == PERSONALITY_STEER, str(own))
    harness.check("a personality with none set gets the program's default", plain == CALM_STEER, str(plain))
    harness.check("`custom` is no personality, so it gets the program's default", custom == CALM_STEER, str(custom))
    harness.check("with neither set there is no steer", none_set is None, str(none_set))


def test_a_personality_file_with_a_steer_number_out_of_range_is_refused():
    for steer_dict in ({"hold": 1.5}, {"onsetSeconds": -1}, {"rampSeconds": 700}, {"holds": 0.3}):
        with _personality_folder_with_steer(steer_dict=steer_dict):
            try:
                voice_personality_service.load_personality(name="stepper")
                harness.check(f"{steer_dict} is refused", False, "it was read")
            except ValueError as refused:
                harness.check(f"{steer_dict} is refused", True, str(refused)[:120])


def test_the_steer_travels_through_the_wire_and_back_and_a_request_without_one_carries_none():
    request = _build_request(steer=PERSONALITY_STEER)
    body = speech_wire_service.build_speech_request_body(request=request, model="zonos3")
    harness.check("the body carries the steer in camelCase", body.get("steer") == {"hold": 0.5, "onsetSeconds": 1.0,
                                                                                    "rampSeconds": 2.0}, str(body))
    read = speech_wire_service.read_speech_request_body(body=json.loads(json.dumps(body)))
    harness.check("the server reads the same request back", read == request, str(read))
    plain_body = speech_wire_service.build_speech_request_body(request=_build_request(), model="zonos3")
    harness.check("a request with no steer has no steer field", "steer" not in plain_body, str(plain_body))
    harness.check("and reads back with none", speech_wire_service.read_speech_request_body(body=plain_body).steer is None,
                  str(plain_body))
    harness.check("a steer with only some numbers keeps only those",
                  speech_wire_service.build_speech_request_body(request=_build_request(steer=Zonos3SteerSettings(hold=0.3)),
                                                                model="zonos3")["steer"] == {"hold": 0.3}, "")


def test_a_wire_steer_that_is_not_a_steer_is_refused_naming_the_field():
    for value in ("hold", {"hold": "high"}, {"hold": 2}, {"onsetSeconds": -3}, {"volume": 1}, [0.3]):
        body = {"model": "zonos3", "voice": "Wyatt", "input": "Hi.", "language": "en", "steer": value}
        try:
            speech_wire_service.read_speech_request_body(body=body)
            harness.check(f"steer={value!r} is refused", False, "it was read")
        except SpeechRequestRefusedError as refused:
            harness.check(f"steer={value!r} is refused and the field is named", "steer" in str(refused), str(refused))


def test_the_mac_asks_the_voice_server_with_the_steer_it_will_speak_so_a_changed_steer_is_a_new_sound():
    with _personality_folder_with_steer(steer_dict={"hold": 0.5, "onsetSeconds": 1.0, "rampSeconds": 2.0}):
        stepper = tts_service._build_speech_request(engine="zonos3", voice="Thaddeus", speed=1.0, language="en", mood="happy",
                                                    text="Hello.", personality="stepper")
        other_engine = tts_service._build_speech_request(engine="kokoro", voice="af_heart", speed=1.0, language="en", mood="happy",
                                                         text="Hello.", personality="stepper")
        plain = tts_service._build_speech_request(engine="zonos3", voice="Thaddeus", speed=1.0, language="en", mood="happy",
                                                  text="Hello.", personality="plain")
    harness.check("a ZONOS3-Mini request carries the personality's steer", stepper.steer == PERSONALITY_STEER, str(stepper.steer))
    harness.check("another engine's request carries none", other_engine.steer is None, str(other_engine.steer))
    harness.check("a personality with none set carries none", plain.steer is None, str(plain.steer))
    with _zonos3_settings_with(steer=CALM_STEER):
        defaulted = tts_service._build_speech_request(engine="zonos3", voice="Thaddeus", speed=1.0, language="en", mood="happy",
                                                      text="Hello.")
    harness.check("with no personality it carries the program's default", defaulted.steer == CALM_STEER, str(defaulted.steer))


def test_a_controlled_line_is_sent_with_its_own_steer_or_the_programs_default():
    sent_list: list[SpeechRequest] = []
    saved_finder, saved_sender = model_endpoint_client.find_endpoints, tts_service._speak_animation_through_server
    model_endpoint_client.find_endpoints = lambda kind: ["the speech server"]
    tts_service._speak_animation_through_server = lambda endpoint, request: sent_list.append(request) or Path("line.wav")
    try:
        numbers = ControlledLineSpec(controls={"delivery.loud": 4.0}, seed=52, steer=LINE_STEER)
        tts_service.speak_controlled_line(text="Hi.", voice="zonos3:Thaddeus", language="en", numbers=numbers)
        with _zonos3_settings_with(steer=CALM_STEER):
            bare = ControlledLineSpec(controls={"delivery.loud": 4.0}, seed=52)
            tts_service.speak_controlled_line(text="Hi.", voice="zonos3:Thaddeus", language="en", numbers=bare)
        tts_service.speak_controlled_line(text="Hi.", voice="zonos3:Thaddeus", language="en", numbers=bare)
    finally:
        model_endpoint_client.find_endpoints, tts_service._speak_animation_through_server = saved_finder, saved_sender
    harness.check("the line's own steer is sent, else the program's default, else none",
                  [request.steer for request in sent_list] == [LINE_STEER, CALM_STEER, None], str([r.steer for r in sent_list]))
