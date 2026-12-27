"""Cut the two outer soldiers out of a backlit photo of soldiers on a ridge, as clean dark shapes on a clear ground.

    python3 cut_soldiers.py <photo.jpg> <folder>      writes soldier-a.png (the first man) and soldier-b.png (the second)

The photo: "Exercise Talisman Sabre 23 (7955196).jpg", U.S. Army, public domain, on Wikimedia Commons. A backlit shape
reads the same from behind as from the front, carries no weapon and shows no badge.
"""

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

PHOTO_SIZE = (4000, 2667)
MEN = {  # the box round each man in the photo, cut off above the rocks at his feet, and a point inside his chest
    "soldier-a.png": ((2760, 1190, 2985, 1728), (2868, 1400)),
    "soldier-b.png": ((1840, 1085, 2035, 1735), (1925, 1320)),
}
DARK_BELOW = 62                                        # the men are near 30, the far mountains behind them near 90
LARGER = 4                                             # the shape is drawn larger, so its edge stays smooth


def cut_man(photo: Image.Image, box: tuple, chest: tuple) -> Image.Image:
    """Give me the man in `box` whose chest is at `chest`: his own pixels, everything else clear."""

    piece = photo.crop(box)
    large = piece.resize((piece.width * LARGER, piece.height * LARGER), Image.LANCZOS)
    dark = large.convert("L").filter(ImageFilter.MedianFilter(5)).point(lambda level: 255 if level < DARK_BELOW else 0)
    ImageDraw.floodfill(dark, ((chest[0] - box[0]) * LARGER, (chest[1] - box[1]) * LARGER), 128)
    shape = dark.point(lambda level: 255 if level == 128 else 0).filter(ImageFilter.GaussianBlur(1.6))
    man = large.convert("RGBA")
    man.putalpha(shape)

    return man.crop(shape.getbbox())


def main():
    source, folder = Path(sys.argv[1]), Path(sys.argv[2])
    photo = Image.open(source).convert("RGB")
    if photo.size != PHOTO_SIZE:
        raise SystemExit(f"{source} is {photo.size}, the boxes are for {PHOTO_SIZE}")
    for name, (box, chest) in MEN.items():
        man = cut_man(photo, box, chest)
        man.save(folder / name)
        print(folder / name, man.size)


if __name__ == "__main__":
    main()
