"""A finished video that shows a photo of the project at hand: its name, its words and the photos both show."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class PictureShareResult:
    name: str                       # the finished video's name, as a refusal says it
    word_set: set[str]              # the different words it speaks, which tell whether two videos are versions of one
    shared_file_list: list[str]     # the project's own file names of the photos both videos show
