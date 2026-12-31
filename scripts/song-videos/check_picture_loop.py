"""Checks a loop of draw_picture_loop.mjs before hours are made of it: no picture holds a line across its whole width or height, none jumps, and the last one
flows into the first.

Usage, from the program folder:
  .venv/bin/python scripts/song-videos/check_picture_loop.py <loop.mp4> [--look <looks.json> <name>]
It reads every picture and ends with RIGHT, or names each fault with its second. With --look it knows the still drawing of the loop, and allows the lines that
the drawing itself holds, such as the edge of a wall. It then also names a night sky through which nothing travels.
"""

import argparse
import json
import math
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image

SIZE = (1920, 1080)
FPS = 30
STRONGEST_LINE = 2.0                                     # brightness steps of 255 between a line and its neighbours, over the whole width
LINE_OVER_DRAWING = 1.3                                  # times the strongest line of the still drawing that a line of the loop may have
DRAWING_BORDER = 0.02                                    # share of the drawing on each side that the loop never shows
LARGEST_JUMP = 2.5                                     # times the usual difference between two pictures
SQUARE = 8                                               # points to a side; the encoding gives the first picture alone its fine grain, which a square's average leaves out
TRAVELLER_LIST = ("star", "cloud")                       # what picture_loop_page.html can send across the sky
SHORTEST_WAY = 0.3                                       # share of the picture that it crosses
LARGEST_SEAM = 0.5                                      # steps of 255 between the squares of the last picture and the first; right loops measured 0.22 to 0.32


def measure_line(picture: np.ndarray) -> float:
    """Give me how much the clearest straight line across the whole picture differs from the lines beside it."""

    strength_list = []
    for turned in (picture, picture.T):
        difference = turned[1:-1] - (turned[:-2] + turned[2:]) / 2
        strength_list.append(float(np.max(np.abs(np.median(difference, axis=1)))))

    return max(strength_list)


def find_strongest_allowed_line(drawing: np.ndarray | None) -> float:
    """Give me how strong a line across the loop may be: more when the still drawing holds a line of its own."""

    if drawing is None:
        return STRONGEST_LINE
    down, across = (max(2, round(side * DRAWING_BORDER)) for side in drawing.shape)
    seen_part = drawing[down:-down, across:-across]

    return max(STRONGEST_LINE, measure_line(picture=seen_part) * LINE_OVER_DRAWING)


def average_squares(picture: np.ndarray) -> np.ndarray:
    """Give me the picture as small squares, each averaged to one value."""

    rows, columns = picture.shape[0] // SQUARE, picture.shape[1] // SQUARE

    return picture[:rows * SQUARE, :columns * SQUARE].reshape(rows, SQUARE, columns, SQUARE).mean(axis=(1, 3))


def find_faults(picture_list: list[np.ndarray] | object,
                drawing: np.ndarray | None = None) -> list[str]:
    """Give me each fault of the pictures of a loop, in words. `drawing` is the still picture the loop was made from."""

    strongest_allowed_line = find_strongest_allowed_line(drawing=drawing)
    fault_list, step_list, square_step_list = [], [], []
    first = before = squares_before = None
    for number, picture in enumerate(picture_list):
        line = measure_line(picture=picture)
        if line > strongest_allowed_line:
            fault_list.append(f"second {number / FPS:.2f}: a line crosses the picture, {line:.1f} steps strong")
        squares = average_squares(picture=picture)
        if first is None:
            first = picture
        else:
            step_list.append(float(np.mean(np.abs(picture - before))))
            square_step_list.append(float(np.mean(np.abs(squares - squares_before))))
        before, squares_before = picture, squares
    if len(step_list) < 2:
        return [*fault_list, "the loop holds no pictures"]
    usual, usual_square_step = float(np.median(step_list)), float(np.median(square_step_list))
    for number, (step, square_step) in enumerate(zip(step_list, square_step_list, strict=True), start=1):
        if step > max(usual * LARGEST_JUMP, 0.2) and square_step > usual_square_step * LARGEST_JUMP:
            fault_list.append(f"the picture jumps at second {number / FPS:.2f}: {step:.2f}, usual {usual:.2f}")
    seam = float(np.mean(np.abs(average_squares(picture=first) - average_squares(picture=before))))
    if seam > max(usual * LARGEST_JUMP, LARGEST_SEAM):
        fault_list.append(f"the picture jumps from the last picture to the first: {seam:.2f}, usual {usual:.2f}")

    return fault_list


def find_sky_faults(look: dict) -> list[str]:
    """Give me what is missing in the night sky of a look: with stars in it, a star or a cloud has to cross it once in the loop."""

    thing_list = look.get("travel", [])
    if "stars" in look and not thing_list:
        return ['nothing travels through the night sky: give the look a "travel", a star or a cloud that crosses the sky once in the loop']
    fault_list = []
    for thing in thing_list:
        if thing.get("kind") not in TRAVELLER_LIST:
            fault_list.append(f"what travels is a {' or a '.join(TRAVELLER_LIST)}, not {thing.get('kind')!r}")
            continue
        missing_list = [key for key in ("boxes", "from", "to", "size") if not thing.get(key)]
        if missing_list:
            fault_list.append(f"the {thing['kind']} that travels has no {', '.join(missing_list)}")
        elif math.dist(thing["from"], thing["to"]) < SHORTEST_WAY:
            fault_list.append(f"the {thing['kind']} hardly moves: its way is at least {SHORTEST_WAY} of the picture long")

    return fault_list


def read_pictures(loop_path: Path) -> object:
    """Give me the pictures of a video one after the other, in grey."""

    command = ["ffmpeg", "-v", "error", "-i", str(loop_path), "-vf", f"scale={SIZE[0]}:{SIZE[1]}", "-f", "rawvideo", "-pix_fmt", "gray", "-"]
    with subprocess.Popen(args=command, stdout=subprocess.PIPE) as reader:
        while len(data := reader.stdout.read(SIZE[0] * SIZE[1])) == SIZE[0] * SIZE[1]:
            yield np.frombuffer(data, dtype=np.uint8).reshape(SIZE[1], SIZE[0]).astype(np.float32)


def read_drawing(drawing_path: Path) -> np.ndarray:
    """Give me the still drawing of a look, in grey and as large as the loop."""

    with Image.open(drawing_path) as drawing:
        return np.asarray(drawing.convert("L").resize(SIZE), dtype=np.float32)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("loop", type=Path)
    parser.add_argument("--look", nargs=2, metavar=("LOOKS", "NAME"), help="the file of the looks and the name of this loop's look")
    options = parser.parse_args()
    drawing, fault_list = None, []
    if options.look:
        looks_path, name = Path(options.look[0]), options.look[1]
        look = json.loads(looks_path.read_text(encoding="utf-8"))[name]
        drawing = read_drawing(drawing_path=looks_path.parent / look["picture"])
        fault_list = find_sky_faults(look=look)
    fault_list += find_faults(picture_list=read_pictures(loop_path=options.loop), drawing=drawing)
    for fault in fault_list[:20]:
        print(fault)
    if fault_list:
        raise SystemExit(f"WRONG: {len(fault_list)} faults in {options.loop.name}")
    print(f"RIGHT: {options.loop.name}")


if __name__ == "__main__":
    main()
