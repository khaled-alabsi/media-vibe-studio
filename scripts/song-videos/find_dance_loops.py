"""Finds the moves of a dance clip that can be looped: where the dancer comes back to the pose she had before, moving the same way.

Usage: .venv/bin/python scripts/song-videos/find_dance_loops.py <folder> <clip id> [<clip id> ...] [--best 8] [--shortest 0.5] [--longest 2.6]
It reads <folder>/<id>.mp4 and the masks cut_out_dancer.sh made in <folder>/<id>-masks, and prints for each clip:
  foot      the share of the picture's height below the shoes, for the scene's `foot`
  tall      the share of the picture's height the upright dancer fills: clips of different sizes are made equal by it.
            Both stand behind each loop too: where they differ from the clip's own, the dancer came nearer or went away: the stage sets the shoes on the floor by
            itself (`feet` in the packed record), and a move in which `tall` differs needs its own `high`
  cut       the seconds in which the picture's edge cuts the dancer off; the stage lets a hand or a shoe fade out there, so a loop may hold a few
  loop      from second to second, and the jump at its seam: 0% is the same pose, 100% as far away as any other pose of the clip. In a fast dance 40% passes
            unseen; at 60% and more the legs or the head jump (looked at on three seams of a running dance)
  rest      the seconds in which the dancer moves least; a move played forward and then backward turns round there
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import NamedTuple

import cv2
import numpy as np

COMPARED_WIDTH = 144     # pixels: small enough to be fast, large enough to tell an arm from the body
EDGE_SHARE = 0.012       # of the picture's height must touch its left or right edge before the dancer counts as cut off
SAME_LOOP_FRAMES = 4     # two loops whose ends lie this close are one loop
REST_SHARE = 0.75        # of the clip's usual movement: a frame that moves less is a rest
OTHER_POSE_FRAMES = 12   # frames so far apart, half a second, show another pose
FEET_SECONDS = 0.5       # between two measurements of the shoes' height; the same in the visualizer's dancing-dancer.js


class LoopRecord(NamedTuple):
    """One move that ends in the pose it began with."""

    first_frame: int
    last_frame: int
    seam: float
    cut_count: int


def read_dancer(folder: Path, clip_id: str) -> tuple[np.ndarray, np.ndarray, float]:
    """Give me the clip's frames with only the dancer in them, her masks, and the frames a second."""

    clip = cv2.VideoCapture(str(folder / f"{clip_id}.mp4"))
    fps = clip.get(cv2.CAP_PROP_FPS)
    dancer_list, mask_list = [], []
    for mask_path in sorted((folder / f"{clip_id}-masks").glob("*.png")):
        is_read, frame = clip.read()
        if not is_read:
            break
        mask = cv2.imread(str(mask_path), cv2.IMREAD_GRAYSCALE)
        size = (COMPARED_WIDTH, round(COMPARED_WIDTH * frame.shape[0] / frame.shape[1]))
        small_mask = cv2.resize(src=mask, dsize=size, interpolation=cv2.INTER_AREA).astype(np.float32) / 255
        small_frame = cv2.resize(src=frame, dsize=size, interpolation=cv2.INTER_AREA).astype(np.float32)
        dancer_list.append(small_frame * small_mask[..., None])
        mask_list.append(small_mask)
    clip.release()
    if not dancer_list:
        raise SystemExit(f"STOPPED: no clip or no masks for {clip_id} in {folder}")

    return np.stack(dancer_list), np.stack(mask_list), fps


def measure_differences(dancer_array: np.ndarray) -> np.ndarray:
    """Give me how much every frame differs from every other one."""

    frame_count = len(dancer_array)
    difference_array = np.zeros((frame_count, frame_count), dtype=np.float32)
    for number in range(frame_count):
        difference_array[number] = np.abs(dancer_array - dancer_array[number]).mean(axis=(1, 2, 3))

    return difference_array


def find_cut_frames(mask_array: np.ndarray) -> list[int]:
    """Give me the frames in which the picture's left or right edge cuts the dancer off."""

    height = mask_array.shape[1]
    touch_array = np.maximum((mask_array[:, :, 0] > 0.5).sum(axis=1), (mask_array[:, :, -1] > 0.5).sum(axis=1))

    return [int(number) for number in np.flatnonzero(touch_array > EDGE_SHARE * height)]


def find_loops(difference_array: np.ndarray,
               cut_frames: list[int],
               shortest: int,
               longest: int,
               best: int) -> list[LoopRecord]:
    """Give me the best moves that end in the pose and the direction they began with, each with the number of its frames that the edge cuts."""

    frame_count = len(difference_array)
    other_pose = float(np.mean(difference_array[np.triu_indices(frame_count, OTHER_POSE_FRAMES)])) or 1.0
    candidate_list = []
    for first in range(1, frame_count - shortest - 1):
        for last in range(first + shortest, min(first + longest, frame_count - 2) + 1):
            # the frame before and the frame after must fit too: the same pose on the way up and on the way down is no loop
            seam = np.mean([difference_array[first + step, last + step] for step in (-1, 0, 1)]) / other_pose
            cut_count = sum(first <= frame < last for frame in cut_frames)
            candidate_list.append(LoopRecord(first_frame=first, last_frame=last, seam=float(seam), cut_count=cut_count))

    chosen_list: list[LoopRecord] = []
    for loop in sorted(candidate_list, key=lambda record: record.seam):
        is_new = all(abs(loop.first_frame - other.first_frame) > SAME_LOOP_FRAMES or abs(loop.last_frame - other.last_frame) > SAME_LOOP_FRAMES
                     for other in chosen_list)
        if is_new:
            chosen_list.append(loop)
        if len(chosen_list) == best:
            break

    return chosen_list


