"""How fast the voice speaks and the pauses phase 3 puts around animations: what a script's spoken length is estimated by."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class NarrationPaceSettings:
    chars_per_second: float                                   # the voice's measured pace in characters per second
    animation_gap_s: float                                         # silence between two animations of one scene
    tail_s: float                                             # silence after a scene's last animation
