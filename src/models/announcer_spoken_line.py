"""One line of an announcer opening as the voice spoke it, before the style shapes it."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class AnnouncerSpokenLineSpec:
    kind: str                                                 # the style's kind of line (`hush`, `name`) it was spoken as
    samples: np.ndarray                                       # the voice's mono samples
    sample_rate: int                                          # their rate
