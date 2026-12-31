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


def _fit(left_reach: int, right_reach: int, scale: float) -> tuple[float, float, float]:
    """Fit two frames, one with an arm to each side; give back the size and where the outermost hands land in the guide."""

    box_list = [lay_guide_on_grey.DancerBox(middle=300.0, top=0, bottom=100, left=300 - left_reach, right=320),
                lay_guide_on_grey.DancerBox(middle=300.0, top=0, bottom=100, left=280, right=300 + right_reach)]
    middle_array, chosen_scale = lay_guide_on_grey.fit_widest_pose(box_list=box_list, middle_array=np.array([300.0, 300.0]), scale=scale)
    centre = lay_guide_on_grey.GUIDE_SIZE[0] / 2

    return chosen_scale, centre + chosen_scale * (300 - left_reach - middle_array[0]), centre + chosen_scale * (300 + right_reach - middle_array[1])


def test_a_hand_that_reaches_too_far_makes_the_dancer_smaller_defect():
    # the picture's edge cut the arms off in up to 50 frames of a guide, and the filmed dancer lost them too
    # the widest pose now sets the size of the dancer
    width, margin = lay_guide_on_grey.GUIDE_SIZE[0], lay_guide_on_grey.SIDE_MARGIN * lay_guide_on_grey.GUIDE_SIZE[0]
    scale, left_hand, right_hand = _fit(left_reach=150, right_reach=150, scale=3.0)
    harness.check("the dancer is smaller", scale < 3.0, str(scale))
    harness.check("both hands are in the picture", left_hand >= margin - 0.01 and right_hand <= width - margin + 0.01, f"{left_hand} {right_hand}")


def test_a_long_reach_to_one_side_moves_the_dancer_and_keeps_the_size():
    width, margin = lay_guide_on_grey.GUIDE_SIZE[0], lay_guide_on_grey.SIDE_MARGIN * lay_guide_on_grey.GUIDE_SIZE[0]
    scale, left_hand, right_hand = _fit(left_reach=60, right_reach=110, scale=3.0)
    harness.check("the size stays", scale == 3.0, str(scale))
    harness.check("both hands are in the picture", left_hand >= margin - 0.01 and right_hand <= width - margin + 0.01, f"{left_hand} {right_hand}")


def test_a_dancer_who_comes_nearer_keeps_one_size():
    mask_list = []
    for frame in range(50):
        mask = np.zeros((400, 400), dtype=np.uint8)
        mask[380 - 100 - 4 * frame:380, 190 - frame // 5:210 + frame // 5] = 255
        mask_list.append(mask)
    growth_array = lay_guide_on_grey.find_growth(mask_list=mask_list)
    box_list = [lay_guide_on_grey.grow_box(box=lay_guide_on_grey.find_dancer(mask=mask), middle=200.0, growth=growth) for mask, growth in zip(mask_list, growth_array)]
    harness.check("the last and largest frame stays as it is", abs(growth_array[-1] - 1) < 0.03, str(growth_array[-1]))
    harness.check("the first and smallest one grows", growth_array[0] > 1.8, str(growth_array[0]))
    harness.check("the shoes stay where they were", {box.bottom for box in box_list} == {379})


def test_a_clip_that_ends_at_the_hips_reaches_the_lower_edge_defect():
    # a near view was laid into the tall picture so small that a half body hung in the middle of the grey
    frame = np.full((200, 400, 3), 30, dtype=np.uint8)
    mask = np.zeros((200, 400), dtype=np.uint8)
    mask[40:, 280:320] = 255
    size = lay_guide_on_grey.WAIST_SIZE
    near = lay_guide_on_grey.lay_on_grey(frame=frame, mask=mask, scale=3.0, middle=300.0, ground=199.0, foot=lay_guide_on_grey.WAIST_FOOT, size=size)
    harness.check("the picture is a square", near.shape == (size[1], size[0], 3))
    harness.check("the dancer goes on to the lower edge", near[-1, size[0] // 2].max() < 60, str(near[-1, size[0] // 2]))


def test_black_clothes_become_light_for_a_dancer_in_white_defect():
    # a dancer in a white dress came back in the black dress of the guide's dancer
    # the guide can now show dark clothes light, their folds kept, on a darker wall
    frame = np.full((200, 400, 3), 30, dtype=np.uint8)
    frame[:, 300:] = 60
    light = lay_guide_on_grey.lay_on_grey(frame=frame, mask=_draw_mask(person_list=[(280, 40)]), scale=5.0, middle=300.0, ground=180.0, foot=0.93, is_light=True)
    width, height = lay_guide_on_grey.GUIDE_SIZE
    row, wall = int(height * 0.6), lay_guide_on_grey.DARK_GREY
    dark_fold, light_fold = int(light[row, width // 2 - 60, 0]), int(light[row, width // 2 + 60, 0])
    harness.check("the clothes are lighter than the wall", dark_fold > wall + 40, f"{dark_fold} {wall}")
    harness.check("the folds stay", light_fold > dark_fold + 10, f"{dark_fold} {light_fold}")
    harness.check("the wall is the darker grey", light[row, 20].tolist() == [wall] * 3)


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
