"""Lay an old printed world map in Mercator projection round a ball, and write each name on a small paper flag, for `scene.py`.

    .venv/bin/python scripts/hidden-globe/make_globe_map.py <map picture> <out folder> <name> [<name> ...]

The map: "Weltkarte in Mercators Projection", Stieler's Hand-Atlas no. 5, Gotha: Justus Perthes, 1894, public domain
(https://commons.wikimedia.org/wiki/File:5._Weltkarte,_in_Mercator%27s_Projection._(IA_dr_5-weltkarte-in-mercators-projection-12240008).jpg).
"""

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

FONT = Path(__file__).resolve().parents[2] / "assets" / "fonts" / "LaBelleAurore.ttf"
MAP_WIDE = 12031                                             # the scan's own width, on which the four numbers below were read
WEST_X, EAST_X, EQUATOR_Y = 2081.0, 10383.0, 4241.0          # 180 degrees west, 180 degrees east and the equator, in the scan's pixels
NORTH_END, SOUTH_END = 71.5, -58.5                           # the map's own drawing ends here or holds its tables further on
BALL_WIDE, BALL_HIGH = 8192, 4096
PAPER = np.array([236, 220, 190], dtype=float)               # the bare paper of the poles
VARNISH = np.array([1.0, 0.945, 0.80])                       # an old globe's varnish has gone yellow
FLAG_WIDE, FLAG_HIGH, FONT_HIGH = 1200, 520, 400
INK = (38, 32, 60)


def lay_map_round_ball(map_path: Path) -> Image.Image:
    """Give me the map as a picture whose width is the whole turn of a globe and whose height goes from pole to pole."""
    picture = Image.open(map_path).convert("RGB")
    size_share = picture.width / MAP_WIDE
    map_array = np.asarray(picture)
    latitude_array = 90 - (np.arange(BALL_HIGH) + 0.5) * 180 / BALL_HIGH
    longitude_array = -180 + (np.arange(BALL_WIDE) + 0.5) * 360 / BALL_WIDE
    pixel_per_degree = (EAST_X - WEST_X) / 360

    held_array = np.radians(np.clip(latitude_array, SOUTH_END, NORTH_END))
    stretched_array = np.degrees(np.log(np.tan(np.pi / 4 + held_array / 2)))                  # y = ln(tan(45 + latitude / 2))
    row_array = ((EQUATOR_Y - stretched_array * pixel_per_degree) * size_share).round().astype(int)
    column_array = ((WEST_X + (longitude_array + 180) * pixel_per_degree) * size_share).round().astype(int)
    ball_array = map_array[row_array][:, column_array].astype(float)

    outside_array = np.maximum(latitude_array - NORTH_END, SOUTH_END - latitude_array)
    paper_share = np.clip(outside_array / 1.5 + 1, 0, 1)[:, None, None]
    ball_array = ball_array * (1 - paper_share) + PAPER * paper_share

    for degree in range(-75, 90, 15):                                                         # a globe's own lines, where the map has none
        if NORTH_END < degree or degree < SOUTH_END:
            ball_array[int((90 - degree) * BALL_HIGH / 180) - 1:][:2] *= 0.72

    return Image.fromarray((ball_array * VARNISH).clip(0, 255).astype(np.uint8))


def write_flag(name: str) -> Image.Image:
    """Give me one paper flag with a name written on it in ink."""
    grain_array = np.random.default_rng(len(name)).normal(loc=0, scale=2.2, size=(FLAG_HIGH, FLAG_WIDE, 1))
    flag = Image.fromarray((np.array([244, 236, 216]) + grain_array).clip(0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1))
    draw, font = ImageDraw.Draw(flag), ImageFont.truetype(str(FONT), FONT_HIGH)
    left, top, right, bottom = draw.textbbox((0, 0), name, font=font)
    draw.text(((FLAG_WIDE - right - left) / 2, (FLAG_HIGH - bottom - top) / 2), name, font=font, fill=INK, stroke_width=5, stroke_fill=INK)

    return flag


def make_all(map_path: Path, out: Path, name_list: list[str]) -> None:
    out.mkdir(parents=True, exist_ok=True)
    lay_map_round_ball(map_path=map_path).save(out / "ball.jpg", quality=95)
    for name in name_list:
        write_flag(name=name).save(out / f"flag-{name.lower()}.png")
    print("drawn", out)


if __name__ == "__main__":
    Image.MAX_IMAGE_PIXELS = None
    make_all(map_path=Path(sys.argv[1]), out=Path(sys.argv[2]), name_list=sys.argv[3:])
