"""The mask of a singer: white where she is, black elsewhere, cut from the cut-out of the picture her singing clip was made
from, so a page shows only her and not the black behind her (a full body clip stands in the open on a grid or a rooftop).

The cut-out comes from the background remover (BEN3 on `mvs serve-models`, `POST /v1/images/background-removal`, whose form
field `output=mask` gives this mask). The mask is grown by a few pixels, so her small head moves stay inside it, and softened
at its edge, so no hard cut-out line shows."""

from __future__ import annotations

import cv2
import numpy as np
from PIL import Image

__all__ = ["GROW_PIXELS", "SOFTEN_PIXELS", "build_singer_mask"]

GROW_PIXELS = 18                                              # her head turns and sways a little while she sings
SOFTEN_PIXELS = 9                                             # the mask's edge fades over about this many pixels


def build_singer_mask(cutout: Image.Image,
                      grow_pixels: int = GROW_PIXELS,
                      soften_pixels: int = SOFTEN_PIXELS) -> Image.Image:
    """Give me the singer's mask of her cut-out, a grey picture the size of the cut-out: white where she is, grown by
    `grow_pixels` and softened over `soften_pixels` at its edge; ValueError for a size below 0."""

    if grow_pixels < 0 or soften_pixels < 0:
        raise ValueError("`grow` and `soften` are a number of pixels, 0 or more")
    # 1. how solid each pixel of the cut-out is
    alpha_array = np.asarray(cutout.convert("RGBA"))[:, :, 3]

    # 2. grow it, so a head that turns a little stays inside
    kernel = cv2.getStructuringElement(shape=cv2.MORPH_ELLIPSE, ksize=(2 * grow_pixels + 1, 2 * grow_pixels + 1))
    grown_array = cv2.dilate(src=alpha_array, kernel=kernel)

    # 3. soften its edge
    blur_size = 2 * soften_pixels + 1
    mask_array = cv2.GaussianBlur(src=grown_array, ksize=(blur_size, blur_size), sigmaX=0)

    return Image.fromarray(mask_array, mode="L")
