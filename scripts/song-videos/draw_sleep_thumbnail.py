"""Draws the thumbnail of a sleep video: a picture of a sleeping baby with letters Z that rise from its mouth, each larger than the one before.

Usage, from the program folder:
  .venv/bin/python scripts/song-videos/draw_sleep_thumbnail.py <looks.json> <name> <out.jpg>
looks.json holds for each name a `thumbnail`: its `picture`, and `zzz`, a list of [x, y, height, turn in degrees] with the middle of each letter, its places
and heights as shares of the picture. Put them into the dark free part of the picture, never over the face.
"""

import argparse
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

FONT_PATH = Path(__file__).resolve().parents[2] / "assets" / "downloaded" / "fonts" / "LilitaOne-Regular.ttf"
SIZE = (1280, 720)
LETTER_COLOUR = (255, 244, 214)
GLOW_COLOUR = (255, 196, 110)


def draw_letter(height: int,
                turn: float) -> Image.Image:
    """Give me one letter Z, turned, alone on a clear picture."""

    font = ImageFont.truetype(font=str(FONT_PATH), size=int(height * 1.45))
    side = height * 3
    letter = Image.new(mode="L", size=(side, side), color=0)
    ImageDraw.Draw(im=letter).text(xy=(side / 2, side / 2), text="Z", font=font, fill=255, anchor="mm")

    return letter.rotate(angle=turn, resample=Image.Resampling.BICUBIC)


def lay_letters(picture: Image.Image,
                zzz_list: list[list[float]]) -> Image.Image:
    """Give me the picture with the letters on it, each with a soft shadow and a warm glow."""

    laid = picture.convert("RGB")
    for x, y, share, turn in zzz_list:
        letter = draw_letter(height=int(share * SIZE[1]), turn=turn)
        corner = (int(x * SIZE[0] - letter.width / 2), int(y * SIZE[1] - letter.height / 2))
        mask = Image.new(mode="L", size=SIZE, color=0)
        mask.paste(im=letter, box=corner)
        glow = mask.filter(ImageFilter.GaussianBlur(radius=share * 110)).point(lambda value: int(value * 0.8))
        laid.paste(im=GLOW_COLOUR, box=(0, 0, *SIZE), mask=glow)
        laid.paste(im=LETTER_COLOUR, box=(0, 0, *SIZE), mask=mask)

    return laid


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("looks", type=Path)
    parser.add_argument("name")
    parser.add_argument("out", type=Path)
    options = parser.parse_args()
    thumbnail = json.loads(options.looks.read_text(encoding="utf-8"))[options.name]["thumbnail"]

    picture = Image.open(options.looks.parent / thumbnail["picture"]).convert("RGB")
    # The picture fills the frame; what is too much of it goes at the top and the bottom, or at the sides
    scale = max(SIZE[0] / picture.width, SIZE[1] / picture.height)
    large = picture.resize(size=(round(picture.width * scale), round(picture.height * scale)), resample=Image.Resampling.LANCZOS)
    left, top = (large.width - SIZE[0]) // 2, (large.height - SIZE[1]) // 2
    lay_letters(picture=large.crop((left, top, left + SIZE[0], top + SIZE[1])), zzz_list=thumbnail["zzz"]).save(options.out, quality=93)
    print(f"THUMBNAIL DRAWN {options.out}")


if __name__ == "__main__":
    main()
