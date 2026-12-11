"""One picture asked of Ideogram 4.6 dev's package: the words, the settings and the pictures it keeps something from."""

from __future__ import annotations

from dataclasses import dataclass, field

from PIL import Image


@dataclass(frozen=True)
class IdeogramDrawRequest:
    prompt: str                                               # the words, sent to the model as written
    seed: int                                                 # the same seed and words make the same picture
    steps: int                                                # denoising steps; the preset's own are 12
    side_px: int | None                                       # the square's side; None: the size of the first reference picture
    reference_picture_list: list[Image.Image] = field(default_factory=list)   # the pictures an edit keeps a person, thing or look from
