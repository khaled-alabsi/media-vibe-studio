"""What a music bed is asked to be: which narration, which track, how long, and how the track sits under the voice."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from models.bar_loop_spec import BarLoopSpec


@dataclass(frozen=True)
class MusicMixRequest:
    """One music bed to lay under a narration."""

    narration_file: Path                                      # the voice, with its sound effects
    track_file: Path                                          # the library's music file
    seconds: float                                            # how long the finished mix is
    output_file: Path                                         # where the mix is written
    level_db: float | None = None                             # how far the track sits under the voice; None for the library's standard level
    settle_db: float = 0.0                                    # how much further down the track settles after its opening; 0 for a track that keeps one level
    settle_seconds: float | None = None                       # over how many seconds it settles; None for the standard time
    voice_effect: str = ""                                    # an id of the voice treatments, put on the voice only; "" for none
    bar_loop: BarLoopSpec | None = None                       # where the track repeats on a bar line; None to repeat it from its end to its start
    quiet_window_list: tuple[tuple[float, float], ...] = ()   # (start second, end second) where the track is off, with a fade out before and a fade in after; none keeps it on
    pause_window_list: tuple[tuple[float, float], ...] = ()   # (start second, end second) where nobody speaks in a scene that asks for the music up in its pauses; it rises inside each
