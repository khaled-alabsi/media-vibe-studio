"""Lay the scan of a newspaper or book page as bright paper on a dark desk in a tall picture, with the lines that prove a sentence in full
light and the rest of the page dimmed.

Usage: .venv/bin/python scripts/light_newspaper_page.py <scan> <picture.jpg> --lines <first row> <last row> [--view still|move|reel]
       [--height <share>]
`--lines` are the rows of the scan, in pixels, between which the proving lines stand. `--view` says where the picture is shown: `move`
(the default) for a photo the camera moves in on, `still` for one that stays, `reel` for a frame of a film reel. `--height` is the place
of the lit lines down the picture, as a share of its height. Prints the box of the lit lines, to copy into the scene's data as the part
the camera goes to. Give it a scan without small print sent through the photo enlarger, which invents letters.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

PICTURE_SIZE = (1620, 2880)                                 # one and a half tall frames, so the camera can come closer and stay sharp
PAGE_WIDTH_SHARE_DICT = {"still": 0.77, "move": 0.63, "reel": 0.64}  # still: inside the 120 px band; move: inside it after the move
FOCUS_BOX_MARGIN = 0.04                                     # room at each side of the box, so the move ends with the print inside the band
DIMMED_LIGHT = 0.6                                          # the light on the lines that prove nothing: readable, clearly darker
LIGHT_FEATHER = 18                                          # pixels over which the light fades at its edge
PAPER_BRIGHTNESS = 236.0                                    # the paper in full light, a little under white
DESK_BRIGHTNESS = 62.0                                      # the dark desk under the paper
PAPER_MARGIN = 44                                           # the paper's own empty edge round the print, in pixels
PAPER_TINT = (1.0, 0.975, 0.925)                            # old paper; a stronger tint makes the build take two pages for one photo
LIT_MARGIN = 0.05                                           # how far the lit lines stand from the picture's top and bottom at least


def _clean_print(scan: Image.Image,
                 page_width: int) -> Image.Image:
    """Give me the scan in the width of the page, its ink dark and its paper bright and even."""

    grey_array = np.asarray(scan.convert("L"), dtype=np.float32)
    ink, paper = np.percentile(grey_array, 3), np.percentile(grey_array, 62)
    if paper - ink < 1:
        raise ValueError("the scan holds no print: its ink and its paper are the same grey")
    clean_array = np.clip((grey_array - ink) / (paper - ink), 0, 1.08) * PAPER_BRIGHTNESS
    page_height = round(scan.height * page_width / scan.width)
    clean_print = Image.fromarray(np.clip(clean_array, 0, 255).astype(np.uint8))

    return clean_print.resize((page_width, page_height), Image.LANCZOS)


def _draw_desk() -> Image.Image:
    """Give me the dark desk, a little lighter in its middle."""

    width, height = PICTURE_SIZE
    down_array, across_array = np.mgrid[0:height, 0:width].astype(np.float32)
    distance_array = np.hypot((across_array / width - 0.5) * 1.1, down_array / height - 0.45)
    grain_array = np.random.default_rng(7).normal(0, 3, (height, width))
    desk_array = np.clip(DESK_BRIGHTNESS * (1.25 - distance_array) + grain_array, 0, 255)

    return Image.fromarray(desk_array.astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2))


def light_page(scan: Image.Image,
               first_row: int,
               last_row: int,
               view: str,
               height_share: float) -> tuple[Image.Image, dict[str, float]]:
    """Give me the tall picture of the page with the rows from `first_row` to `last_row` lit, and the box of these lines as shares."""

    if not 0 <= first_row < last_row <= scan.height:
        raise ValueError(f"--lines {first_row} {last_row}: give two rows of the scan, the upper one first; it is {scan.height} pixels high")
    width, height = PICTURE_SIZE
    page = _clean_print(scan=scan, page_width=round(width * PAGE_WIDTH_SHARE_DICT[view]))
    scale = page.width / scan.width
    left = (width - page.width) // 2
    top = round(height * height_share - (first_row + last_row) / 2 * scale)
    lit_top, lit_bottom = round(top + first_row * scale), round(top + last_row * scale)
    if lit_top < height * LIT_MARGIN or lit_bottom > height * (1 - LIT_MARGIN):
        raise ValueError(f"--height {height_share}: the lit lines do not fit there; choose a place nearer the middle, or fewer lines")

    # 1. the desk, the paper's shadow, the paper, then its print, whose edge runs softly into the paper
    picture = _draw_desk()
    paper_box = (left - PAPER_MARGIN, top - PAPER_MARGIN, left + page.width + PAPER_MARGIN, top + page.height + PAPER_MARGIN)
    shadow = Image.new("L", PICTURE_SIZE, 0)
    shadow.paste(210, (paper_box[0] + 14, paper_box[1] + 24, paper_box[2] + 14, paper_box[3] + 24))
    picture.paste(0, (0, 0, width, height), shadow.filter(ImageFilter.GaussianBlur(26)))
    picture.paste(round(PAPER_BRIGHTNESS * 0.96), paper_box)
    print_edge = Image.new("L", page.size, 0)
    print_edge.paste(255, (10, 10, page.width - 10, page.height - 10))
    picture.paste(page, (left, top), print_edge.filter(ImageFilter.GaussianBlur(7)))

    # 2. the light on the proving lines
    light = Image.new("L", PICTURE_SIZE, round(255 * DIMMED_LIGHT))
    light.paste(255, (paper_box[0], lit_top, paper_box[2], lit_bottom))
    light_array = np.asarray(light.filter(ImageFilter.GaussianBlur(LIGHT_FEATHER)), dtype=np.float32) / 255
    lit_array = np.asarray(picture, dtype=np.float32) * light_array
    tinted_array = np.stack([lit_array * tone for tone in PAPER_TINT], axis=-1)
    lit_picture = Image.fromarray(np.clip(tinted_array, 0, 255).astype(np.uint8))
    focus_box = {"x": round(left / width - FOCUS_BOX_MARGIN, 3),
                 "y": round(lit_top / height, 3),
                 "w": round(page.width / width + 2 * FOCUS_BOX_MARGIN, 3),
                 "h": round((lit_bottom - lit_top) / height, 3)}

    return lit_picture, focus_box


def main(argument_list: list[str] | None = None) -> None:
    """Read the command line, write the picture and print the box of the lit lines."""

    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("scan", type=Path)
    parser.add_argument("picture", type=Path)
    parser.add_argument("--lines", type=int, nargs=2, required=True, metavar=("FIRST", "LAST"))
    parser.add_argument("--view", choices=sorted(PAGE_WIDTH_SHARE_DICT), default="move")
    parser.add_argument("--height", type=float, default=0.45)
    options = parser.parse_args(argument_list)
    with Image.open(options.scan) as scan:
        try:
            lit_picture, focus_box = light_page(scan=scan,
                                                first_row=options.lines[0],
                                                last_row=options.lines[1],
                                                view=options.view,
                                                height_share=options.height)
        except ValueError as error:
            parser.error(str(error))
    lit_picture.save(options.picture, quality=94)
    print(f"{options.picture}: the lit lines stand at {focus_box}")


if __name__ == "__main__":
    main()
