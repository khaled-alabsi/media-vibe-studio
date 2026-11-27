"""The faces a tall video lays over its scenes: the presenter's, and the speaking characters'."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class VideoFaceSpec:
    presenter: str                                            # the presenter face's name, "" when the run asks for none
    character_list: list[dict]                                # the characters that have a face
    is_tall: bool                                             # False for a wide video, which has no face animations
