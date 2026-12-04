"""How loud a finished sound is to be made."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class LoudnessTargetSpec:
    """The loudness a sound is brought to: how loud it is overall, the highest peak it may reach, and its sample rate."""

    target_lufs: float                                        # the whole sound's loudness, in LUFS (-14 is what the feeds play at)
    true_peak_db: float                                       # no peak between samples may be above this, in dBTP
    rate: int                                                 # the sample rate of the sound that is written
