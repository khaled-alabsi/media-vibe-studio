"""A mark the video model drew on somebody's clothes is painted out while the camera moves, and a hand beside it stays."""

import sys
from pathlib import Path

import numpy as np

from support import harness

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts" / "song-videos"))

import pack_moving_scenes

CLOTH, MARK, HAND = 40, 220, 200
PATH = [[0.0, 0.25, 0.5], [1.0, 0.75, 0.5]]  # the mark goes from a quarter of the frame to three quarters in a second


def _draw_frame(mark_middle: int) -> np.ndarray:
    """Give me dark cloth with a small bright mark at the given column, and a hand at the frame's upper edge."""

    frame = np.full((200, 400, 3), CLOTH, dtype=np.uint8)
    frame[96:104, mark_middle - 6:mark_middle + 6] = MARK
    frame[0:40, 180:220] = HAND

    return frame


def test_a_mark_that_moves_with_the_camera_is_painted_out_in_every_frame():
    frame_list = [_draw_frame(mark_middle=100), _draw_frame(mark_middle=200), _draw_frame(mark_middle=300)]
    cleaned = pack_moving_scenes.clean_moving_mark(frame_list=frame_list, fps=2.0, path=PATH, size=[0.1, 0.16])
    for number, frame in enumerate(cleaned):
        harness.check(f"frame {number} holds no mark", frame[90:110].max() < CLOTH + 10)
        harness.check(f"the hand in frame {number} is as it was filmed", np.array_equal(frame[0:40], frame_list[number][0:40]))


def test_frames_before_and_after_the_path_stay_as_they_are():
    frame_list = [_draw_frame(mark_middle=100), _draw_frame(mark_middle=200), _draw_frame(mark_middle=300)]
    cleaned = pack_moving_scenes.clean_moving_mark(frame_list=frame_list, fps=2.0, path=[[0.4, 0.5, 0.5], [0.6, 0.5, 0.5]], size=[0.1, 0.16])
    harness.check("the frame before the path is untouched", np.array_equal(cleaned[0], frame_list[0]))
    harness.check("the frame on the path is cleaned", cleaned[1][90:110].max() < CLOTH + 10)
    harness.check("the frame after the path is untouched", np.array_equal(cleaned[2], frame_list[2]))
