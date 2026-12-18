"""The singer's mask, cut from the cut-out of the picture her clip was made from: white where she is, grown so her head moves stay
inside it, softened at its edge. The cut-out is made here: a solid disc on a clear background."""

from __future__ import annotations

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


def test_a_size_below_zero_is_refused_in_plain_words():
    try:
        singer_mask_service.build_singer_mask(cutout=_build_cutout(), grow_pixels=-1)
        harness.check("a negative growth raises", False, "a mask was made")
    except ValueError as refused:
        harness.check("the refusal says the sizes are pixels, 0 or more", "0 or more" in str(refused), str(refused))
