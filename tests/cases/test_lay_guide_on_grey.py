"""A guide clip shows one dancer whole on plain grey: the neighbours are gone, a dance that wanders stays in the middle, a jump stays a jump."""

import sys
from pathlib import Path

import numpy as np

from support import harness

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts" / "song-videos"))

import lay_guide_on_grey


def _draw_mask(person_list: list[tuple[int, int]]) -> np.ndarray:
    """Give me a mask of 200 x 400 with one upright person for each column and width."""

    mask = np.zeros((200, 400), dtype=np.uint8)
    for column, width in person_list:
        mask[40:180, column:column + width] = 255

    return mask


def test_only_the_largest_person_stays():
    kept = lay_guide_on_grey.keep_one_dancer(mask=_draw_mask(person_list=[(20, 10), (180, 40)]), keep_from=0.0, keep_to=1.0)
    harness.check("the smaller neighbour is gone", kept[:, :100].max() == 0)
    harness.check("the dancer is whole", int((kept > 0).sum()) == 140 * 40)


def test_a_larger_neighbour_beyond_the_share_is_left_out():
    kept = lay_guide_on_grey.keep_one_dancer(mask=_draw_mask(person_list=[(180, 40), (320, 80)]), keep_from=0.0, keep_to=0.75)
    harness.check("the neighbour beyond three quarters of the width is gone", kept[:, 300:].max() == 0)
    harness.check("the dancer is whole", int((kept > 0).sum()) == 140 * 40)


def test_an_empty_frame_holds_nobody():
    kept = lay_guide_on_grey.keep_one_dancer(mask=np.zeros((200, 400), dtype=np.uint8), keep_from=0.0, keep_to=1.0)
    harness.check("nobody is found", lay_guide_on_grey.find_dancer(mask=kept) is None)


def test_the_picture_follows_a_slow_walk_and_not_a_quick_move():
    still = [100.0] * 40 + [160.0, 100.0] + [100.0] * 40
    smoothed = lay_guide_on_grey.smooth_middles(middle_list=still)
    harness.check("as many places as frames", len(smoothed) == len(still))
    harness.check("one quick move hardly moves the picture", abs(smoothed - 100).max() < 3)
    walked = lay_guide_on_grey.smooth_middles(middle_list=[float(number) for number in range(100)])
    harness.check("a walk is followed", abs(walked[50] - 50) < 0.01)


def test_the_dancer_stands_in_the_middle_on_grey_and_a_jump_lifts_the_shoes():
    frame = np.full((200, 400, 3), 30, dtype=np.uint8)
    standing = lay_guide_on_grey.lay_on_grey(frame=frame, mask=_draw_mask(person_list=[(280, 40)]), scale=5.0, middle=300.0, ground=180.0, foot=0.93)
    width, height = lay_guide_on_grey.GUIDE_SIZE
    harness.check("the guide has the size the video model reads", standing.shape == (height, width, 3))
    harness.check("the dancer is in the middle", standing[int(height * 0.6), width // 2].max() < 40)
    harness.check("the place is plain grey", standing[int(height * 0.6), 20].tolist() == [lay_guide_on_grey.GREY] * 3)
    lowest_row = int(np.nonzero(standing[:, width // 2, 0] < 100)[0].max())
    harness.check("the shoes stand on the ground line", abs(lowest_row - height * 0.93) < 8)
    jumping_mask = np.roll(_draw_mask(person_list=[(280, 40)]), shift=-20, axis=0)
    jumping = lay_guide_on_grey.lay_on_grey(frame=frame, mask=jumping_mask, scale=5.0, middle=300.0, ground=180.0, foot=0.93)
    harness.check("a jump of 20 rows lifts the shoes by 100", abs(int(np.nonzero(jumping[:, width // 2, 0] < 100)[0].max()) - (lowest_row - 100)) < 4)
