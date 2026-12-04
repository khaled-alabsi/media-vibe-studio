"""What FFmpeg's loudness meter read from a sound: the numbers its second pass needs."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class LoudnessMeasurementResult:
    """One sound's loudness as `loudnorm` measures it in its first pass."""

    integrated_lufs: float                                    # the whole sound's loudness; -inf for a silent sound
    true_peak_db: float                                       # the highest sample peak between samples, in dBTP
    range_lu: float                                           # how far the loud and quiet parts lie apart
    threshold_lufs: float                                     # the gate below which the meter ignores the sound
    offset_db: float                                          # the gain `loudnorm` itself advises for the target
