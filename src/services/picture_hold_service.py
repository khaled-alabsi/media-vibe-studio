"""How long a rendered scene shows one picture with almost nothing changing (constitution rule 18: never one picture held
unchanged for more than about 10 seconds while the voice goes on)."""

from __future__ import annotations

import subprocess
from pathlib import Path

import numpy as np

SAMPLE_WIDTH = 72                                             # each second of the clip is read this small, in grey
SAMPLE_HEIGHT = 128
STILL_DIFFERENCE = 6.0                                        # a frame whose mean grey difference from the stretch's first is under this looks the same
HELD_LIMIT_S = 10.0                                       # the rule's "about 10 seconds"
DECODE_TIMEOUT_S = 300


def _read_grey_seconds(video: Path) -> np.ndarray:
    """Give me one small grey frame for each second of the video, in order."""

    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(video), "-vf",
                          f"fps=1,scale={SAMPLE_WIDTH}:{SAMPLE_HEIGHT},format=gray", "-f", "rawvideo", "-"],
                         check=True, capture_output=True, timeout=DECODE_TIMEOUT_S).stdout

    return np.frombuffer(raw, np.uint8).reshape(-1, SAMPLE_HEIGHT, SAMPLE_WIDTH).astype(float)


def find_longest_held_stretch(video: Path,
                              own_voice_span_list: list[tuple[float, float]] | None = None) -> tuple[float, float]:
    """Give me the longest stretch of the video in which every second looks like the stretch's first (its start and its
    length in seconds): a camera move too small to see, or no move at all, counts as held. Measured on a place Short,
    a fountain photo whose focus boxes barely moved the tall view held 23 s; a drawing with real moves held 9 s.
    `own_voice_span_list`: the stretches (start, end in seconds) where a person's own recording plays; a second there
    is never held, since it is the person speaking on film, not one picture under the narrator (rule 33)."""

    seconds = _read_grey_seconds(video)
    is_own_voice_list = [any(span_start <= second < span_end for span_start, span_end in own_voice_span_list or [])
                         for second in range(len(seconds))]
    best_start, best_length = 0, 0
    for start in range(len(seconds)):
        if is_own_voice_list[start]:
            continue
        end = start
        while (end + 1 < len(seconds) and not is_own_voice_list[end + 1]
               and np.abs(seconds[end + 1] - seconds[start]).mean() < STILL_DIFFERENCE):
            end += 1
        if end - start > best_length:
            best_start, best_length = start, end - start

    return float(best_start), float(best_length)
