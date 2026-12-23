"""The Arabic Higgs voice as a voice of the studio: a project's voice `higgs:arabic-thaddeus` is asked of the Higgs engine, and
Arabic is a language a run accepts, narrated by it."""

from __future__ import annotations

from support import harness

from models import speech_engine_names
from services import run_input_service
from services import tts_service
from utils import spoken_word_match_utils


def test_a_voice_that_names_the_higgs_engine_is_asked_of_it_without_the_name():
    request = tts_service._build_speech_request(engine="kokoro", voice="higgs:arabic-thaddeus", speed=1.0, language="ar",
                                                mood="calm", text="مرحبا.")
    harness.check("the voice is asked of the higgs engine as arabic-thaddeus",
                  (request.engine, request.voice) == ("higgs", "arabic-thaddeus"), f"{request.engine}, {request.voice}")
    harness.check("a voice may name the higgs engine", "higgs" in speech_engine_names.ENGINE_NAMES)


def test_arabic_is_a_language_of_the_program_spoken_by_higgs_and_read_back_with_or_without_vowel_marks():
    engine, voice = tts_service.find_voice("ar")
    harness.check("an Arabic video is narrated by higgs in the Arabic voice", (engine, voice) == ("higgs", "arabic-thaddeus"),
                  f"{engine}, {voice}")
    harness.check("a run accepts the language ar", "ar" in run_input_service.SUPPORTED_LANGUAGES)
    marked = spoken_word_match_utils.build_word_list(text="فِي لَيْلَةٍ وَاحِدَةٍ، قَتَلَ غَازُ بُحَيْرَةِ", language="ar")
    plain = spoken_word_match_utils.build_word_list(text="في ليله واحده قتل غاز بحيره", language="ar")
    harness.check("the words of a line are the same with its vowel marks and with the letters a speech reader writes",
                  marked == plain and len(plain) == 6, f"{marked} against {plain}")
