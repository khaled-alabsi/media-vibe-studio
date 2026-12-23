"""A one-word line in a voice with a word speaker is played from that native speaker's real recording (Lingua Libre on
Wikimedia Commons), fetched once and kept with its credit; anything else is spoken by the voice as before."""

from __future__ import annotations

import json
import subprocess
import tempfile
import urllib.error
from pathlib import Path

import numpy as np
import soundfile

from support import harness
from support import model_server_fakes

import config
from services import tts_service
from services import word_recording_service

FILE_URL = "https://upload.wikimedia.org/wikipedia/commons/d/db/LL-Q188_%28deu%29-Natschoba-wir.wav?utm_source=x"
MP3_URL = ("https://upload.wikimedia.org/wikipedia/commons/transcoded/d/db/LL-Q188_%28deu%29-Natschoba-wir.wav/"
           "LL-Q188_%28deu%29-Natschoba-wir.wav.mp3")


def _make_word_mp3() -> bytes:
    """Give me an MP3 of a 0.4 s tone between 0.3 s of silence on each side, the shape of a recorded word."""

    rate = 44100
    tone = 0.5 * np.sin(2 * np.pi * 220 * np.arange(int(0.4 * rate)) / rate)
    silence = np.zeros(int(0.3 * rate))
    wav_path = Path(tempfile.mkdtemp()) / "word.wav"
    soundfile.write(wav_path, np.concatenate([silence, tone, silence]).astype(np.float32), rate)
    finished = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(wav_path), "-f", "mp3", "pipe:1"],
                              check=True, capture_output=True)

    return finished.stdout


class _FakeCommons:
    """Commons as the tests need it: one recording of Natschoba saying "wir", nothing else."""

    def __init__(self):
        self.url_list: list[str] = []
        self.mp3_bytes = _make_word_mp3()

    def __call__(self, url: str) -> bytes:
        self.url_list.append(url)
        if url == MP3_URL:
            return self.mp3_bytes
        if "titles=" in url and "Natschoba-wir.wav" in url:
            page = {"title": "File:LL-Q188 (deu)-Natschoba-wir.wav",
                    "imageinfo": [{"url": FILE_URL, "descriptionurl": "https://commons.wikimedia.org/wiki/File:x",
                                   "extmetadata": {"LicenseShortName": {"value": "CC BY-SA 4.0"}}}]}
            return json.dumps({"query": {"pages": {"1": page}}}).encode("utf-8")

        return json.dumps({"query": {"pages": {"-1": {"title": "missing", "missing": ""}}}}).encode("utf-8")


class _FakePiper:
    def __init__(self):
        self.text_list: list[str] = []

    def __call__(self, text, voice, speed, language, mood):
        self.text_list.append(text)
        return np.full(16000, 0.1, dtype=np.float32), 16000


