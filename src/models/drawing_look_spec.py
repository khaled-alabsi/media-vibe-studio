"""One look a video's drawn pictures can have: its name, the sentence that opens every prompt, and the painting it needs."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class DrawingLookSpec:
    name: str                                                 # as `drawing-looks.json` and a project's `drawingLook` write it
    sentence: str                                             # the look in words, said first in every prompt
    paint: str                                                # the painting laid over a flat drawing made by code; "" for none
