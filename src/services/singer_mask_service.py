"""The mask of a singer: white where she is, black elsewhere, cut from the cut-out of the picture her singing clip was made
from, so a page shows only her and not the black behind her (a full body clip stands in the open on a grid or a rooftop).

The cut-out comes from the background remover (BEN3 on `mvs-sp serve-models`, `POST /v1/images/background-removal`, whose form
field `output=mask` gives this mask). The mask is grown by a few pixels, so her small head moves stay inside it, and softened
at its edge, so no hard cut-out line shows."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

__all__ = ["CLIP_GROW_PIXELS", "CLIP_MASK_FPS", "GROW_PIXELS", "SOFTEN_PIXELS", "build_singer_mask",
           "build_singer_mask_clip"]

GROW_PIXELS = 18                                              # her head turns and sways a little while she sings
SOFTEN_PIXELS = 9                                             # the mask's edge fades over about this many pixels
# A mask clip follows her, so it needs only the few pixels she moves between two of its pictures. A still mask grown 18
# px showed the clip's dark backdrop as a ring round her whole body on every bright stage.
CLIP_GROW_PIXELS = 4
CLIP_MASK_FPS = 5.0                                           # pictures of her cut out a second; BEN3 takes about 1 s each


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


def build_singer_mask_clip(clip_path: Path,
                           output_path: Path,
                           cut_out: Callable[[Image.Image], Image.Image | None],
                           fps: float = CLIP_MASK_FPS,
                           grow_pixels: int = CLIP_GROW_PIXELS,
                           soften_pixels: int = SOFTEN_PIXELS) -> int:
    """Give me her mask as a clip that follows her through her singing clip, `fps` masks a second, written to
    `output_path` (an .mp4 the clip's size); returns how many masks it holds. ValueError when a picture cannot be cut out
    or the clip holds no picture."""

    if fps <= 0:
        raise ValueError("`fps` is how many masks a second, more than 0")
    # 1. read every picture of the clip, keeping one each 1/fps seconds of its own time
    capture = cv2.VideoCapture(str(clip_path))
    clip_fps = capture.get(cv2.CAP_PROP_FPS) or 25.0
    width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT))
    output_path.parent.mkdir(parents=True, exist_ok=True)
    writer = cv2.VideoWriter(str(output_path), cv2.VideoWriter_fourcc(*"mp4v"), fps, (width, height))
    frame_index = 0
    mask_count = 0
    try:
        while True:
            is_read, frame_bgr = capture.read()
            if not is_read:
                break
            if frame_index / clip_fps + 1e-6 >= mask_count / fps:
                # 2. cut her out of this picture and make its mask
                frame = Image.fromarray(cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB))
                cutout = cut_out(frame)
                if cutout is None:
                    raise ValueError(f"the picture at {frame_index / clip_fps:.2f} s of {clip_path} could not be cut out")
                mask = build_singer_mask(cutout=cutout, grow_pixels=grow_pixels, soften_pixels=soften_pixels)
                writer.write(cv2.cvtColor(np.asarray(mask), cv2.COLOR_GRAY2BGR))
                mask_count += 1
            frame_index += 1
    finally:
        capture.release()
        writer.release()
    if mask_count == 0:
        raise ValueError(f"{clip_path} holds no picture")

    return mask_count
