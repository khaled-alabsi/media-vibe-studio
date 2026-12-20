"""The singer's mask, cut from the cut-out of the picture her clip was made from: white where she is, grown so her head moves stay
inside it, softened at its edge. The cut-out is made here: a solid disc on a clear background."""

from __future__ import annotations

import tempfile
from pathlib import Path

import cv2
import numpy as np
from PIL import Image
from PIL import ImageDraw

from support import harness

from services import singer_mask_service

SIDE = 200
RADIUS = 40


def _build_cutout() -> Image.Image:
    """A 200 px picture: clear everywhere but a solid red disc of 40 px radius in the middle."""

    cutout = Image.new("RGBA", (SIDE, SIDE), (0, 0, 0, 0))
    ImageDraw.Draw(cutout).ellipse([SIDE // 2 - RADIUS, SIDE // 2 - RADIUS, SIDE // 2 + RADIUS, SIDE // 2 + RADIUS],
                                   fill=(255, 0, 0, 255))

    return cutout


def test_the_mask_is_white_where_she_is_grown_past_her_edge_and_black_far_from_her():
    mask = np.asarray(singer_mask_service.build_singer_mask(cutout=_build_cutout()))
    middle = SIDE // 2
    harness.check("the mask is a grey picture the cut-out's size", mask.shape == (SIDE, SIDE), str(mask.shape))
    harness.check("it is white in the middle of her", mask[middle, middle] == 255, str(mask[middle, middle]))
    # her edge is at 40 px from the middle: the mask reaches 18 px past it, so 52 px is still inside and 80 px is outside
    harness.check("it reaches past her edge by the grown pixels", mask[middle, middle + RADIUS + 12] > 200,
                  str(mask[middle, middle + RADIUS + 12]))
    harness.check("it is black far from her", mask[middle, middle + RADIUS + 50] == 0 and mask[0, 0] == 0,
                  str((mask[middle, middle + RADIUS + 50], mask[0, 0])))


def test_the_edge_of_the_mask_fades_over_several_pixels_instead_of_cutting():
    mask = np.asarray(singer_mask_service.build_singer_mask(cutout=_build_cutout(), grow_pixels=18, soften_pixels=9))
    row = mask[SIDE // 2, SIDE // 2:].astype(int)
    soft_count = int(((row > 10) & (row < 245)).sum())
    harness.check("several pixels across the edge are neither white nor black", soft_count >= 6, str(soft_count))
    hard = np.asarray(singer_mask_service.build_singer_mask(cutout=_build_cutout(), grow_pixels=0, soften_pixels=0))
    harness.check("with no growing and no softening the mask is her cut-out's own shape",
                  int((hard > 127).sum()) == int((np.asarray(_build_cutout())[:, :, 3] > 127).sum()), str(int((hard > 127).sum())))


def _write_moving_square_clip(clip_path: Path) -> None:
    """A 2 s clip of 25 pictures a second: a white square 40 px wide crosses a black 200 px frame from left to right."""

    writer = cv2.VideoWriter(str(clip_path), cv2.VideoWriter_fourcc(*"mp4v"), 25.0, (SIDE, SIDE))
    for index in range(50):
        frame = np.zeros((SIDE, SIDE, 3), dtype=np.uint8)
        left = 10 + index * 2
        frame[80:120, left:left + 40] = 255
        writer.write(frame)
    writer.release()


def _cut_out_bright(picture: Image.Image) -> Image.Image:
    """A stand-in for the background remover: she is wherever the picture is bright."""

    gray = np.asarray(picture.convert("L"))
    cutout = np.zeros((*gray.shape, 4), dtype=np.uint8)
    cutout[:, :, 3] = np.where(gray > 128, 255, 0)

    return Image.fromarray(cutout, mode="RGBA")


def _find_mask_middle(capture: cv2.VideoCapture) -> float:
    is_read, frame = capture.read()
    column_list = np.nonzero(frame[:, :, 0].max(axis=0) > 127)[0]

    return float(column_list.mean()) if is_read and len(column_list) else -1.0


def test_a_mask_clip_follows_her_through_her_clip_with_only_a_few_pixels_round_her():
    folder = Path(tempfile.mkdtemp())
    _write_moving_square_clip(clip_path=folder / "singing.mp4")
    mask_count = singer_mask_service.build_singer_mask_clip(clip_path=folder / "singing.mp4", output_path=folder / "mask.mp4",
                                                            cut_out=_cut_out_bright, fps=5.0)
    harness.check("5 masks a second of a 2 s clip", mask_count == 10, str(mask_count))
    capture = cv2.VideoCapture(str(folder / "mask.mp4"))
    middle_list = [_find_mask_middle(capture=capture) for _ in range(mask_count)]
    capture.release()
    # the square's middle is at 30 px at 0 s and at 30 + 45 x 2 = 120 px at 1.8 s (picture 45, the tenth mask's)
    harness.check("the first mask sits where she is at 0 s", abs(middle_list[0] - 30) <= 3, str(middle_list))
    harness.check("the last mask sits where she is at 1.8 s", abs(middle_list[-1] - 120) <= 3, str(middle_list))
    capture = cv2.VideoCapture(str(folder / "mask.mp4"))
    _, first = capture.read()
    capture.release()
    white_width = int((first[100, :, 0] > 127).sum())
    harness.check("the mask reaches only a few pixels past her 40 px", 40 <= white_width <= 40 + 2 * 6, str(white_width))


def test_a_size_below_zero_is_refused_in_plain_words():
    try:
        singer_mask_service.build_singer_mask(cutout=_build_cutout(), grow_pixels=-1)
        harness.check("a negative growth raises", False, "a mask was made")
    except ValueError as refused:
        harness.check("the refusal says the sizes are pixels, 0 or more", "0 or more" in str(refused), str(refused))
