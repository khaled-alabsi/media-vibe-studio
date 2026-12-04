"""What the tempo analysis found in one music track: its speed and where its bars start."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class BarGridResult:
    """A track's tempo and its bar lines: the beats a minute, how many beats make a bar, and the second each bar starts."""

    tempo_bpm: float                                          # beats a minute, from the steady gap between the beats
    beats_per_bar: int                                        # 4 for most tracks, 3 for a waltz-like one
    bar_seconds: list[float]                                  # the second each bar starts, in order
