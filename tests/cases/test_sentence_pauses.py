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
from services import narration_service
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
    old_engine, old_cache_dir = model_server_fakes.SPEAKER_DICT["chatterbox"], tts_service.CACHE_DIR
    model_server_fakes.SPEAKER_DICT["chatterbox"] = tone_voice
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
                      abs(longest / rate - (gap_s + tts_service.EDGE_PAD_S)) < 0.02,
                      f"{longest / rate:.3f} s against {gap_s} s and the quiet room after the first sentence's fade")
        harness.check("the same animation again is the same file", tts_service.speak_animation(
            text="The page stays on the review step. It says nothing.", language="en") == path)
    finally:
        speech_server.__exit__(None, None, None)
        model_server_fakes.SPEAKER_DICT["chatterbox"], tts_service.CACHE_DIR = old_engine, old_cache_dir


def test_a_scenes_animation_with_three_sentences_is_heard_with_half_a_second_between_them_defect():
    # Defect: the full video's narration ran an animation's sentences together ("it's like the whole text is one
    # sentence ... pausing between sentences"), 0.16 to 0.5 s apart. Fix: each sentence is spoken alone and 0.55 s of quiet
    # (`narration.sentence_gap_s`) follows it; the animation's own hold and the pause before the next animation stay.
    tone_voice = _ToneVoice()
    old_engine, old_cache_dir = model_server_fakes.SPEAKER_DICT["chatterbox"], tts_service.CACHE_DIR
    model_server_fakes.SPEAKER_DICT["chatterbox"] = tone_voice
    tts_service.CACHE_DIR = Path(tempfile.mkdtemp())
    speech_server = model_server_fakes.serving_speech_engines()
    speech_server.__enter__()
    try:
        scene = {"id": "s01-a", "animations": [
            {"text": "The page stays on step one. It says nothing! Why is that?", "cue": "a row", "mood": "calm", "hold": 1.0},
            {"text": "Next comes step two.", "cue": "a row", "mood": "calm"}]}
        timing = narration_service.narrate_scene(scene=scene, language="en", output_root=Path(tempfile.mkdtemp()))
    finally:
        speech_server.__exit__(None, None, None)
        model_server_fakes.SPEAKER_DICT["chatterbox"], tts_service.CACHE_DIR = old_engine, old_cache_dir
    narration = config.settings.narration
    first, second = timing["animations"]
    harness.check("each sentence was spoken alone, the next animation's after them",
                  tone_voice.text_list == ["The page stays on step one.", "It says nothing!", "Why is that?",
                                           "Next comes step two."], str(tone_voice.text_list))
    harness.check("the sentence pause is half a second and a bit", narration.sentence_gap_s == 0.55, str(narration.sentence_gap_s))
    # three one-second sentences, each faded out and followed by its quiet room, with two pauses between them, then the hold
    harness.check("the first animation lasts its three sentences, two sentence pauses and its hold",
                  abs(first["seconds"] - (3 + 3 * tts_service.EDGE_PAD_S + 2 * narration.sentence_gap_s + 1.0)) < 0.02,
                  str(first["seconds"]))
    # a question closes the first animation's text, so the longer question pause comes before the second
    harness.check("the second animation starts after the first one's end and the pause the last sentence earns",
                  abs(second["start"] - (first["end"] + narration.question_gap_s)) < 0.02, f"{first['end']} {second['start']}")
