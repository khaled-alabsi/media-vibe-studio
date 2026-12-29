"""Every lamp of a place drawn dark and lit is found once: no glint, no mirror image beside it."""

import sys
from pathlib import Path

import cv2
import numpy as np

from support import harness

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts" / "song-videos"))

import find_lamps


def _draw_place(lamp_list: list[tuple[int, int, int]]) -> np.ndarray:
    """Give me a dark picture of 800 x 400 with a bright disc for each column, row and radius."""

    picture = np.full((400, 800, 3), 30, dtype=np.uint8)
    for column, row, radius in lamp_list:
        cv2.circle(picture, (column, row), radius, (240, 240, 240), -1)

    return picture


def test_each_lamp_is_found_with_its_place_from_below():
    lamp_list = find_lamps.find_lamps(dark=_draw_place(lamp_list=[]), lit=_draw_place(lamp_list=[(200, 300, 12), (600, 100, 6)]))
    harness.check("two lamps", len(lamp_list) == 2, str(lamp_list))
    harness.check("the lower one comes first", abs(lamp_list[0].x - 0.25) < 0.01 and abs(lamp_list[0].y - 0.25) < 0.01, str(lamp_list[0]))
    harness.check("its size is known", abs(lamp_list[0].half_wide - 12 / 800) < 0.002 and abs(lamp_list[0].half_high - 12 / 400) < 0.003, str(lamp_list[0]))


def test_a_lamp_that_burns_in_both_pictures_is_none():
    lamp_list = find_lamps.find_lamps(dark=_draw_place(lamp_list=[(200, 300, 12)]), lit=_draw_place(lamp_list=[(200, 300, 12)]))
    harness.check("nothing changes its light", lamp_list == [], str(lamp_list))


def test_glints_and_mirror_images_are_left_out():
    lit = _draw_place(lamp_list=[(200, 300, 12), (200, 318, 4), (500, 300, 1)])
    lamp_list = find_lamps.find_lamps(dark=_draw_place(lamp_list=[]), lit=lit)
    harness.check("only the lamp stays", len(lamp_list) == 1 and abs(lamp_list[0].y - 0.25) < 0.01, str(lamp_list))


def test_two_lamps_of_one_size_side_by_side_both_stay():
    lamp_list = find_lamps.find_lamps(dark=_draw_place(lamp_list=[]), lit=_draw_place(lamp_list=[(200, 300, 10), (224, 300, 10)]))
    harness.check("both are found", len(lamp_list) == 2, str(lamp_list))
