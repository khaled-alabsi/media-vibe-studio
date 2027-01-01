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
BOARD_SAMPLE_SCALE = 4                                        # a board is read this many times larger, so a thin line keeps its brightness
DRAWN_DIFFERENCE = 25.0                                       # a point whose grey moved this much was drawn on or wiped
DRAWN_SHARE = 0.003                                           # and this share of such points is a new thing on the board


def _read_grey_seconds(video: Path,
                       width: int,
                       height: int) -> np.ndarray:
    """Give me one small grey frame for each second of the video, in order."""

    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(video), "-vf",
                          f"fps=1,scale={width}:{height},format=gray", "-f", "rawvideo", "-"],
                         check=True, capture_output=True, timeout=DECODE_TIMEOUT_S).stdout

    return np.frombuffer(raw, np.uint8).reshape(-1, height, width).astype(float)


def _looks_the_same(first: np.ndarray,
                    later: np.ndarray,
                    is_drawn_on_board: bool) -> bool:
    """Tell me whether a viewer sees the same picture in both frames."""

    difference_array = np.abs(later - first)
    if is_drawn_on_board:
        return (difference_array > DRAWN_DIFFERENCE).mean() < DRAWN_SHARE

    return difference_array.mean() < STILL_DIFFERENCE


def find_longest_held_stretch(video: Path,
                              own_voice_span_list: list[tuple[float, float]] | None = None,
                              is_drawn_on_board: bool = False) -> tuple[float, float]:
    """Give me the longest stretch of the video in which every second looks like the stretch's first (its start and its
    length in seconds): a camera move too small to see, or no move at all, counts as held. Measured on a place Short,
    a fountain photo whose focus boxes barely moved the tall view held 23 s; a drawing with real moves held 9 s.
    `own_voice_span_list`: the stretches (start, end in seconds) where a person's own recording plays; a second there
    is never held, since it is the person speaking on film, not one picture under the narrator (rule 33).
    `is_drawn_on_board`: the scene draws thin lines on one board, so a new drawing is seen although most of it stays."""

    scale = BOARD_SAMPLE_SCALE if is_drawn_on_board else 1
    seconds = _read_grey_seconds(video=video, width=SAMPLE_WIDTH * scale, height=SAMPLE_HEIGHT * scale)
    is_own_voice_list = [any(span_start <= second < span_end for span_start, span_end in own_voice_span_list or [])
                         for second in range(len(seconds))]
    best_start, best_length = 0, 0
    for start in range(len(seconds)):
        if is_own_voice_list[start]:
            continue
        end = start
        while (end + 1 < len(seconds) and not is_own_voice_list[end + 1]
               and _looks_the_same(first=seconds[start], later=seconds[end + 1], is_drawn_on_board=is_drawn_on_board)):
            end += 1
        if end - start > best_length:
            best_start, best_length = start, end - start

    return float(best_start), float(best_length)
