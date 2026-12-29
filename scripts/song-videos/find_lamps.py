"""Finds every lamp of a place that was drawn twice, once with its lamps dark and once with them lit, so that a film can light each lamp whole.

Usage: .venv/bin/python scripts/song-videos/find_lamps.py <folder> <out.js> <dark>:<lit>[:<threshold>[:<lowest>-<highest>]] ...
It reads <folder>/<dark>.png and <folder>/<lit>.png, writes the lamps of every pair into <out.js>, and draws <folder>/<lit>-lamps.jpg with a ring
round each lamp: look at it before you use the list. <threshold>, 0.6 when left out, says how much lighter a lamp makes its place, from 0 to 1.
<lowest>-<highest>, in shares of the height from below, leaves out lamps beyond these rows.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import NamedTuple

import cv2
import numpy as np

THRESHOLD = 0.6
SMALLEST_AREA = 0.00004        # share of the picture a lamp covers at least; smaller spots are glints
MIRRORED_REACH = 1.8           # a small spot this near a lamp, in half sizes of the lamp, is its mirror image in the water
MIRRORED_SHARE = 0.4           # and it covers at most this share of the lamp


class Lamp(NamedTuple):
    """One lamp, in shares of the picture, its height counted from below."""

    x: float
    y: float
    half_wide: float
    half_high: float


def _is_mirrored(spot: Lamp, lamp: Lamp) -> bool:
    """Tell me whether a spot is only the mirror image of a larger lamp beside it."""

    is_small = spot.half_wide * spot.half_high <= MIRRORED_SHARE * lamp.half_wide * lamp.half_high
    distance = np.hypot((spot.x - lamp.x) / lamp.half_wide, (spot.y - lamp.y) / lamp.half_high)

    return is_small and distance <= MIRRORED_REACH


def find_lamps(dark: np.ndarray,
               lit: np.ndarray,
               threshold: float = THRESHOLD,
               lowest: float = 0.0,
               highest: float = 1.0) -> list[Lamp]:
    """Give me every lamp that is lit in one picture and dark in the other, from below to above."""

    gain = (lit.astype(np.float32) - dark.astype(np.float32)).max(axis=2) / 255.0
    height, width = gain.shape
    count, _, stat_array, centre_array = cv2.connectedComponentsWithStats((gain > threshold).astype(np.uint8))
    lamp_list = []
    for number in range(1, count):
        if stat_array[number, cv2.CC_STAT_AREA] < SMALLEST_AREA * width * height:
            continue
        x, y = centre_array[number]
        lamp = Lamp(x=round(float(x) / width, 4),
                    y=round(1 - float(y) / height, 4),
                    half_wide=round(stat_array[number, cv2.CC_STAT_WIDTH] / 2 / width, 4),
                    half_high=round(stat_array[number, cv2.CC_STAT_HEIGHT] / 2 / height, 4))
        if lowest <= lamp.y <= highest:
            lamp_list.append(lamp)

    own_lamp_list = [spot for spot in lamp_list if not any(_is_mirrored(spot=spot, lamp=lamp) for lamp in lamp_list)]

    return sorted(own_lamp_list, key=lambda lamp: (lamp.y, lamp.x))


def _draw_rings(lit: np.ndarray, lamp_list: list[Lamp]) -> np.ndarray:
    """Give me the lit picture with a ring round each lamp."""

    height, width = lit.shape[:2]
    ringed = lit.copy()
    for lamp in lamp_list:
        centre = (int(lamp.x * width), int((1 - lamp.y) * height))
        cv2.ellipse(ringed, centre, (int(lamp.half_wide * width) + 4, int(lamp.half_high * height) + 4), 0, 0, 360, (0, 0, 255), 2)

    return ringed


def main() -> None:
    """Read the command line, and write the lamps of every pair of pictures."""

    if len(sys.argv) < 4:
        raise SystemExit(__doc__)
    folder, out_path = Path(sys.argv[1]), Path(sys.argv[2])
    line_list = []
    for pair in sys.argv[3:]:
        dark_name, lit_name, threshold, rows = (pair.split(":") + ["", ""])[:4]
        dark, lit = cv2.imread(str(folder / f"{dark_name}.png")), cv2.imread(str(folder / f"{lit_name}.png"))
        if dark is None or lit is None or dark.shape != lit.shape:
            raise SystemExit(f"STOPPED: {dark_name}.png and {lit_name}.png are not two pictures of one size in {folder}")
        lowest, highest = (float(part) for part in (rows or "0-1").split("-"))
        lamp_list = find_lamps(dark=dark, lit=lit, threshold=float(threshold or THRESHOLD), lowest=lowest, highest=highest)
        cv2.imwrite(str(folder / f"{lit_name}-lamps.jpg"), _draw_rings(lit=lit, lamp_list=lamp_list))
        print(f"{lit_name}: {len(lamp_list)} lamps")
        rows_text = ", ".join(f"[{lamp.x}, {lamp.y}, {lamp.half_wide}, {lamp.half_high}]" for lamp in lamp_list)
        line_list.append(f'  "{lit_name}": [{rows_text}],')
    out_path.write_text("// Written by media-vibe-studio's scripts/song-videos/find_lamps.py: every lamp of a place as [x, y from below, half its width, half its height],\n"
                        "// in shares of the picture\nexport const LAMP_DICT = {\n" + "\n".join(line_list) + "\n};\n", encoding="utf-8")


if __name__ == "__main__":
    main()
