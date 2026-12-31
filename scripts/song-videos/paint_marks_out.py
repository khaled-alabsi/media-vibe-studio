"""Paints a mark (a company's sign, a label, a letter) out of a start picture before a scene is filmed from it.

Usage, from the program folder:
  .venv/bin/python scripts/song-videos/paint_marks_out.py <folder>/shorts.png 0.42,0.60,0.45,0.63 [another box ...]

A box is left,top,right,bottom as shares of the picture's width and height. Keep it close round the mark and off every edge of another
colour, whose colour would run into it. The picture of before stays beside the clean one as <folder>/shorts-with-mark.png, and a second
run starts from it again. Look at the painted place enlarged afterwards.
"""

import argparse
import shutil
import sys
from pathlib import Path

import cv2
import numpy as np

EDGE = 6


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


def clean_picture(picture_path: Path,
                  box_list: list[tuple[float, float, float, float]]) -> Path:
    """Paint the boxes out of the picture's file, and give me the path of the picture as it was before."""

    before_path = picture_path.with_name(f"{picture_path.stem}-with-mark{picture_path.suffix}")
    if not before_path.exists():
        shutil.copyfile(src=picture_path, dst=before_path)
    picture = cv2.imread(str(before_path))
    if picture is None:
        raise SystemExit(f"{before_path} is no picture")
    cv2.imwrite(str(picture_path), paint_marks_out(picture=picture, box_list=box_list))

    return before_path


def main() -> None:
    """Read the picture and its boxes, and paint them out."""

    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("picture", type=Path)
    parser.add_argument("boxes", type=read_box, nargs="+")
    arguments = parser.parse_args()
    if not arguments.picture.exists():
        sys.exit(f"{arguments.picture} does not exist")

    before_path = clean_picture(picture_path=arguments.picture, box_list=arguments.boxes)
    print(f"PAINTED OUT {len(arguments.boxes)} in {arguments.picture}, the one before is {before_path.name}")


if __name__ == "__main__":
    main()
