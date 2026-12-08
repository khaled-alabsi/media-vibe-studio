"""One stretch of speech found in a recording, and how clean it is."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class SpeechStretchSpec:
    """A run of 20 ms pieces of a recording that holds one person speaking."""

    start_frame: int                                          # the first 20 ms piece of the stretch
    end_frame: int                                            # one past its last piece
    quality_db: float                                         # how far the stretch's loud parts stand above its quiet parts, 60 lower when it is clipped

    @property
    def length(self) -> int:
        """How many 20 ms pieces the stretch holds."""

        return self.end_frame - self.start_frame
