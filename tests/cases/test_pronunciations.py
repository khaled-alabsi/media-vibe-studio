"""The pronunciation list: a voice is given the respelling of a word it misreads ("eigenvector" said "eye-jen-vector"),
while the animation's text, which the subtitles and the picture text are made from, keeps the word as written."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

import numpy as np
from kokoro_onnx.tokenizer import Tokenizer

from support import harness
from support import model_server_fakes

import config
from models.pronunciation_errors import PronunciationListError
from services import narration_service
from services import pronunciation_service
from services import tts_service
from utils import pronunciation_utils

EIGEN_DICT = {"eigen": "eyegun", "eigenvector": "eyegunvector", "eigenvalue": "eyegunvalue",
              "eigendecomposition": "eyegun-decomposition"}


class _FakeVoice:
    """An English voice that writes down the text it was handed and answers a second of a tone."""

    def __init__(self):
        self.text_list: list[str] = []

    def __call__(self,
                 text: str,
                 voice: str,
                 speed: float,
                 language: str,
                 mood: str) -> tuple[np.ndarray, int]:
        self.text_list.append(text)
        rate = 24000

        return (0.3 * np.sin(2 * np.pi * 220 * np.arange(rate) / rate)).astype(np.float32), rate


def test_a_listed_word_is_respelled_with_its_capital_plural_and_possessive():
    case_list = [("The eigenvector of A.", "The eyegunvector of A."),
                 ("Eigenvectors point the same way.", "Eyegunvectors point the same way."),
                 ("Each eigenvalue's size is a stretch.", "Each eyegunvalue's size is a stretch."),
                 ("An eigenvalue, then an EIGENVECTOR.", "An eyegunvalue, then an Eyegunvector."),
                 ("eigen-decomposition and eigendecomposition", "eyegun-decomposition and eyegun-decomposition"),
                 ("Nothing to change here.", "Nothing to change here.")]
    for text, expected in case_list:
        spoken = pronunciation_utils.build_respelled_text(text=text, respelling_dict=EIGEN_DICT)
        harness.check(f"{text!r} is said as {expected!r}", spoken == expected, spoken)


def test_a_listed_word_inside_a_longer_word_is_left_alone():
    # "eigen" is listed alone: it must not reach into a word that only starts or ends with it
    for text in ("The eigenfoo and the geigen.", "Heigen", "eigenx"):
        spoken = pronunciation_utils.build_respelled_text(text=text, respelling_dict={"eigen": "eyegun"})
        harness.check(f"{text!r} stays as written", spoken == text, spoken)


def test_a_word_with_an_accent_matches_in_any_capitals():
    spoken = pronunciation_utils.build_respelled_text(text="Schrödinger and SCHRÖDINGER",
                                                      respelling_dict={"schrödinger": "Schrodinger"})
    harness.check("the accented name is matched whatever its capitals", spoken == "Schrodinger and Schrodinger", spoken)


def test_the_list_file_refuses_a_word_in_capitals_and_a_missing_respelling():
    old_dir = pronunciation_service.PRONUNCIATION_DIR
    pronunciation_service.PRONUNCIATION_DIR = Path(tempfile.mkdtemp())
    try:
        for name, words in (("capital", {"Euler": "Oiler"}), ("empty", {"euler": " "}), ("number", {"euler": 3})):
            (pronunciation_service.PRONUNCIATION_DIR / "xx.json").write_text(json.dumps({"words": words}),
                                                                             encoding="utf-8")
            try:
                pronunciation_service.find_respellings("xx")
                harness.check(f"a list with a {name} entry is refused", False, "it was read")
            except PronunciationListError as refused:
                harness.check(f"a list with a {name} entry is refused by file and word",
                              "xx.json" in str(refused) and "euler" in str(refused).lower(), str(refused))
        harness.check("a language with no list file is said as written",
                      pronunciation_service.build_voice_text(text="eigenvector", language="zz") == "eigenvector")
    finally:
        pronunciation_service.PRONUNCIATION_DIR = old_dir


def test_the_voice_is_given_the_respelling_and_the_animation_keeps_its_word_defect():
    # Defect: the owner asked for a video on eigenvectors and eigenvalues; Kokoro's text-to-sounds step said "eigen" with
    # a j ("eye-jen"), and the program had no way to give a voice another spelling of a word. Fix: `speak_animation` hands the
    # voice the language's respelling of each listed word; the animation's own text, which the subtitles are made from, is
    # untouched.
    fake_voice = _FakeVoice()
    old_engine, old_cache_dir = model_server_fakes.SPEAKER_DICT["chatterbox"], tts_service.CACHE_DIR
    model_server_fakes.SPEAKER_DICT["chatterbox"] = fake_voice
    tts_service.CACHE_DIR = Path(tempfile.mkdtemp())
    speech_server = model_server_fakes.serving_speech_engines()
    speech_server.__enter__()                                 # the voice is a model server's; it speaks the stand-in
    try:
        harness.check("English is spoken by the engine the test replaced", tts_service.find_voice("en")[0] == "chatterbox",
                      str(tts_service.find_voice("en")))
        animation = {"text": "An eigenvector keeps its direction, and its eigenvalue says how much it stretches.",
                "mood": "calm"}
        animation_path = Path(tempfile.mkdtemp()) / "animation.wav"
        narration_service._write_animation_audio(animation=animation, language="en", voice=None, animation_path=animation_path)
        harness.check("the voice was given the respelled words",
                      fake_voice.text_list == ["An eyegunvector keeps its direction, and its eyegunvalue says how much it "
                                               "stretches."], str(fake_voice.text_list))
        harness.check("the animation's text, for the subtitles, still says eigenvector and eigenvalue",
                      "eigenvector" in animation["text"] and "eigenvalue" in animation["text"] and "eyegun" not in animation["text"],
                      animation["text"])

        fake_voice.text_list.clear()
        term_animation = {"text": "Today we meet the eigenvector, which keeps its direction.", "term": "eigenvector",
                     "mood": "calm"}
        narration_service._write_animation_audio(animation=term_animation, language="en", voice=None, animation_path=animation_path)
        harness.check("a new term the animation marks is spoken respelled, with the words around it",
                      fake_voice.text_list[:1] == ["eyegunvector,"] and "Today we meet the" in fake_voice.text_list
                      and "which keeps its direction." in fake_voice.text_list, str(fake_voice.text_list))
        harness.check("the animation's term and text still say eigenvector",
                      term_animation["term"] == "eigenvector" and "eigenvector" in term_animation["text"], str(term_animation))
    finally:
        speech_server.__exit__(None, None, None)
        model_server_fakes.SPEAKER_DICT["chatterbox"], tts_service.CACHE_DIR = old_engine, old_cache_dir


def test_the_studios_voice_is_given_the_respelling_too_defect():
    # Defect: the owner heard the studio's draft say "RTX 5060 Ti" as "five thousand sixty tie": the studio speaks through
    # `speak_with_engine`, which handed the voice the words as written and skipped the pronunciation list the video's
    # narration uses. Fix: it respells them too, and the list says "Ti", "5060" and "3070" the way a card's name is said.
    fake_voice = _FakeVoice()
    old_engine, old_cache_dir = model_server_fakes.SPEAKER_DICT["kokoro"], tts_service.CACHE_DIR
    model_server_fakes.SPEAKER_DICT["kokoro"] = fake_voice
    tts_service.CACHE_DIR = Path(tempfile.mkdtemp())
    speech_server = model_server_fakes.serving_speech_engines()
    speech_server.__enter__()
    try:
        tts_service.speak_with_engine(engine="kokoro", voice="am_puck", text="An RTX 5060 Ti beside an RTX 3070 Ti.", language="en")
        harness.check("the studio's voice got the card names respelled",
                      fake_voice.text_list == ["An RTX fifty sixty Tee eye beside an RTX thirty seventy Tee eye."], str(fake_voice.text_list))
    finally:
        speech_server.__exit__(None, None, None)
        model_server_fakes.SPEAKER_DICT["kokoro"], tts_service.CACHE_DIR = old_engine, old_cache_dir


def test_a_model_name_with_a_version_is_said_as_its_name_defect():
    # Defect: a draft's voice read "Qwen3.8-Flash-Next" as "one point three A flash next". Fix: the list says "qwen3.8"
    # as "Kwen three point eight", and the hyphen after it still ends the word.
    spoken = pronunciation_service.build_voice_text(text="I ran Qwen3.8-Flash-Next on my PC.", language="en")
    harness.check("the model's name is respelled", spoken == "I ran Kwen three point eight-Flash-Next on my PC.", spoken)


def test_a_line_with_no_listed_word_reaches_the_voice_unchanged():
    fake_voice = _FakeVoice()
    old_engine, old_cache_dir = model_server_fakes.SPEAKER_DICT["chatterbox"], tts_service.CACHE_DIR
    model_server_fakes.SPEAKER_DICT["chatterbox"] = fake_voice
    tts_service.CACHE_DIR = Path(tempfile.mkdtemp())
    speech_server = model_server_fakes.serving_speech_engines()
    speech_server.__enter__()
    try:
        tts_service.speak_animation(text="A small doodle waves hello.", language="en")
        harness.check("the voice got the line as written", fake_voice.text_list == ["A small doodle waves hello."],
                      str(fake_voice.text_list))
    finally:
        speech_server.__exit__(None, None, None)
        model_server_fakes.SPEAKER_DICT["chatterbox"], tts_service.CACHE_DIR = old_engine, old_cache_dir


def test_kokoro_says_the_eigen_words_with_a_hard_g_after_the_respelling():
    # The sounds Kokoro's text-to-sounds step gives (no model is loaded): "eigen" starts "aɪdʒ" (eye-j), the respelling
    # "aɪɡ" (eye-g), which is how the word is said in English.
    tokenizer = Tokenizer()
    respelling_dict = pronunciation_service.find_respellings("en")
    for word in ("eigenvector", "eigenvalue", "eigenspace", "eigendecomposition", "eigen"):
        before = tokenizer.phonemize(word)
        after = tokenizer.phonemize(respelling_dict[word])
        harness.check(f"{word} was said with a j and is now said with a g",
                      "aɪdʒ" in before and "aɪɡ" in after and "dʒ" not in after, f"{before} -> {after}")


def test_every_listed_respelling_sounds_different_from_its_word():
    tokenizer = Tokenizer()
    for word, respelling in pronunciation_service.find_respellings("en").items():
        harness.check(f"{word} is said differently as {respelling}",
                      tokenizer.phonemize(word) != tokenizer.phonemize(respelling),
                      f"{tokenizer.phonemize(word)} == {tokenizer.phonemize(respelling)}")
    harness.check("the shipped English list names the project's own folder",
                  pronunciation_service.PRONUNCIATION_DIR == config.PLAYBOOK_ROOT / "assets" / "pronunciations")
