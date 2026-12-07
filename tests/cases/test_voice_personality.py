"""Voice personalities: a file in `assets/voice-personalities/` says who a speaker is, which mood each kind of line gets, and
how each engine speaks every mood. A project that names a personality has every mood spoken with that personality's
settings instead of the default table; no model is loaded here."""

from __future__ import annotations

import shutil
import tempfile
from pathlib import Path

from support import harness

import cli
import config
from cli import run_command
from models import output_contract
from models.run_input_request import RunInputRequest
from models.speech_request import SpeechRequest
from models.voice_personality import VoicePersonalitySpec
from models.voice_personality_errors import VoicePersonalityUnknown
from services import narration_service
from services import qwen3_speech_service
from services import run_input_service
from services import speech_wire_service
from services import tts_service
from services import voice_personality_service
from services import zonos3_speech_service

PERSONALITY_IDS = ["iri", "sunny", "spark", "anchor", "wren", "blitz"]       # the menu's order
KIND_NAMES = {"greeting", "number", "question", "goodResult", "badResult", "goodbye", "fact"}
DEFAULT_MOODS = set(config.settings.narration.chatterbox_moods)


def test_the_menu_offers_iri_sunny_spark_anchor_wren_and_blitz_in_that_order():
    harness.check("six personalities in the menu's order", voice_personality_service.list_personality_ids() == PERSONALITY_IDS,
                  str(voice_personality_service.list_personality_ids()))


def test_every_personality_names_a_mood_for_each_kind_of_line_and_settings_for_every_mood_of_every_engine():
    for personality_id in PERSONALITY_IDS:
        personality = voice_personality_service.load_personality(name=personality_id)
        by_kind = personality.mood_by_kind.model_dump(by_alias=True)
        harness.check(f"{personality_id}: the file reads as a voice personality named like the file",
                      isinstance(personality, VoicePersonalitySpec) and personality.id == personality_id, personality.id)
        harness.check(f"{personality_id}: a mood for each of the seven kinds of line", set(by_kind) == KIND_NAMES, str(by_kind))
        harness.check(f"{personality_id}: every kind's mood is a mood the voice speaks",
                      set(by_kind.values()) <= DEFAULT_MOODS, str(by_kind))
        harness.check(f"{personality_id}: Chatterbox, Qwen3-TTS and ZONOS3-Mini each set every mood",
                      set(personality.chatterbox) == DEFAULT_MOODS and set(personality.qwen3_tts) == DEFAULT_MOODS | {"neutral"}
                      and set(personality.zonos3) == DEFAULT_MOODS | {"neutral"},
                      f"{sorted(personality.chatterbox)} {sorted(personality.qwen3_tts)} {sorted(personality.zonos3)}")


def test_iris_moods_are_the_ones_her_two_videos_were_spoken_with():
    iri = voice_personality_service.load_personality(name="iri")
    default = config.settings.narration.chatterbox_moods
    harness.check("Iri speaks every mood with the default table's numbers",
                  all(iri.chatterbox[mood].exaggeration == default[mood].exaggeration
                      and iri.chatterbox[mood].cfg_weight == default[mood].cfg_weight for mood in default),
                  str({mood: (iri.chatterbox[mood].exaggeration, iri.chatterbox[mood].cfg_weight) for mood in default}))


def test_no_personality_speaks_with_the_default_table_and_a_personality_with_its_own():
    default_delivery = tts_service._find_chatterbox_delivery(mood="happy")
    spark_delivery = tts_service._find_chatterbox_delivery(mood="happy", personality="spark")
    anchor_delivery = tts_service._find_chatterbox_delivery(mood="happy", personality="anchor")
    harness.check("an empty personality gives the default table's happy (0.9)", default_delivery.exaggeration == 0.9,
                  str(default_delivery))
    harness.check("Spark's happy is livelier than the default and Anchor's calmer",
                  spark_delivery.exaggeration > default_delivery.exaggeration > anchor_delivery.exaggeration,
                  f"{spark_delivery.exaggeration} {default_delivery.exaggeration} {anchor_delivery.exaggeration}")


