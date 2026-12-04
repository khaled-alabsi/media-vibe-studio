"""The pace measure (`scripts/measure_voice_pace.py`) counts the seconds a voice speaks and leaves the long quiet out, and the
draft voice table gives a final voice its Kokoro stand-in and pace (`tts_service.find_draft_voice`). Sounds are made up here:
no voice model is loaded."""

from __future__ import annotations

import sys

import numpy as np

from support import harness

import config
from services import tts_service

sys.path.insert(0, str(config.PLAYBOOK_ROOT / "scripts"))
import measure_voice_pace  # noqa: E402

RATE = 24000


def _tone(seconds: float) -> np.ndarray:
    return np.full(int(seconds * RATE), 0.5, dtype=np.float32)


def _quiet(seconds: float) -> np.ndarray:
    return np.zeros(int(seconds * RATE), dtype=np.float32)


def test_a_long_quiet_stretch_and_the_quiet_at_both_ends_are_not_counted_as_speech():
    # 1 s of quiet, 2 s of speech, 1 s of quiet, 3 s of speech, 1 s of quiet: 5 s are spoken
    sound = np.concatenate([_quiet(1.0), _tone(2.0), _quiet(1.0), _tone(3.0), _quiet(1.0)])

    seconds = measure_voice_pace.spoken_seconds(samples=sound, rate=RATE)

    harness.check("2 s and 3 s of speech around a 1 s pause count 5 s", abs(seconds - 5.0) < 0.05, str(seconds))


def test_a_short_quiet_stretch_between_two_words_stays_in_the_speech():
    # 2 s of speech, 0.2 s of quiet (a breath between words), 2 s of speech: 4.2 s are spoken
    sound = np.concatenate([_tone(2.0), _quiet(0.2), _tone(2.0)])

    seconds = measure_voice_pace.spoken_seconds(samples=sound, rate=RATE)

    harness.check("the 0.2 s breath is kept", abs(seconds - 4.2) < 0.05, str(seconds))


def test_a_sound_with_no_speech_and_a_sound_shorter_than_one_frame_count_zero_seconds():
    silent = measure_voice_pace.spoken_seconds(samples=_quiet(2.0), rate=RATE)
    tiny = measure_voice_pace.spoken_seconds(samples=np.full(10, 0.5, dtype=np.float32), rate=RATE)

    harness.check("2 s of quiet is 0 s of speech", silent == 0.0, str(silent))
    harness.check("10 samples are under one 20 ms frame: 0 s", tiny == 0.0, str(tiny))


def test_a_two_channel_sound_is_measured_like_one_channel():
    mono = np.concatenate([_tone(1.0), _quiet(1.0), _tone(1.0)])
    stereo = np.stack([mono, mono], axis=1)

    harness.check("both give the same seconds",
                  measure_voice_pace.spoken_seconds(samples=stereo, rate=RATE)
                  == measure_voice_pace.spoken_seconds(samples=mono, rate=RATE))


def test_the_owners_copied_voice_is_drafted_in_its_kokoro_stand_in_at_its_measured_pace():
    voice, pace = tts_service.find_draft_voice(final_voice="chatterbox-copy")
    quick_voice, quick_pace = tts_service.find_draft_voice(final_voice="chatterbox-copy@1.15")

    harness.check("chatterbox-copy is drafted in bf_isabella at pace 1.109", (voice, pace) == ("bf_isabella", 1.109),
                  f"{voice} {pace}")
    harness.check("at 1.15 instead of the measured 1.25 the final voice lasts 1.25 / 1.15 times as long",
                  quick_voice == "bf_isabella" and abs(quick_pace - 1.109 * 1.25 / 1.15) < 1e-9, f"{quick_voice} {quick_pace}")


def test_a_voice_with_no_measured_pace_is_drafted_as_it_is_at_pace_1():
    harness.check("a Kokoro voice, the owner's other voices and no voice keep their name and pace 1.0",
                  [tts_service.find_draft_voice(final_voice=voice) for voice in ("af_heart", "pocket-copy", "owner-nano", "")]
                  == [("af_heart", 1.0), ("pocket-copy", 1.0), ("owner-nano", 1.0), ("", 1.0)])
