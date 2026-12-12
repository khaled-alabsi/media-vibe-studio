"""One picture asked of an image model: which model draws it, from which words, and the settings the asker fixes."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class PictureRequest:
    model: str                                                # the image model's name in `image-models.json` (`klein`, `iris`)
    prompt: str                                               # the words the model draws from
    width_px: int | None = None                               # the picture's width; None (with height_px): the model's own square
    height_px: int | None = None                              # the picture's height; None (with width_px): the model's own square
    seed: int | None = None                                   # the same seed and words make the same picture; None: the program's
    steps: int | None = None                                  # denoising steps; None: the model's own
    guidance: float | None = None                             # how closely the picture follows the words; None: the model's own
    # the bytes of each picture the new one keeps a person, a thing or a look from (`POST /v1/images/edits`); empty: words only
    reference_list: tuple[bytes, ...] = ()

    def __post_init__(self) -> None:
        if (self.width_px is None) != (self.height_px is None):
            raise ValueError(f"width_px and height_px come together: got width_px={self.width_px!r}, height_px={self.height_px!r}")