def test_a_request_to_the_voice_server_carries_the_personality_and_the_server_reads_it_back():
    chatterbox_request = tts_service._build_speech_request(engine="chatterbox", voice="chatterbox-copy", speed=1.0, language="en",
                                                           mood="happy", text="Hello.", personality="spark")
    qwen_request = tts_service._build_speech_request(engine="qwen3-tts", voice="Ryan", speed=1.0, language="en", mood="happy",
                                                     text="Hello.", personality="anchor")
    harness.check("a Chatterbox request carries Spark's numbers for happy",
                  chatterbox_request.exaggeration == voice_personality_service.load_personality(
                      name="spark").chatterbox["happy"].exaggeration, str(chatterbox_request))
    body = speech_wire_service.build_speech_request_body(request=qwen_request, model="qwen3-tts")
    harness.check("the request body names the personality", body.get("personality") == "anchor", str(body))
    harness.check("the server reads the personality back",
                  speech_wire_service.read_speech_request_body(body=body).personality == "anchor")
    plain_body = speech_wire_service.build_speech_request_body(
        request=SpeechRequest(engine="qwen3-tts", voice="Ryan", text="Hi.", speed=1.0, language="en", mood="calm"),
        model="qwen3-tts")
    harness.check("a request with no personality carries none", "personality" not in plain_body, str(plain_body))


def test_qwen3_and_zonos3_are_told_the_personalitys_mood_not_the_default_one():
    anchor = voice_personality_service.load_personality(name="anchor")
    harness.check("Qwen3-TTS is told Anchor's sentence for happy",
                  qwen3_speech_service.find_instruct(mood="happy", personality="anchor") == anchor.qwen3_tts["happy"])
    harness.check("Qwen3-TTS with no personality is told the default sentence",
                  qwen3_speech_service.find_instruct(mood="happy") == config.settings.narration.qwen3_tts.moods["happy"])
    harness.check("ZONOS3-Mini is given Anchor's numbers for happy",
                  zonos3_speech_service.find_controls(mood="happy", personality="anchor") == anchor.zonos3["happy"])
    harness.check("ZONOS3-Mini with no personality is given the default numbers",
                  zonos3_speech_service.find_controls(mood="happy") == config.settings.narration.zonos3.moods["happy"])


def test_the_server_speaks_a_qwen3_request_with_the_personality_it_names():
    told: list[tuple[str, str]] = []
    original = tts_service.ENGINES["qwen3-tts"]

    def fake_speak(text, voice, speed, language, mood, personality=""):
        told.append((mood, personality))
        return tts_service.np.zeros(2400, dtype=tts_service.np.float32), 24000

    tts_service.ENGINES["qwen3-tts"] = fake_speak
    try:
        tts_service.synthesize_speech(SpeechRequest(engine="qwen3-tts", voice="Ryan", text="Hi.", speed=1.0, language="en",
                                                    mood="happy", personality="sunny"))
    finally:
        tts_service.ENGINES["qwen3-tts"] = original
    harness.check("the engine is asked in the mood and the personality of the request", told == [("happy", "sunny")], str(told))


def test_a_personalitys_speed_times_the_languages_pace():
    asked: list[float] = []
    original = tts_service._speak_through_speech_server

    def fake_server(engine, voice, speed, language, mood, text, personality="", seed=None):
        asked.append(round(speed, 3))
        return Path("ignored.wav")

    tts_service._speak_through_speech_server = fake_server
    try:
        tts_service.speak_animation(text="Hello there.", language="en", mood="calm", voice="chatterbox-copy")
        tts_service.speak_animation(text="Hello there.", language="en", mood="calm", voice="chatterbox-copy",
                                    personality="spark")
        tts_service.speak_animation(text="Hello there.", language="en", mood="calm", voice="chatterbox-copy",
                                    personality="anchor")
    finally:
        tts_service._speak_through_speech_server = original
    spark_speed = voice_personality_service.load_personality(name="spark").speed
    anchor_speed = voice_personality_service.load_personality(name="anchor").speed
    harness.check("Spark is quicker than no personality, Anchor slower",
                  asked[1] == round(asked[0] * spark_speed, 3) and asked[2] == round(asked[0] * anchor_speed, 3)
                  and spark_speed > 1.0 > anchor_speed, str(asked))