def find_rests(difference_array: np.ndarray) -> list[int]:
    """Give me the frames in which the dancer nearly stands still between two movements."""

    frame_count = len(difference_array)
    step_array = np.array([difference_array[i - 1, i + 1] for i in range(1, frame_count - 1)])
    limit = REST_SHARE * float(np.median(step_array))

    return [i + 1 for i in range(1, len(step_array) - 1)
            if step_array[i] <= limit and step_array[i] <= step_array[i - 1] and step_array[i] <= step_array[i + 1]]


def measure_foot(mask_array: np.ndarray) -> float:
    """Give me the share of the picture's height below the shoes, where they stand on the floor."""

    height = mask_array.shape[1]
    lowest_list = [int(np.flatnonzero((mask > 0.5).any(axis=1))[-1]) + 1 for mask in mask_array if (mask > 0.5).any()]

    return 1 - float(np.percentile(lowest_list, 75)) / height


def measure_feet(mask_array: np.ndarray, fps: float) -> list[float]:
    """Give me the share of the picture's height below the shoes at every `FEET_SECONDS` of the clip, since a dancer who steps to the camera stands lower in it."""

    # the second round each moment is measured together, so that a hop stays a hop
    reach = round(FEET_SECONDS * fps)
    middle_list = [round(number * FEET_SECONDS * fps) for number in range(int((len(mask_array) - 1) / fps / FEET_SECONDS) + 1)]

    return [measure_foot(mask_array=mask_array[max(0, middle - reach):middle + reach + 1]) for middle in middle_list]


def measure_height(mask_array: np.ndarray) -> float:
    """Give me the share of the picture's height the upright dancer fills, by which clips of different sizes are made equal."""

    height = mask_array.shape[1]
    # an arm over the head is much narrower than a head, so a row counts only where the body is at least so wide
    narrowest = 0.05 * mask_array.shape[2]
    row_list = [np.flatnonzero((mask > 0.5).sum(axis=1) >= narrowest) for mask in mask_array]
    tall_list = [int(rows[-1] - rows[0]) + 1 for rows in row_list if len(rows)]

    return float(np.percentile(tall_list, 75)) / height


def _describe_spans(frame_list: list[int], fps: float) -> str:
    """Write frames that follow each other as one span of seconds."""

    span_list: list[list[int]] = []
    for frame in frame_list:
        if span_list and frame == span_list[-1][1] + 1:
            span_list[-1][1] = frame
        else:
            span_list.append([frame, frame])

    return ", ".join(f"{first / fps:.2f}-{last / fps:.2f}" for first, last in span_list) or "none"


def describe_clip(folder: Path,
                  clip_id: str,
                  best: int,
                  shortest: float,
                  longest: float) -> str:
    """Tell me in a few lines which moves of a clip can be looped."""

    dancer_array, mask_array, fps = read_dancer(folder=folder, clip_id=clip_id)
    difference_array = measure_differences(dancer_array=dancer_array)
    cut_frames = find_cut_frames(mask_array=mask_array)
    loop_list = find_loops(difference_array=difference_array,
                           cut_frames=cut_frames,
                           shortest=round(shortest * fps),
                           longest=round(longest * fps),
                           best=best)
    line_list = [f"{clip_id}: {len(dancer_array)} frames, foot {measure_foot(mask_array=mask_array):.3f}, tall {measure_height(mask_array=mask_array):.3f}",
                 f"  cut   {_describe_spans(frame_list=cut_frames, fps=fps)}"]
    line_list += [f"  loop  {loop.first_frame / fps:.2f} to {loop.last_frame / fps:.2f} ({(loop.last_frame - loop.first_frame) / fps:.2f} s), "
                  f"seam {loop.seam:.0%}, {loop.cut_count} frames cut, "
                  f"foot {measure_foot(mask_array=mask_array[loop.first_frame:loop.last_frame]):.3f}, "
                  f"tall {measure_height(mask_array=mask_array[loop.first_frame:loop.last_frame]):.3f}"
                  for loop in loop_list]
    rest_text = ", ".join(f"{frame / fps:.2f}" for frame in find_rests(difference_array=difference_array)) or "none"
    line_list.append(f"  rest  {rest_text}")

    return "\n".join(line_list)


def main() -> None:
    """Describe every clip named on the command line."""

    parser = argparse.ArgumentParser(description="Find the moves of a dance clip that can be looped")
    parser.add_argument("folder", type=Path)
    parser.add_argument("clip_ids", nargs="+")
    parser.add_argument("--best", type=int, default=8)
    parser.add_argument("--shortest", type=float, default=0.5)
    parser.add_argument("--longest", type=float, default=2.6)
    given = parser.parse_args()
    for clip_id in given.clip_ids:
        print(describe_clip(folder=given.folder,
                            clip_id=clip_id,
                            best=given.best,
                            shortest=given.shortest,
                            longest=given.longest),
              flush=True)


if __name__ == "__main__":
    main()
