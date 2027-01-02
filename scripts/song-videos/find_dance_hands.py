"""Finds where the dancer's hands are in a dance clip, so that a scene can let sparks trail behind them.

Usage: .venv/bin/python scripts/song-videos/find_dance_hands.py <folder> <clip id> [<clip id> ...] [--into <kit file>]
It reads the masks cut_out_dancer.sh made in <folder>/<id>-masks, and prints one line for each clip, ready for a scene's HAND_DICT:
  "<id>": [[left x, left y, right x, right y], ...],
eight entries a second, whatever the clip's own frames a second are. A hand is the bare skin outside of her face, read from the clip beside the masks.
All four numbers are shares of the picture, x from its left edge and y from its lower edge. A hand nobody sees stands as null, null: no sparks come from it.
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
SMALLEST_HAND = 0.02     # share of the dancer's height: a smaller bare place is a fold of the cloth
LOWEST_HAND = 0.62       # share of the dancer's height, from the top: lower down are her legs and feet
HAND_LENGTH = 0.12       # share of the dancer's height, from the wrist to the finger tips
HEAD_LENGTH = 0.15       # share of the dancer's height: pieces of hair so close together are one head
THROAT_REACH = 0.12      # share of the dancer's height: bare skin so close to the lower end of her hair is her throat
HAIR_GAP = 0.06        # share of the dancer's height: hair on both sides of a face so wide is one head
HEAD_EDGE, NECK_LENGTH = 0.05, 0.10 # shares of the dancer's height: how far beside and below her hair the bare skin is still her face and neck
SHORTEST_WAY = 4         # points, half a second: a hand is seen at least so long
WIDEST_WAY = 0.14        # share of the picture between two points: no hand is faster
KIT_HEAD = """// Written by media-vibe-studio's scripts/song-videos/find_dance_hands.py: where the dancer's hands are in each filmed dance, for sparks that trail behind them.
// Eight times a second of a clip where her left and her right hand end, [left x, left y, right x, right y], null for a hand nobody sees,
// in shares of the clip's frame, x from its left edge and y from its lower edge
export const HAND_DICT = {"""


def find_places(is_part: np.ndarray, tall: int) -> list[tuple[np.ndarray, np.ndarray]]:
    """Give me the rows and columns of each connected place that is at least as large as a small hand, the largest first."""

    piece = max(3, round(SMALLEST_HAND * tall / 3))
    part = cv2.morphologyEx(is_part.astype(np.uint8), cv2.MORPH_OPEN, np.ones((piece, piece), np.uint8))
    count, label_array, stat_array, _ = cv2.connectedComponentsWithStats(part)
    number_list = [number for number in range(1, count) if stat_array[number, cv2.CC_STAT_AREA] >= (SMALLEST_HAND * tall) ** 2]
    number_list.sort(key=lambda number: -stat_array[number, cv2.CC_STAT_AREA])

    return [np.nonzero(label_array == number) for number in number_list]


def find_bare_hands(mask: np.ndarray, picture: np.ndarray, top: int, bottom: int) -> list[float | None]:
    """Give me both hands as the bare skin outside of the head, the left one first, two times None for a hand nobody sees."""

    height, width = mask.shape
    tall = bottom - top
    hue, saturation, value = cv2.split(cv2.cvtColor(picture, cv2.COLOR_BGR2HSV))
    is_dancer = cv2.erode((mask > MASK_LIMIT).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    is_pale = is_dancer & (value > 110) & (saturation > 30) & (saturation < 130)
    is_skin = is_pale & ((hue < 14) | (hue > 172))
    is_cloth = cv2.morphologyEx((is_dancer & ~is_pale).astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)) > 0
    middle = float(np.median(np.nonzero(mask > MASK_LIMIT)[1]))

    # 1. Take her head out: her pale hair, or with dark hair the largest bare place over her middle, and the neck below it
    gap = max(3, round(HAIR_GAP * tall))
    hair = cv2.morphologyEx((is_pale & (hue >= 14) & (hue < 32)).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((gap, gap), np.uint8))
    head_list = find_places(is_part=hair, tall=tall)
    if not head_list:
        head_list = [(rows, columns) for rows, columns in find_places(is_part=is_skin, tall=tall)
                     if rows.mean() < top + 0.5 * tall and abs(columns.mean() - middle) < HAIR_REACH * tall]
    if head_list:
        first_rows, first_columns = head_list[0]
        near_list = [(rows, columns) for rows, columns in head_list
                     if np.hypot(rows.mean() - first_rows.mean(), columns.mean() - first_columns.mean()) < HEAD_LENGTH * tall]
        rows, columns = np.concatenate([rows for rows, _ in near_list]), np.concatenate([columns for _, columns in near_list])
        beside, below = round(HEAD_EDGE * tall), round(NECK_LENGTH * tall)
        is_skin[rows.min():rows.max() + below, max(0, columns.min() - beside):columns.max() + beside] = False
        crown_row, head_row, head_column, throat_row = rows.min(), rows.mean(), columns.mean(), rows.max()

    # 2. A hand ends where a bare place is furthest from the cloth: with a bent arm her elbow lies further out than her fingers
    lowest = top + LOWEST_HAND * tall if bottom < 0.98 * height else height          # the legs and feet of a dancer who is seen whole lie below it
    cloth_far_array = cv2.distanceTransform(1 - is_cloth.astype(np.uint8), cv2.DIST_L2, 5)
    end_list = []
    for rows, columns in find_places(is_part=is_skin, tall=tall):
        if rows.mean() > lowest:
            continue
        end_array = cloth_far_array[rows, columns]
        is_end = end_array >= end_array.max() - HAND_ROWS * height / 2
        column, row = float(columns[is_end].mean()), float(rows[is_end].mean())
        if head_list and rows.mean() >= crown_row:
            is_face = np.hypot(columns.mean() - head_column, rows.mean() - head_row) < HEAD_LENGTH * tall
            is_throat = np.hypot(column - head_column, row - throat_row) < THROAT_REACH * tall
            if is_face or is_throat:
                continue
        end_list.append((float(np.hypot(columns - middle, rows - (top + SHOULDER_PLACE * tall)).max()), column, row))

    # 3. Her first hand reaches furthest, the second furthest on her other side; both stand on one side only when that one is empty,
    # and there a place less than a hand away from the first is a finger of the same hand
    end_list.sort(reverse=True)
    point_list: list[tuple[float, float] | None] = [(column, row) for _, column, row in end_list[:1]]
    if point_list:
        first_column, first_row = point_list[0]
        other_side_list = [(column, row) for _, column, row in end_list if (column - middle) * (first_column - middle) < 0]
        same_side_list = [(column, row) for _, column, row in end_list if np.hypot(column - first_column, row - first_row) > HAND_LENGTH * tall]
        point_list += (other_side_list or same_side_list)[:1]
    point_list.sort()
    if len(point_list) == 1:
        point_list = [point_list[0], None] if point_list[0][0] < middle else [None, point_list[0]]
    hand_list: list[float | None] = []
    for point in point_list or [None, None]:
        hand_list += [None, None] if point is None else [round(point[0] / width, 3), round(1 - point[1] / height, 3)]

    return hand_list


def find_hands(mask: np.ndarray, picture: np.ndarray | None = None) -> list[float | None] | None:
    """Give me the left and the right hand in one mask, two times None for a hand that hangs close to her body, or None when nobody is in it.

    With the filmed `picture` the hands are her bare skin, without it the outermost points of her outline.
    """

    height, width = mask.shape
    row_array, column_array = np.nonzero(mask > MASK_LIMIT)
    if not len(row_array):
        return None
    top, bottom = int(row_array.min()), int(row_array.max())
    if picture is not None:
        return find_bare_hands(mask=mask, picture=picture, top=top, bottom=bottom)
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


def forget_short_ways(track_list: list[list[float | None]]) -> list[list[float | None]]:
    """Give me the track with every way of a hand taken out that lasts less than half a second: it is a place that was taken for a hand for a moment."""

    clean_list = [list(hands) for hands in track_list]
    for side in (0, 2):
        start = 0
        for number in range(1, len(track_list) + 1):
            here, last = track_list[number][side:side + 2] if number < len(track_list) else [None, None], track_list[number - 1][side:side + 2]
            is_same_way = None not in (*here, *last) and np.hypot(here[0] - last[0], here[1] - last[1]) < WIDEST_WAY
            if is_same_way:
                continue
            if number - start < SHORTEST_WAY and number - start < len(track_list):
                for place in range(start, number):
                    clean_list[place][side:side + 2] = [None, None]
            start = number

    return clean_list


def follow_hands(folder: Path, clip_id: str) -> list[list[float | None]]:
    """Give me both hands eight times a second of a clip; a frame without a dancer keeps the hands of the one before."""

    clip = cv2.VideoCapture(str(folder / f"{clip_id}.mp4"))
    frame_step = round(read_fps(clip_path=folder / f"{clip_id}.mp4") / POINTS_PER_SECOND)
    mask_path_list = sorted((folder / f"{clip_id}-masks").glob("*.png"))[::frame_step]
    if not mask_path_list:
        raise SystemExit(f"STOPPED: no masks for {clip_id} in {folder}; cut_out_dancer.sh makes them")
    track_list: list[list[float | None]] = []
    for number, mask_path in enumerate(mask_path_list):
        mask = cv2.imread(str(mask_path), cv2.IMREAD_GRAYSCALE)
        clip.set(cv2.CAP_PROP_POS_FRAMES, number * frame_step)
        is_read, picture = clip.read()
        hands = find_hands(mask=mask, picture=cv2.resize(picture, (mask.shape[1], mask.shape[0])) if is_read else None)
        if hands is None and not track_list:
            raise SystemExit(f"STOPPED: nobody is in {mask_path}")
        track_list.append(hands if hands is not None else track_list[-1])

    return forget_short_ways(track_list=track_list)


def read_kit_lines(kit_path: Path) -> dict[str, str]:
    """Give me the line of each dance that a scene's file holds already, by the dance's name."""

    line_list = kit_path.read_text(encoding="utf-8").splitlines()

    return {line.split('"')[1]: line for line in line_list if line.startswith('  "')}


def main() -> None:
    """Print the hands of every named clip, or add them to the scene's file."""

    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("folder", type=Path)
    parser.add_argument("clip_id_list", nargs="+", metavar="clip_id")
    parser.add_argument("--into", type=Path, help="the scene's kit file, kit/<effect>-hands.js: these clips join the ones in it")
    options = parser.parse_args()
    line_dict = {}
    for clip_id in options.clip_id_list:
        track_list = follow_hands(folder=options.folder.expanduser(), clip_id=clip_id)
        line_dict[clip_id] = f'  "{clip_id}": {json.dumps(track_list)},'
    if options.into is None:
        print("\n".join(line_dict.values()))
        return
    kit_path = options.into.expanduser()
    kept_line_dict = read_kit_lines(kit_path=kit_path) if kit_path.exists() else {}
    kit_line_list = [KIT_HEAD, *(kept_line_dict | line_dict).values(), "};"]
    kit_path.write_text("\n".join(kit_line_list) + "\n", encoding="utf-8")
    print(f"WRITTEN {options.into}: {', '.join(options.clip_id_list)}")


if __name__ == "__main__":
    main()
