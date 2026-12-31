"""Finds where the dancer's hands are in a dance clip, so that a scene can let sparks trail behind them.

Usage: .venv/bin/python scripts/song-videos/find_dance_hands.py <folder> <clip id> [<clip id> ...] [--into <kit file>]
It reads the masks cut_out_dancer.sh made in <folder>/<id>-masks, and prints one line for each clip, ready for a scene's HAND_DICT:
  "<id>": [[left x, left y, right x, right y], ...],
eight entries a second, whatever the clip's own frames a second are. A hand is the outermost point of the upper body on its side, or the highest one when both arms are up.
All four numbers are shares of the picture, x from its left edge and y from its lower edge. A hand that hangs close to her body stands as null, null: no sparks come from it.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import cv2
import numpy as np

POINTS_PER_SECOND = 8    # what the scene reads; a clip shows 24 frames a second, or 48 after add_between_frames.sh
UPPER_BODY = 0.45      # share of the dancer's height, from the top: below it a wide skirt reaches farther out than a hand
SHOULDER_PLACE = 0.2     # share of the dancer's height, from the top
UP_WEIGHT, DOWN_WEIGHT = 0.8, 0.3 # how much a way up or down counts beside a way out to the side
HAIR_REACH = 0.10       # share of the dancer's height: a point over the shoulders and so close to her middle is her hair, no hand
HAND_ROWS = 0.02        # share of the picture over which the outermost points are averaged
MASK_LIMIT = 127         # a pixel above it belongs to the dancer
KIT_HEAD = """// Written by media-vibe-studio's scripts/song-videos/find_dance_hands.py: where the dancer's hands are in each filmed dance, for sparks that trail behind them.
// Eight times a second of a clip the outermost point of the outline on the left and on the right, [left x, left y, right x, right y],
// in shares of the clip's frame, x from its left edge and y from its lower edge
export const HAND_DICT = {"""


def find_hands(mask: np.ndarray) -> list[float | None] | None:
    """Give me the left and the right hand in one mask, two times None for a hand that hangs close to her body, or None when nobody is in it."""

    height, width = mask.shape
    row_array, column_array = np.nonzero(mask > MASK_LIMIT)
    if not len(row_array):
        return None
    top, bottom = int(row_array.min()), int(row_array.max())
    is_upper = row_array <= top + UPPER_BODY * (bottom - top)
    row_array, column_array = row_array[is_upper], column_array[is_upper]
    middle = float(np.median(column_array))

    hand_list = []
    for side in (-1, 1):
        is_side = (column_array - middle) * side >= 0
        side_rows, side_columns = row_array[is_side], column_array[is_side]
        # how far a point is from the shoulders; up and down count less than out, or the head and the hips would reach farther than a hand
        rise_array = side_rows - (top + SHOULDER_PLACE * (bottom - top))
        reach_array = np.hypot(side_columns - middle, np.where(rise_array < 0, UP_WEIGHT, DOWN_WEIGHT) * rise_array)
        is_hand = reach_array >= reach_array.max() - HAND_ROWS * height
        hand_row, hand_column = float(side_rows[is_hand].mean()), float(side_columns[is_hand].mean())
        is_over_shoulders = hand_row < top + SHOULDER_PLACE * (bottom - top)
        if is_over_shoulders and abs(hand_column - middle) < HAIR_REACH * (bottom - top):
            hand_list += [None, None]
        else:
            hand_list += [round(hand_column / width, 3), round(1 - hand_row / height, 3)]

    return hand_list


def read_fps(clip_path: Path) -> float:
    """Give me how many frames the clip shows a second."""

    fps = cv2.VideoCapture(str(clip_path)).get(cv2.CAP_PROP_FPS)
    if not fps:
        raise SystemExit(f"STOPPED: {clip_path} is no clip")

    return fps


def follow_hands(folder: Path, clip_id: str) -> list[list[float | None]]:
    """Give me both hands eight times a second of a clip; a frame without a dancer keeps the hands of the one before."""

    frame_step = round(read_fps(clip_path=folder / f"{clip_id}.mp4") / POINTS_PER_SECOND)
    mask_path_list = sorted((folder / f"{clip_id}-masks").glob("*.png"))[::frame_step]
    if not mask_path_list:
        raise SystemExit(f"STOPPED: no masks for {clip_id} in {folder}; cut_out_dancer.sh makes them")
    track_list: list[list[float | None]] = []
    for mask_path in mask_path_list:
        hands = find_hands(mask=cv2.imread(str(mask_path), cv2.IMREAD_GRAYSCALE))
        if hands is None and not track_list:
            raise SystemExit(f"STOPPED: nobody is in {mask_path}")
        track_list.append(hands if hands is not None else track_list[-1])

    return track_list


def main() -> None:
    """Print the hands of every named clip."""

    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("folder", type=Path)
    parser.add_argument("clip_id_list", nargs="+", metavar="clip_id")
    parser.add_argument("--into", type=Path, help="the scene's kit file, kit/<effect>-hands.js: it is written new, with these clips and no other")
    options = parser.parse_args()
    line_list = []
    for clip_id in options.clip_id_list:
        track_list = follow_hands(folder=options.folder.expanduser(), clip_id=clip_id)
        line_list.append(f'  "{clip_id}": {json.dumps(track_list)},')
    if options.into is None:
        print("\n".join(line_list))
        return
    options.into.expanduser().write_text("\n".join([KIT_HEAD, *line_list, "};"]) + "\n", encoding="utf-8")
    print(f"WRITTEN {options.into}: {', '.join(options.clip_id_list)}")


if __name__ == "__main__":
    main()
