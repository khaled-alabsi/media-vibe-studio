"""Paints a mark (a company's sign, a label, a letter) out of a start picture before a scene is filmed from it.

Usage, from the program folder:
  .venv/bin/python scripts/song-videos/paint_marks_out.py <folder>/shorts.png 0.42,0.60,0.45,0.63 [another box ...]

A box is left,top,right,bottom as shares of the picture's width and height. Keep it close round the mark and off every edge of another
colour, whose colour would run into it. The picture of before stays beside the clean one as <folder>/shorts-with-mark.png, and a second
run starts from it again. Look at the painted place enlarged afterwards.

With --skin the box holds a dark patch on skin that looks like a bruise: the patch gets the colour of the skin round it, and the skin's
own lines stay. Lay the box so that its oval holds the whole patch and touches only skin.
"""

import argparse
import shutil
import sys
from pathlib import Path

import cv2
import numpy as np

EDGE = 6

# On skin: what is finer than this share of the box is a line of the skin and stays; the colour is spread on a small copy of this many
# points, in this many steps
LINE_WIDTH = 0.05
SMALL = 64
SPREAD_STEPS = 3000


def read_box(text: str) -> tuple[float, float, float, float]:
    """Give me the four shares of a box, and refuse one that lies outside the picture or has no size."""

    part_list = text.split(",")
    if len(part_list) != 4:
        raise argparse.ArgumentTypeError(f"{text}: a box has four numbers, left,top,right,bottom")
    left, top, right, bottom = (float(part) for part in part_list)
    if not (0 <= left < right <= 1 and 0 <= top < bottom <= 1):
        raise argparse.ArgumentTypeError(f"{text}: the numbers are shares from 0 to 1, left before right and top before bottom")

    return left, top, right, bottom


def paint_marks_out(picture: np.ndarray,
                    box_list: list[tuple[float, float, float, float]]) -> np.ndarray:
    """Give me the picture with each box filled from what is round it."""

    height, width = picture.shape[:2]
    mask = np.zeros(shape=(height, width), dtype=np.uint8)
    for left, top, right, bottom in box_list:
        mask[round(top * height):round(bottom * height), round(left * width):round(right * width)] = 255

    return cv2.inpaint(picture, mask, EDGE, cv2.INPAINT_TELEA)


def _spread_colour_inwards(colour: np.ndarray,
                           inside: np.ndarray) -> np.ndarray:
    """Give me the colours with the inside filled softly from its rim, as if they had run into each other."""

    height, width = colour.shape[:2]
    small_size = (max(8, round(width * SMALL / max(height, width))), max(8, round(height * SMALL / max(height, width))))
    small_inside = cv2.resize(src=inside.astype(np.float32), dsize=small_size, interpolation=cv2.INTER_AREA) > 0
    rim_colour = cv2.resize(src=colour, dsize=small_size, interpolation=cv2.INTER_AREA)
    filled = rim_colour.copy()
    filled[small_inside] = rim_colour[~small_inside].mean(axis=0)
    for _ in range(SPREAD_STEPS):
        border = cv2.copyMakeBorder(src=filled, top=1, bottom=1, left=1, right=1, borderType=cv2.BORDER_REPLICATE)
        neighbour_mean = (border[:-2, 1:-1] + border[2:, 1:-1] + border[1:-1, :-2] + border[1:-1, 2:]) / 4
        filled[small_inside] = neighbour_mean[small_inside]

    return cv2.resize(src=filled, dsize=(width, height), interpolation=cv2.INTER_CUBIC)


def lift_patches_on_skin(picture: np.ndarray,
                         box_list: list[tuple[float, float, float, float]]) -> np.ndarray:
    """Give me the picture with the dark patch in each box as bright as the skin round it, its fine lines kept."""

    height, width = picture.shape[:2]
    lifted = picture.astype(np.float32)
    for left, top, right, bottom in box_list:
        rows = slice(round(top * height), round(bottom * height))
        columns = slice(round(left * width), round(right * width))
        part = lifted[rows, columns]
        part_height, part_width = part.shape[:2]
        row_array, column_array = np.mgrid[0:part_height, 0:part_width]
        # 0 in the middle of the box, 1 on the oval that touches its sides
        distance = np.hypot((column_array + 0.5) / part_width * 2 - 1, (row_array + 0.5) / part_height * 2 - 1)

        blurred = cv2.GaussianBlur(src=part, ksize=(0, 0), sigmaX=max(1.5, min(part_height, part_width) * LINE_WIDTH))
        soft_skin = _spread_colour_inwards(colour=blurred, inside=distance < 0.92)
        share = np.clip((0.98 - distance) / 0.2, a_min=0, a_max=1)[:, :, None]
        share = share * share * (3 - 2 * share)
        lifted[rows, columns] = part * (1 - share) + (soft_skin + part - blurred) * share

    return np.clip(lifted.round(), a_min=0, a_max=255).astype(np.uint8)


def clean_picture(picture_path: Path,
                  box_list: list[tuple[float, float, float, float]],
                  is_skin: bool = False) -> Path:
    """Paint the boxes out of the picture's file, and give me the path of the picture as it was before."""

    before_path = picture_path.with_name(f"{picture_path.stem}-with-mark{picture_path.suffix}")
    if not before_path.exists():
        shutil.copyfile(src=picture_path, dst=before_path)
    picture = cv2.imread(str(before_path))
    if picture is None:
        raise SystemExit(f"{before_path} is no picture")
    paint = lift_patches_on_skin if is_skin else paint_marks_out
    cv2.imwrite(str(picture_path), paint(picture=picture, box_list=box_list))

    return before_path


def main() -> None:
    """Read the picture and its boxes, and paint them out."""

    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("picture", type=Path)
    parser.add_argument("boxes", type=read_box, nargs="+")
    parser.add_argument("--skin", action="store_true", help="a dark patch on skin: bring it to the skin's colour and keep its lines")
    arguments = parser.parse_args()
    if not arguments.picture.exists():
        sys.exit(f"{arguments.picture} does not exist")

    before_path = clean_picture(picture_path=arguments.picture, box_list=arguments.boxes, is_skin=arguments.skin)
    print(f"PAINTED OUT {len(arguments.boxes)} in {arguments.picture}, the one before is {before_path.name}")


if __name__ == "__main__":
    main()
