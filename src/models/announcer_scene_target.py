"""Where and how an announcer opening's scene sound is written: the file, its rate and the quiet before the first line."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class AnnouncerSceneTargetSpec:
    scene_path: Path                                          # the scene's sound file; each line's file is written beside it
    rate: int                                                 # the scene's rate, the narrator's, so the video can join it with the others
    lead_in_s: float                                          # the quiet before the opening starts
