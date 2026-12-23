"""Kyutai's English Pocket TTS as a narrator voice: the studio's voices `pocket-jean` and `pocket-copy` are asked of the engine
`pocket_en`, a line's numbers are sent as words, a voice can carry its own speed, and a voice the server cannot speak is said in
the server's one plain sentence. The server is a stand-in: no model is loaded."""

from __future__ import annotations

import tempfile
from pathlib import Path

from support import harness
from support import model_server_fakes

import config
from models import speech_engine_names
from services import pocket_english_speech_service
from services import tts_service

LOCKED_MODEL_SENTENCE = "the voice-cloning model is locked on Hugging Face until your token may read gated models"


def test_the_page_voices_are_spoken_by_the_pocket_english_engine_and_the_kokoro_voices_are_not():
    jean = tts_service._build_speech_request(engine="kokoro", voice="pocket-jean", speed=1.0, language="en", mood="calm",
                                             text="Hello.")
    copy = tts_service._build_speech_request(engine="kokoro", voice="pocket-copy", speed=1.0, language="en", mood="calm",
                                             text="Hello.")
    puck = tts_service._build_speech_request(engine="kokoro", voice="am_puck", speed=1.0, language="en", mood="calm",
                                             text="Hello.")
    harness.check("pocket-jean and pocket-copy are asked of pocket_en, am_puck of kokoro",
                  (jean.engine, copy.engine, puck.engine) == ("pocket_en", "pocket_en", "kokoro"),
                  f"{jean.engine}, {copy.engine}, {puck.engine}")
    harness.check("a voice may name the pocket_en engine, and the Turkish pocket engine is still there",
                  {"pocket_en", "pocket"} <= speech_engine_names.ENGINE_NAMES)
    harness.check("the pocket_en request carries no mood: the voice has none", jean.mood == "",
                  repr(jean.mood))


def test_a_pocket_voice_is_given_its_numbers_as_words_defect():
    # Defect: the owner's cloned voice said "202" as "two" and "29.5" as "two nine": Pocket TTS reads digits wrong.
    # Fix: a line for a Pocket English voice has its numbers written as words before it is sent, so it says them right
    request = tts_service._build_speech_request(engine="kokoro", voice="pocket-copy", speed=1.0, language="en",
                                                mood="calm", text="It read 202 tokens a second and wrote 29.5; "
                                                                  "1,280 instead of 12,800, a 1M prompt, 48%.")
    puck = tts_service._build_speech_request(engine="kokoro", voice="am_puck", speed=1.0, language="en", mood="calm",
                                             text="It read 202 tokens.")
    expected_text = ("It read two hundred and two tokens a second and wrote twenty-nine point five; one thousand two "
                     "hundred and eighty instead of twelve thousand eight hundred, a one M prompt, forty-eight percent.")
    harness.check("the Pocket voice is given every number as words", request.text == expected_text, request.text)
    harness.check("a Kokoro voice keeps its digits: it reads them right", puck.text == "It read 202 tokens.", puck.text)
    spelled_list = [pocket_english_speech_service.build_spoken_text(text=number) for number in
                    ("0", "7", "13", "40", "105", "1000", "250,000", "1000000", "3.05")]
    harness.check("whole numbers and decimals are said as words",
                  spelled_list == ["zero", "seven", "thirteen", "forty", "one hundred and five", "one thousand",
                                   "two hundred and fifty thousand", "one million", "three point zero five"],
                  str(spelled_list))
    harness.check("a number inside a name is left alone", pocket_english_speech_service.build_spoken_text(
        text="Q3_K_XL and v2.1") == "Q3_K_XL and v2.1")


def test_a_project_that_chose_jean_narrates_in_it_in_english_only():
    english = tts_service.find_narrator_voice(language="en", face_voice="pocket-jean")
    german = tts_service.find_narrator_voice(language="de", face_voice="pocket-jean")
    harness.check("the English narrator is pocket-jean", english == "pocket-jean", english)
    harness.check("a German video keeps its own German voice", german != "pocket-jean", german)


def test_a_voice_the_server_cannot_speak_is_said_in_the_servers_one_plain_sentence_defect():
    # Defect: a copy of a recording with a cloning model Hugging Face keeps locked answered the program with
    # "<url>/audio/speech answered HTTP 500: NarrationUnavailable: ..." around the sentence that helps.
    # Fix: the sentence alone reaches the caller, which shows it on the page
    refusal = f"{tts_service.SERVER_REFUSAL_PREFIX}{LOCKED_MODEL_SENTENCE}"
    server = model_server_fakes.build_json_server(status=500, answer={"error": {"message": refusal}})
    saved_cache, saved_providers = tts_service.CACHE_DIR, config.settings.providers
    with tempfile.TemporaryDirectory() as folder:
        tts_service.CACHE_DIR = Path(folder) / "cache"
        config.settings.providers = config.Settings(**{"providers": {"speech": {"url": server.build_url()}}}).providers
        try:
            with model_server_fakes.serving(server):
                tts_service.speak_with_engine(engine="kokoro", voice="pocket-copy", text="Hello there.", language="en")
            message = ""
        except tts_service.NarrationUnavailable as unavailable:
            message = str(unavailable)
        finally:
            tts_service.CACHE_DIR, config.settings.providers = saved_cache, saved_providers
    harness.check("the caller gets the sentence, with no URL, status or prefix", message == LOCKED_MODEL_SENTENCE, message)


def test_the_owner_voice_defaults_to_1_25_and_a_voice_can_carry_its_own_speed():
    speed_dict = {voice: pocket_english_speech_service.split_voice_speed(voice)
                  for voice in ("pocket-jean", "pocket-copy", "pocket-copy@1.0", "pocket-jean@1.3")}
    harness.check("Jean speaks at 1.0, the owner's voice at 1.25 by default, and a speed after the @ is taken as it is",
                  speed_dict == {"pocket-jean": ("pocket-jean", 1.0), "pocket-copy": ("pocket-copy", 1.25),
                                 "pocket-copy@1.0": ("pocket-copy", 1.0), "pocket-jean@1.3": ("pocket-jean", 1.3)},
                  str(speed_dict))
    try:
        pocket_english_speech_service.split_voice_speed("pocket-jean@fast")
        message = ""
    except pocket_english_speech_service.PocketEnglishUnavailable as unavailable:
        message = str(unavailable)
    harness.check("a speed that is no number is refused by name", "pocket-jean@1.15" in message, message)
