"""The finished sound of an announcer opening and where everything in it landed."""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np


@dataclass(frozen=True)
class AnnouncerPlacedSoundSpec:
    """A library sound or the music as the mix laid it, in seconds from the start of the opening."""

    sound: str                                                # its id in the sound library
    starts_s: float
    ends_s: float
    gain_db: float


@dataclass(frozen=True)
class AnnouncerMixResult:
    samples: np.ndarray                                       # the opening's mono samples, at `rate`
    rate: int
    total_seconds: float                                      # the last line's end plus the style's tail
    line_span_list: list[tuple[float, float]]                 # where each line's words start and end, in the order they were given
    sound_list: list[AnnouncerPlacedSoundSpec]                    # every sound cue that was laid
    music: AnnouncerPlacedSoundSpec | None                        # the music, when the opening has a line it starts on
    skipped_cue_list: list[str] = field(default_factory=list)  # cues named a line the opening does not have ("slam-deep at name#2.start")
    lufs_before: float | None = None                          # the loudness the mix had before it was set; None when it was not measured
