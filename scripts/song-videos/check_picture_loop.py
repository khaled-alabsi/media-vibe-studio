"""Checks a loop of draw_picture_loop.mjs before hours are made of it: no picture holds a line across its whole width or height, none jumps, and the last one
flows into the first.

Usage, from the program folder:
  .venv/bin/python scripts/song-videos/check_picture_loop.py <loop.mp4>
It reads every picture and ends with RIGHT, or names each fault with its second.
"""

import argparse
import subprocess
from pathlib import Path

import numpy as np

SIZE = (1920, 1080)
FPS = 30
STRONGEST_LINE = 2.0                                     # brightness steps of 255 between a line and its neighbours, over the whole width
LARGEST_JUMP = 2.5                                       # times the usual difference between two pictures
SQUARE = 8                                               # points to a side; the encoding gives the first picture alone its fine grain, which a square's average leaves out
LARGEST_SEAM = 0.5                                       # steps of 255 between the squares of the last picture and the first; right loops measured 0.22 to 0.32


def measure_line(picture: np.ndarray) -> float:
    """Give me how much the clearest straight line across the whole picture differs from the lines beside it."""

    strength_list = []
    for turned in (picture, picture.T):
        difference = turned[1:-1] - (turned[:-2] + turned[2:]) / 2
        strength_list.append(float(np.max(np.abs(np.median(difference, axis=1)))))

    return max(strength_list)


def average_squares(picture: np.ndarray) -> np.ndarray:
    """Give me the picture as small squares, each averaged to one value."""

    rows, columns = picture.shape[0] // SQUARE, picture.shape[1] // SQUARE

    return picture[:rows * SQUARE, :columns * SQUARE].reshape(rows, SQUARE, columns, SQUARE).mean(axis=(1, 3))


def find_faults(picture_list: list[np.ndarray] | object) -> list[str]:
    """Give me each fault of the pictures of a loop, in words."""

    fault_list, step_list = [], []
    first = before = None
    for number, picture in enumerate(picture_list):
        line = measure_line(picture=picture)
        if line > STRONGEST_LINE:
            fault_list.append(f"second {number / FPS:.2f}: a line crosses the picture, {line:.1f} steps strong")
        if first is None:
            first = picture
        else:
            step_list.append(float(np.mean(np.abs(picture - before))))
        before = picture
    if len(step_list) < 2:
        return [*fault_list, "the loop holds no pictures"]
    usual = float(np.median(step_list))
    for number, step in enumerate(step_list, start=1):
        if step > max(usual * LARGEST_JUMP, 0.2):
            fault_list.append(f"the picture jumps at second {number / FPS:.2f}: {step:.2f}, usual {usual:.2f}")
    seam = float(np.mean(np.abs(average_squares(picture=first) - average_squares(picture=before))))
    if seam > max(usual * LARGEST_JUMP, LARGEST_SEAM):
        fault_list.append(f"the picture jumps from the last picture to the first: {seam:.2f}, usual {usual:.2f}")

    return fault_list


def read_pictures(loop_path: Path) -> object:
    """Give me the pictures of a video one after the other, in grey."""

    command = ["ffmpeg", "-v", "error", "-i", str(loop_path), "-vf", f"scale={SIZE[0]}:{SIZE[1]}", "-f", "rawvideo", "-pix_fmt", "gray", "-"]
    with subprocess.Popen(args=command, stdout=subprocess.PIPE) as reader:
        while len(data := reader.stdout.read(SIZE[0] * SIZE[1])) == SIZE[0] * SIZE[1]:
            yield np.frombuffer(data, dtype=np.uint8).reshape(SIZE[1], SIZE[0]).astype(np.float32)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("loop", type=Path)
    options = parser.parse_args()
    fault_list = find_faults(picture_list=read_pictures(loop_path=options.loop))
    for fault in fault_list[:20]:
        print(fault)
    if fault_list:
        raise SystemExit(f"WRONG: {len(fault_list)} faults in {options.loop.name}")
    print(f"RIGHT: {options.loop.name}")


if __name__ == "__main__":
    main()
