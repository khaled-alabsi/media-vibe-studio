"""Makes the standing picture of a dancer wider, so that open arms and a wide skirt stay inside the clip that is filmed from it.

The plain studio wall is drawn out at both sides; the dancer stays as she is. Film the dance from it with "picture": "<id>-wide" and "size": "832x1024".

Usage: .venv/bin/python scripts/song-videos/widen_start_picture.py <folder of the film> <id of the picture> [--shape 832x1024] [--above 0.16]
--above adds room over her head, as a share of the picture's height, for a dance in which a hand reaches up. The file is then <id>-wide-high.png.
It writes <id>-wide.png beside <id>.png and prints WIDER <file> <width>x<height>. It stops when the picture is as wide as that shape already.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image

EDGE_STRIP = 24     # so many columns at each side say what the wall looks like there
WALL_ROWS = 24      # the drawn-out wall changes its light in so many soft steps from top to bottom
SOFT_EDGE = 120     # over so many columns the picture goes over into the drawn-out wall


def build_wall(strip: Image.Image,
               width: int) -> Image.Image:
    """Give me a piece of plain wall of this width that is as light in each row as the strip."""

    # Few rows, drawn large again: a wall with fine stripes looks to the video model like something that moves fast, and it draws streaks beside her hands
    few_rows_picture = strip.resize(size=(1, WALL_ROWS), resample=Image.Resampling.BOX)

    return few_rows_picture.resize(size=(1, strip.height), resample=Image.Resampling.BICUBIC).resize(size=(width, strip.height))


def widen_picture(picture: Image.Image,
                  shape: tuple[int, int]) -> Image.Image:
    """Give me the picture in this shape, as high as before, with the wall drawn out at both sides."""

    width, height = picture.size
    wide = round(height * shape[0] / shape[1])
    if wide <= width:
        raise SystemExit(f"STOPPED: the picture is {width}x{height}, as wide as {shape[0]}x{shape[1]} already")
    left = (wide - width) // 2
    left_wall = build_wall(strip=picture.crop(box=(0, 0, EDGE_STRIP, height)), width=wide // 2)
    right_wall = build_wall(strip=picture.crop(box=(width - EDGE_STRIP, 0, width, height)), width=wide - wide // 2)
    wide_picture = Image.new(mode="RGB", size=(wide, height))
    wide_picture.paste(im=left_wall, box=(0, 0))
    wide_picture.paste(im=right_wall, box=(wide // 2, 0))

    # The picture goes over softly into the wall, so that no line stands where it ended
    ramp = Image.linear_gradient("L").rotate(angle=90).resize(size=(SOFT_EDGE, height))
    mask = Image.new(mode="L", size=(width, height), color=255)
    mask.paste(im=ramp, box=(0, 0))
    mask.paste(im=ramp.transpose(Image.Transpose.FLIP_LEFT_RIGHT), box=(width - SOFT_EDGE, 0))
    wide_picture.paste(im=picture, box=(left, 0), mask=mask)

    return wide_picture


def add_room_above(picture: Image.Image,
                   share: float) -> Image.Image:
    """Give me the picture with more of the same wall over it, so much higher as `share` of its height says."""

    turned_picture = picture.transpose(Image.Transpose.ROTATE_90)      # the wall over her head is now at the left
    room = round(picture.height * share)
    wall = build_wall(strip=turned_picture.crop(box=(0, 0, EDGE_STRIP, turned_picture.height)), width=room)
    high_picture = Image.new(mode="RGB", size=(turned_picture.width + room, turned_picture.height))
    high_picture.paste(im=wall, box=(0, 0))
    high_picture.paste(im=turned_picture, box=(room, 0))

    return high_picture.transpose(Image.Transpose.ROTATE_270)


def main() -> None:
    """Widen the picture that the command names."""

    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("folder", type=Path)
    parser.add_argument("picture_id")
    parser.add_argument("--shape", default="832x1024")
    parser.add_argument("--above", type=float, default=0.0)
    options = parser.parse_args()
    shape_width, shape_height = (int(part) for part in options.shape.split("x"))
    picture = Image.open(options.folder / f"{options.picture_id}.png").convert("RGB")
    if options.above > 0:
        picture = add_room_above(picture=picture, share=options.above)
    wide_picture = widen_picture(picture=picture, shape=(shape_width, shape_height))
    target_path = options.folder / f"{options.picture_id}-wide{'-high' if options.above > 0 else ''}.png"
    wide_picture.save(target_path)
    print(f"WIDER {target_path} {wide_picture.width}x{wide_picture.height}")


if __name__ == "__main__":
    main()
