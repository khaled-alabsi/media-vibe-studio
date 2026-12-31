"""Draws the thumbnail of a sleep video: one moment of the video itself, lit up a little, since the video is darkened for a bedroom and a thumbnail is seen small.

Usage, from the program folder:
  .venv/bin/python scripts/song-videos/draw_sleep_thumbnail.py <loop.mp4> <out.jpg> [--at 20]
`--at`: the second of the loop. Take one in which the rain falls or the star travels, when the video has them. It needs ffmpeg.
"""

import argparse
import io
import subprocess
from pathlib import Path

from PIL import Image

SIZE = (1280, 720)
BRIGHT_LEVEL = 235        # what the brightest hundredth of the picture is lifted to
MOST_LIFT = 1.7           # more than this and the noise of the dark parts shows


def find_lift(picture: Image.Image) -> float:
    """Give me how many times brighter the picture may become until its brightest hundredth reaches BRIGHT_LEVEL."""

    count_list = picture.convert("L").histogram()
    left = sum(count_list) / 100
    level = 255
    while level > 1 and left > count_list[level]:
        left -= count_list[level]
        level -= 1

    return min(MOST_LIFT, max(1.0, BRIGHT_LEVEL / level))


def light_up(picture: Image.Image) -> Image.Image:
    """Give me the picture in the size of a thumbnail, lifted so that it is seen beside bright ones."""

    lift = find_lift(picture=picture)

    return picture.convert("RGB").resize(size=SIZE, resample=Image.Resampling.LANCZOS).point(lambda value: min(255, round(value * lift)))


def main() -> None:
    """Draw the thumbnail that the command names."""

    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("loop", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--at", type=float, default=20.0)
    options = parser.parse_args()
    command = ["ffmpeg", "-nostdin", "-v", "error", "-ss", str(options.at), "-i", str(options.loop), "-frames:v", "1", "-f", "image2pipe", "-c:v", "png", "-"]
    shot = subprocess.run(command, check=True, capture_output=True).stdout
    if not shot:
        raise SystemExit(f"STOPPED: {options.loop} has no picture at second {options.at}")
    light_up(picture=Image.open(io.BytesIO(shot))).save(options.out, quality=93)
    print(f"THUMBNAIL DRAWN {options.out}")


if __name__ == "__main__":
    main()
