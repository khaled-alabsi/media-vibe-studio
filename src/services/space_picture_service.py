"""Finds a picture from space that holds a large area of one single colour: the map it was cut from has no picture there
(open sea, the edge of what a satellite saw) and fills the hole with paint. On the fall onto a place it shows as a flat
wedge or band beside the real water."""

from pathlib import Path

import numpy as np
from PIL import Image

SQUARE_SIDE = 16                            # the picture is read in squares of this many points: real water has other points in nearly every one
MAX_FLAT_SHARE = 0.1                        # real sea stays under this: the calmest of the finished falls measured 0.02 (Bikini's open water), the picture with the painted wedge 0.25


def measure_flat_share(picture_path: Path) -> float:
    """Give me the share of the picture's small squares that hold nothing but its most frequent colour."""

    with Image.open(picture_path) as picture:
        colour_array = np.asarray(picture.convert("RGB")).astype(np.uint32)
    colour_number_array = (colour_array[..., 0] << 16) | (colour_array[..., 1] << 8) | colour_array[..., 2]
    colour_list, count_array = np.unique(colour_number_array, return_counts=True)
    is_frequent_array = colour_number_array == colour_list[count_array.argmax()]
    row_count = is_frequent_array.shape[0] // SQUARE_SIDE
    column_count = is_frequent_array.shape[1] // SQUARE_SIDE
    whole_square_array = is_frequent_array[:row_count * SQUARE_SIDE, :column_count * SQUARE_SIDE]
    square_array = whole_square_array.reshape(row_count, SQUARE_SIDE, column_count, SQUARE_SIDE)

    return float(square_array.all(axis=(1, 3)).mean())


def list_refusals(used_file_list: list[str],
                  media_dir: Path) -> list[str]:
    """Give me every picture from space with a large area of one single colour, one sentence each; a file that is not there
    is another check's fault."""

    refusal_list = []
    for file_name in dict.fromkeys(used_file_list):
        picture_path = media_dir / file_name
        if not picture_path.is_file():
            continue
        share = measure_flat_share(picture_path=picture_path)
        if share > MAX_FLAT_SHARE:
            refusal_list.append(f"the picture from space {file_name!r} is one single flat colour over {share:.0%} of its area, a hole in "
                                f"the map it was cut from, which shows as a painted wedge or band in the fall: cut the picture from "
                                f"one clear day of a satellite (Sentinel-2) that covers the whole area")

    return refusal_list