def test_a_personality_that_is_not_in_the_folder_is_refused_by_name():
    try:
        voice_personality_service.load_personality(name="grumpy")
    except VoicePersonalityUnknown as unknown:
        harness.check("the refusal names the personality and the ones there are", "grumpy" in str(unknown)
                      and "iri" in str(unknown), str(unknown))
        return
    harness.check("an unknown personality is refused", False, "no error")


def test_the_narration_hands_the_personality_to_every_animation_it_speaks():
    asked: list[str] = []
    original = narration_service.tts_service.speak_animation
    folder = Path(tempfile.mkdtemp())

    def fake_speak(text, language, mood="calm", voice=None, speed_factor=1.0, personality="", seed=None):
        asked.append(personality)
        target = folder / f"said-{len(asked)}.wav"
        tts_service.soundfile.write(target, tts_service.np.zeros(2400, dtype=tts_service.np.float32), 24000)
        return target

    narration_service.tts_service.speak_animation = fake_speak
    try:
        narration_service._write_animation_audio(animation={"text": "Hello there.", "mood": "happy"}, language="en", voice=None,
                                                 animation_path=folder / "out.wav", personality="wren")
    finally:
        narration_service.tts_service.speak_animation = original
        shutil.rmtree(folder, ignore_errors=True)
    harness.check("the animation is spoken in the personality the run names", asked == ["wren"], str(asked))


def test_a_studio_build_keeps_the_projects_personality_in_the_run_input():
    folder = Path(tempfile.mkdtemp())
    try:
        (folder / output_contract.INPUT_FILE).write_text('{"language": "en"}', encoding="utf-8")
        run_input_service.write_studio_build(folder, {}, "harness", "chatterbox-copy", False, "spark")
        kept = run_input_service.read_run_input(folder).get("personality")
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    harness.check("the run input names the personality", kept == "spark", str(kept))


def test_a_run_takes_the_personality_the_command_line_names_or_the_followed_project_chose():
    arguments = cli.build_parser().parse_args(["run", "--topic", "x", "--output", "x.mp4", "--personality", "wren"])
    harness.check("--personality wren is read", run_command._choose_personality(args=arguments, studio_project=None) == "wren")
    plain = cli.build_parser().parse_args(["run", "--topic", "x", "--output", "x.mp4"])
    harness.check("no flag and no project: none", run_command._choose_personality(args=plain, studio_project=None) == "")
    harness.check("a followed project's personality is taken",
                  run_command._choose_personality(args=plain, studio_project={"personality": "anchor"}) == "anchor")
    harness.check("the flag wins over the project's",
                  run_command._choose_personality(args=arguments, studio_project={"personality": "anchor"}) == "wren")
    harness.check("custom is no personality and is let through",
                  run_command._choose_personality(args=plain, studio_project={"personality": "custom"}) == "custom")
    unknown = cli.build_parser().parse_args(["run", "--topic", "x", "--output", "x.mp4", "--personality", "grumpy"])
    try:
        run_command._choose_personality(args=unknown, studio_project=None)
    except VoicePersonalityUnknown as refused:
        harness.check("an unknown personality is refused by name before the run starts", "grumpy" in str(refused), str(refused))
        return
    harness.check("an unknown personality is refused", False, "no error")


def test_a_new_run_writes_its_personality_and_an_old_run_folder_reads_none():
    folder = Path(tempfile.mkdtemp())
    try:
        request = RunInputRequest(topic="Games", document=None, duration_s=60.0, language="en", output_file=folder / "x.mp4",
                                  personality="wren")
        written = run_input_service.write_run_input(folder, request)
        (folder / output_contract.INPUT_FILE).write_text('{"language": "en", "outputFile": "x.mp4"}', encoding="utf-8")
        old = run_input_service.read_run_input(folder)
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    harness.check("the new run's input names the personality", written["personality"] == "wren", str(written))
    harness.check("a folder started before personalities has none", old["personality"] == "", str(old))
