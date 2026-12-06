"""The end of every written voice line: a take that ends in loud sound fades out and gets a little quiet room, so the
listener never hears the sound cut off and the next line never starts on its tail."""

from __future__ import annotations

import tempfile
from pathlib import Path

import numpy as np
import soundfile

from support import harness

from services import tts_service

RATE = 24000


def _write_line(samples: np.ndarray) -> np.ndarray:
    """Give me what `_write_trimmed_animation` writes for `samples`, read back from its WAV file."""

    old_cache_dir = tts_service.CACHE_DIR
    tts_service.CACHE_DIR = Path(tempfile.mkdtemp())
    try:
        target = tts_service.CACHE_DIR / "line.wav"
        tts_service._write_trimmed_animation(target=target, samples=samples, sample_rate=RATE)
        written, rate = soundfile.read(target, dtype="float32")
    finally:
        tts_service.CACHE_DIR = old_cache_dir

    return written


def _make_tone(seconds: float) -> np.ndarray:
    return (0.5 * np.sin(2 * np.pi * 220 * np.arange(int(seconds * RATE)) / RATE)).astype(np.float32)


def test_a_line_that_ends_loud_is_written_faded_out_with_quiet_room_defect():
    # Defect: 6 of 10 spoken lines of a video still peaked between -0.6 and -6.8 dB in their last 0.12 s, so the voice
    # stopped abruptly in the middle of a sound ("cut off at the end"). Fix: the last 0.07 s of every written line fades
    # out with a cosine, and a line that ended loud gets the same quiet room after it a line trimmed from silence has.
    written = _write_line(_make_tone(1.0))
    last_tail = written[-int(0.05 * RATE):]
    harness.check("the last 0.05 s no longer peaks loud", float(np.max(np.abs(last_tail))) < 0.1,
                  f"peak {float(np.max(np.abs(last_tail))):.3f}")
    harness.check("the very last sample is silent", abs(float(written[-1])) < tts_service.SILENCE_LEVEL, str(written[-1]))
    harness.check("the sound before the fade is untouched",
                  np.allclose(written[:int(0.5 * RATE)], _make_tone(1.0)[:int(0.5 * RATE)], atol=1e-3))
    quiet_room = int(tts_service.EDGE_PAD_S * RATE)
    harness.check("quiet room follows the fade",
                  float(np.max(np.abs(written[-quiet_room:]))) < tts_service.SILENCE_LEVEL,
                  f"{float(np.max(np.abs(written[-quiet_room:]))):.4f}")
    harness.check("the line is longer by exactly that quiet room", len(written) == RATE + quiet_room, str(len(written)))


def test_a_line_that_already_ends_in_silence_keeps_its_length_defect():
    # Defect: the fade must not lengthen or reshape a line whose take already ended in quiet. Fix: only a line whose sound
    # runs to its last sample gets quiet room added; a line with its own quiet tail is written as long as it was.
    pad = int(tts_service.EDGE_PAD_S * RATE)
    samples = np.concatenate([_make_tone(1.0), np.zeros(3 * pad, dtype=np.float32)])
    written = _write_line(samples)
    harness.check("the length is the sound and the usual pad", len(written) == RATE + pad, str(len(written)))
    harness.check("the last sample is silent", abs(float(written[-1])) < tts_service.SILENCE_LEVEL)


def test_a_line_shorter_than_the_fade_is_faded_whole_without_an_error():
    written = _write_line(_make_tone(0.02))
    harness.check("a 0.02 s line ends silent", abs(float(written[-1])) < tts_service.SILENCE_LEVEL, str(written[-1]))
