"""Where a music track is cut so its repeats join on a bar line."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class BarLoopSpec:
    """The part of a track that repeats: it starts on one bar line and ends on another, so a whole number of bars. The
    next repeat starts under the first `crossfade_seconds` of the track that follows the end, and the two blend there."""

    start_seconds: float                                      # the track's first bar line
    end_seconds: float                                        # the last bar line that leaves room for the crossfade
    crossfade_seconds: float                                  # how long one repeat fades into the next
