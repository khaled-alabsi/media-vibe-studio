"""The part of a recording that a voice-copying model is given."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class VoiceSampleResult:
    """A voice sample picked from a recording: its sound, and which seconds of the recording it came from."""

    samples: np.ndarray                                       # one channel of float32 between -1 and 1, at the recording's rate
    sample_rate: int
    stretch_list: list[tuple[float, float]]                   # each (start, end) in seconds of the recording the sample took speech from, in time order
    speech_seconds: float                                     # all the speech found in the recording, whether taken or not

    @property
    def seconds(self) -> float:
        """How long the sample is."""

        return len(self.samples) / self.sample_rate
