"""Cuts a short sample out of a song for drafts: the given stretches one after the other, each cut on a beat and joined softly.

Usage: make_sample.py <song> <features of the song> <output.wav> <from-to> [<from-to> ...]      seconds, such as 44.7-52.2
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import soundfile

JOIN_SECONDS = 0.04
START_FADE_SECONDS, END_FADE_SECONDS = 0.3, 1.2


def make_sample(song: Path, beat_list: list[float], span_list: list[tuple[float, float]]) -> tuple[np.ndarray, int]:
    """Give me the stretches as one sound, with its sample rate."""

    wave, rate = soundfile.read(song, always_2d=True)
    join = int(JOIN_SECONDS * rate)
    ramp = np.linspace(0, 1, join)[:, None]
    sample = np.zeros((0, wave.shape[1]))
    for start, end in span_list:
        start_beat, end_beat = (min(beat_list, key=lambda beat: abs(beat - second)) for second in (start, end))
        part = wave[int(start_beat * rate):int(end_beat * rate) + join].copy()
        if len(sample):
            part[:join] = part[:join] * ramp + sample[-join:] * (1 - ramp)
            sample = sample[:-join]
        sample = np.vstack([sample, part])
        print(f"{start_beat:.2f} to {end_beat:.2f} s")
    start_fade, end_fade = int(START_FADE_SECONDS * rate), int(END_FADE_SECONDS * rate)
    sample[:start_fade] *= np.linspace(0, 1, start_fade)[:, None]
    sample[-end_fade:] *= np.linspace(1, 0, end_fade)[:, None]

    return sample, rate


if __name__ == "__main__":
    beats = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))["beats"]
    spans = [tuple(float(second) for second in text.split("-")) for text in sys.argv[4:]]
    sound, sound_rate = make_sample(song=Path(sys.argv[1]), beat_list=beats, span_list=spans)
    soundfile.write(sys.argv[3], sound, sound_rate)
    print(f"{len(sound) / sound_rate:.2f} s")
