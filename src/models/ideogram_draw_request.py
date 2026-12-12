"""One picture asked of Ideogram 4.6 dev's package: the words, the settings and the pictures it keeps something from."""

from __future__ import annotations

from dataclasses import dataclass, field

from PIL import Image


@dataclass(frozen=True)
class IdeogramDrawRequest:
    prompt: str                                               # the words, sent to the model as written
    seed: int                                                 # the same seed and words make the same picture
    steps: int                                                # denoising steps; the preset's own are 12
    width_px: int | None                                      # the picture's width; None (with height_px): the first reference picture's
    height_px: int | None                                     # the picture's height; None (with width_px): the first reference picture's
    reference_picture_list: list[Image.Image] = field(default_factory=list)   # the pictures an edit keeps a person, thing or look from
