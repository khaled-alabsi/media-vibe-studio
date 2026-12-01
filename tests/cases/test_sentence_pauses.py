"""The pause between two sentences of one animation: each sentence is spoken alone and the sentences are joined with
`narration.sentence_gap_s` of silence, so a listener hears where one ends."""

from __future__ import annotations

import tempfile
from pathlib import Path

import numpy as np
import soundfile

from support import harness
from support import model_server_fakes

import config
from services import tts_service

RATE = 24000


class _ToneVoice:
    """An English voice that writes down each text it was handed and answers a second of a tone."""

    def __init__(self):
        self.text_list: list[str] = []

    def __call__(self,
                 text: str,
                 voice: str,
                 speed: float,
                 language: str,
                 mood: str) -> tuple[np.ndarray, int]:
        self.text_list.append(text)

        return (0.3 * np.sin(2 * np.pi * 220 * np.arange(RATE) / RATE)).astype(np.float32), RATE


def test_sentences_are_cut_at_a_stop_before_a_capital_or_a_number_and_nowhere_else():
    harness.check("three sentences come apart",
                  tts_service.split_sentences("I sign in as Eva. The page turns white! Why? 14 branches work.")
                  == ["I sign in as Eva.", "The page turns white!", "Why?", "14 branches work."])
    harness.check("a number and a short form stay whole",
                  tts_service.split_sentences("It took 10.7 minutes, e.g. the fastest.")
                  == ["It took 10.7 minutes, e.g. the fastest."])
    harness.check("one sentence comes back alone", tts_service.split_sentences("Hello there") == ["Hello there"])


def test_two_sentences_are_spoken_apart_and_joined_with_the_sentence_pause_defect():
    # Defect: an animation's words were given to the voice as one text, which left 0.16 to 0.5 s between its sentences;
    # the owner heard the draft as "one sentence". Fix: each sentence is spoken alone and joined with the pause.
    tone_voice = _ToneVoice()
    old_engine, old_cache_dir = tts_service.ENGINES["chatterbox"], tts_service.CACHE_DIR
    tts_service.ENGINES["chatterbox"] = tone_voice
    tts_service.CACHE_DIR = Path(tempfile.mkdtemp())
    speech_server = model_server_fakes.serving_speech_engines()
    speech_server.__enter__()
    try:
        path = tts_service.speak_animation(text="The page stays on the review step. It says nothing.", language="en")
        harness.check("each sentence was spoken alone",
                      tone_voice.text_list == ["The page stays on the review step.", "It says nothing."],
                      str(tone_voice.text_list))
        samples, rate = soundfile.read(path, dtype="float32")
        quiet = np.abs(samples) < 1e-4
        longest, run = 0, 0
        for is_quiet in quiet:
            run = run + 1 if is_quiet else 0
            longest = max(longest, run)
        gap_s = config.settings.narration.sentence_gap_s
        harness.check("the two sentences are joined with the sentence pause",
                      abs(longest / rate - gap_s) < 0.02, f"{longest / rate:.3f} s against {gap_s} s")
        harness.check("the same animation again is the same file", tts_service.speak_animation(
            text="The page stays on the review step. It says nothing.", language="en") == path)
    finally:
        speech_server.__exit__(None, None, None)
        tts_service.ENGINES["chatterbox"], tts_service.CACHE_DIR = old_engine, old_cache_dir