def test_a_word_said_alone_comes_from_the_native_speakers_recording_defect():
    # Defect: Zoe said single German words ("wir", "ihr") in Piper's Kerstin, which the owner heard as broken; every
    # other synthetic voice tried sounded broken or English. Fix: a one-word line in a voice with a word speaker is
    # played from that speaker's real Lingua Libre recording, and a longer line is still spoken by the voice.
    fake_commons, fake_piper = _FakeCommons(), _FakePiper()
    old_reader = word_recording_service.set_url_reader(fake_commons)
    old_words_dir, old_cache_dir = word_recording_service.WORDS_DIR, tts_service.CACHE_DIR
    old_piper = model_server_fakes.SPEAKER_DICT["piper"]
    word_recording_service.WORDS_DIR = Path(tempfile.mkdtemp())
    tts_service.CACHE_DIR = Path(tempfile.mkdtemp())
    model_server_fakes.SPEAKER_DICT["piper"] = fake_piper
    speech_server = model_server_fakes.serving_speech_engines()
    speech_server.__enter__()                                 # the voice is a model server's; it speaks the stand-in
    try:
        harness.check("Kerstin's single words have a speaker by default",
                      config.settings.narration.word_speakers.get("de_DE-kerstin-low") == "Natschoba",
                      str(config.settings.narration.word_speakers))
        spoken = tts_service.speak_animation(text="„Wir!“", language="de", voice="de_DE-kerstin-low")
        samples, rate = soundfile.read(spoken)
        harness.check("the word is the recording, its silence trimmed, at its peak",
                      rate == 44100 and 0.3 < len(samples) / rate < 0.55
                      and abs(float(np.max(np.abs(samples))) - tts_service.WORD_RECORDING_PEAK) < 0.02,
                      f"{len(samples) / rate:.2f} s at {rate}, peak {float(np.max(np.abs(samples))):.2f}")
        harness.check("the voice said nothing for it", fake_piper.text_list == [], str(fake_piper.text_list))
        credit_dict = json.loads((word_recording_service.WORDS_DIR / "de" / "Natschoba" / "credits.json").read_text())
        harness.check("its credit is kept beside it for the video's description",
                      credit_dict["wir.wav"]["licence"] == "CC BY-SA 4.0" and "Natschoba" in credit_dict["wir.wav"]["credit"],
                      str(credit_dict))

        asked_count = len(fake_commons.url_list)
        tts_service.speak_animation(text="wir", language="de", voice="de_DE-kerstin-low")
        harness.check("a word fetched once is never fetched again", len(fake_commons.url_list) == asked_count,
                      str(fake_commons.url_list))

        tts_service.speak_animation(text="Wir sind hier.", language="de", voice="de_DE-kerstin-low")
        tts_service.speak_animation(text="Ihr!", language="de", voice="de_DE-kerstin-low")
        tts_service.speak_animation(text="Wir!", language="de", voice="de_DE-thorsten-medium")
        harness.check("a sentence, a word she never recorded and a voice with no speaker are spoken by the voice",
                      fake_piper.text_list == ["Wir sind hier.", "Ihr!", "Wir!"], str(fake_piper.text_list))
        asked_count = len(fake_commons.url_list)
        tts_service.speak_animation(text="Ihr?", language="de", voice="de_DE-kerstin-low")
        harness.check("a word she never recorded is not asked for again", len(fake_commons.url_list) == asked_count,
                      str(fake_commons.url_list))
    finally:
        speech_server.__exit__(None, None, None)
        word_recording_service.set_url_reader(old_reader)
        word_recording_service.WORDS_DIR, tts_service.CACHE_DIR = old_words_dir, old_cache_dir
        model_server_fakes.SPEAKER_DICT["piper"] = old_piper


def test_a_word_is_spoken_by_the_voice_when_commons_cannot_be_reached():
    def refuse(url: str) -> bytes:
        raise urllib.error.HTTPError(url, 429, "Too many requests", hdrs=None, fp=None)

    old_reader = word_recording_service.set_url_reader(refuse)
    old_words_dir = word_recording_service.WORDS_DIR
    word_recording_service.WORDS_DIR = Path(tempfile.mkdtemp())
    try:
        found = word_recording_service.find_word_recording(language="de", speaker="Natschoba", word="wir")
        harness.check("no recording now, and no mark that she never recorded it, so the next video asks again",
                      found is None and not list(word_recording_service.WORDS_DIR.rglob("*.missing")), str(found))
    finally:
        word_recording_service.set_url_reader(old_reader)
        word_recording_service.WORDS_DIR = old_words_dir


def test_only_a_line_of_one_word_counts_as_a_single_word():
    case_list = [("Wir!", "Wir"), ("„ihr“", "ihr"), ("  Sie. ", "Sie"), ("Haustür", "Haustür"),
                 ("Wir sind", None), ("du-du", None), ("3", None), ("", None)]
    for text, expected in case_list:
        found = word_recording_service.find_single_word(text)
        harness.check(f"{text!r} gives {expected!r}", found == expected, str(found))
