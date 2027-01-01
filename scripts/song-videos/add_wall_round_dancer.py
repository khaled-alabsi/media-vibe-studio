"""Puts more of the plain studio wall over and beside a dancer in her start picture, so that her hands stay inside the clip filmed from it.

Usage, from the program folder:
  .venv/bin/python scripts/song-videos/add_wall_round_dancer.py <folder>/blue-near.png <folder>/blue-look.png [--share 0.84]

The new picture has the size of the old one. She stands at its lower edge in the middle, at `--share` of her size before. The wall goes on
at the top and at both sides in the colours of the old picture's edges, so nothing of her may touch those three edges. In the scene her
clip then needs `high` larger by the same share (5.2 / 0.84), so that she keeps her size in the world.
"""

import argparse
import sys
from pathlib import Path

import cv2
import numpy as np

# The wall's colour is read from this many rows or columns at an edge, and spread along it over this share of the picture, so that no streak is seen
EDGE_LINES = 6
SPREAD_SHARE = 0.06

# A wall's edge has one calm colour. Where points this far apart differ by more than this, something of the dancer touches it
STEP_POINTS = 9
LARGEST_STEP = 24


def _read_wall_line(line_array: np.ndarray) -> np.ndarray:
    """Give me the soft colours of the wall along one edge, from the rows that lie there."""

    colour_array = line_array.astype(np.float32).mean(axis=0)
    calm_array = cv2.blur(src=colour_array, ksize=(1, STEP_POINTS))
    largest_step = np.abs(calm_array[STEP_POINTS:] - calm_array[:-STEP_POINTS]).max()
    if largest_step > LARGEST_STEP:
        raise ValueError("something of the dancer touches the picture's top or side: only a plain wall can go on there")

    return cv2.GaussianBlur(src=colour_array, ksize=(1, 0), sigmaX=0.1, sigmaY=SPREAD_SHARE * len(colour_array), borderType=cv2.BORDER_REPLICATE)


def add_wall(picture: np.ndarray,
             share: float) -> np.ndarray:
    """Give me the picture with the dancer at this share of her size, and wall over her and at both sides."""

    height, width = picture.shape[:2]
    small_height, small_width = round(height * share), round(width * share)
    small = cv2.resize(src=picture, dsize=(small_width, small_height), interpolation=cv2.INTER_AREA)
    left, top = (width - small_width) // 2, height - small_height
    right = left + small_width

    wider = np.zeros(shape=(small_height, width, 3), dtype=np.float32)
    wider[:, left:right] = small
    wider[:, :left] = _read_wall_line(small[:, :EDGE_LINES].transpose(1, 0, 2))[:, None]
    wider[:, right:] = _read_wall_line(small[:, -EDGE_LINES:].transpose(1, 0, 2))[:, None]

    full = np.zeros_like(picture, dtype=np.float32)
    full[top:] = wider
    full[:top] = _read_wall_line(wider[:EDGE_LINES])[None]

    return np.clip(a=full, a_min=0, a_max=255).round().astype(np.uint8)


def main() -> int:
    """Read the picture, add the wall and write the new one beside it."""

    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("picture", type=Path)
    parser.add_argument("new_picture", type=Path)
    parser.add_argument("--share", type=float, default=0.84)
    arguments = parser.parse_args()
    if not 0.4 <= arguments.share < 1:
        parser.error("--share lies between 0.4 and 1")
    if arguments.picture.resolve() == arguments.new_picture.resolve():
        parser.error("give the new picture a name of its own")
    picture = cv2.imread(str(arguments.picture))
    if picture is None:
        parser.error(f"{arguments.picture} is no picture")

    try:
        wider_picture = add_wall(picture=picture, share=arguments.share)
    except ValueError as error:
        print(f"STOPPED: {error}")
        return 1
    if not cv2.imwrite(str(arguments.new_picture), wider_picture):
        print(f"STOPPED: {arguments.new_picture} was not written")
        return 1
    print(f"WALL ADDED: {arguments.new_picture}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
