"""The moves of a dance clip that can be looped are found, and none in which the picture's edge cuts the dancer."""

import math
import sys
from pathlib import Path

import numpy as np

from support import harness

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts" / "song-videos"))

import find_dance_loops

FRAMES_OF_A_SWING = 20


def _draw_swing(frame_count: int) -> tuple[np.ndarray, np.ndarray]:
    """Draw a dancer as a block that swings left and right and goes up and down once in FRAMES_OF_A_SWING frames."""

    mask_array = np.zeros((frame_count, 120, 80), dtype=np.float32)
    for number in range(frame_count):
        angle = 2 * math.pi * number / FRAMES_OF_A_SWING
        left, top = round(30 + 15 * math.sin(angle)), round(40 + 15 * math.cos(angle))
        mask_array[number, top:top + 50, left:left + 20] = 1

    return mask_array[..., None] * 200, mask_array


def _find(dancer_array: np.ndarray, cut_frames: list[int]) -> list[find_dance_loops.LoopRecord]:
    return find_dance_loops.find_loops(difference_array=find_dance_loops.measure_differences(dancer_array=dancer_array),
                                       cut_frames=cut_frames,
                                       shortest=8,
                                       longest=30,
                                       best=3)


def test_a_loop_lasts_as_long_as_the_swing_and_not_half_of_it():
    dancer_array, _ = _draw_swing(frame_count=60)
    length_list = [loop.last_frame - loop.first_frame for loop in _find(dancer_array=dancer_array, cut_frames=[])]
    harness.check("every loop is one whole swing", length_list == [FRAMES_OF_A_SWING] * 3, str(length_list))


def test_a_loop_says_how_many_of_its_frames_the_edge_cuts():
    dancer_array, _ = _draw_swing(frame_count=60)
    loop_list = _find(dancer_array=dancer_array, cut_frames=[25, 26])
    wanted_list = [sum(loop.first_frame <= frame < loop.last_frame for frame in (25, 26)) for loop in loop_list]
    harness.check("the cut frames inside each loop are counted", [loop.cut_count for loop in loop_list] == wanted_list, str(loop_list))


def test_the_seam_is_nothing_for_the_same_pose_and_whole_for_another_one():
    dancer_array, _ = _draw_swing(frame_count=60)
    difference_array = find_dance_loops.measure_differences(dancer_array=dancer_array)
    whole = find_dance_loops.find_loops(difference_array=difference_array, cut_frames=[], shortest=20, longest=20, best=1)[0]
    half = find_dance_loops.find_loops(difference_array=difference_array, cut_frames=[], shortest=10, longest=10, best=1)[0]
    harness.check("a whole swing closes", whole.seam < 0.01, str(whole))
    harness.check("half a swing jumps", half.seam > 0.6, str(half))


def test_a_shoe_that_leaves_the_picture_counts_as_cut():
    _, mask_array = _draw_swing(frame_count=3)
    mask_array[1, 70:75, -1] = 1
    cut_frames = find_dance_loops.find_cut_frames(mask_array=mask_array)
    harness.check("only the frame with the shoe at the edge is cut", cut_frames == [1], str(cut_frames))


def test_a_thin_arm_over_the_head_does_not_make_the_dancer_taller():
    mask_array = np.zeros((4, 120, 80), dtype=np.float32)
    mask_array[:, 30:108, 30:50] = 1
    mask_array[:, 10:30, 45:47] = 1
    tall = find_dance_loops.measure_height(mask_array=mask_array)
    harness.check("78 of 120 rows hold the body", abs(tall - 0.65) < 1e-6, str(tall))


def test_the_foot_is_the_share_of_the_picture_below_the_shoes():
    mask_array = np.zeros((4, 120, 80), dtype=np.float32)
    mask_array[:, 20:108, 30:50] = 1
    foot = find_dance_loops.measure_foot(mask_array=mask_array)
    harness.check("12 of 120 rows lie below the shoes", abs(foot - 0.1) < 1e-6, str(foot))
