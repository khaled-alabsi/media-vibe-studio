"""A mark the video model drew on somebody's clothes is painted out while the camera moves, and a hand beside it stays; a dancer is cut out with clean edges."""

import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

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


def test_a_shirt_keeps_its_colour_through_a_clip_whose_colours_drift_defect():
    # Defect: the video model made a clip redder and darker from second to second, so an orange shirt was red in the film's close view.
    # Now a scene can hold its colours: every frame gets those of the first one, and what moves still moves.
    first = np.zeros((80, 120, 3), dtype=np.uint8)
    first[:] = np.linspace(start=20, stop=90, num=120, dtype=np.uint8)[None, :, None]
    first[40:, 30:90] = (146, 60, 20)
    frame_list = []
    for number in range(20):
        frame = np.roll(a=first, shift=number // 5, axis=1)
        frame_list.append((frame * (1 + 0.01 * number, 1 - 0.02 * number, 1 - 0.02 * number)).astype(np.uint8))
    held = pack_moving_scenes.hold_colours(frame_list=frame_list)
    shirt = held[19][60, 60].astype(int)
    harness.check(f"the shirt is as orange as at first, it is {shirt}", np.abs(shirt - (146, 60, 20)).max() <= 6)
    harness.check("the first frame stays nearly as it was filmed", np.abs(held[0].astype(int) - frame_list[0]).max() <= 8)
    harness.check("the shirt still moves", held[19][60, 31].max() < 100 and held[19][60, 91].max() > 100)


def test_a_cut_out_dancer_keeps_no_grey_of_the_studio_at_the_edge():
    # a dancer of 200 before a wall of 100: the dancer's edge is half wall, so it was filmed as 150
    frame = np.full((40, 60, 3), 100, dtype=np.uint8)
    frame[:, 20:40] = 200
    frame[:, [19, 40]] = 150
    mask = np.zeros((40, 60), dtype=np.uint8)
    mask[:, 20:40] = 255
    mask[:, [19, 40]] = 128
    cut = pack_moving_scenes.cut_out_person(frame=frame, mask=mask)
    harness.check("the mask says how solid each pixel is", np.array_equal(cut[..., 3], mask))
    harness.check("the dancer's inside is as it was filmed", np.array_equal(cut[:, 20:40, :3], frame[:, 20:40]))
    harness.check(f"the half solid edge has the dancer's own colour, it has {cut[20, 19, 0]}", abs(int(cut[20, 19, 0]) - 200) <= 3)
    harness.check(f"no wall lies just outside the edge, it has {cut[20, 17, 0]}", abs(int(cut[20, 17, 0]) - 200) <= 3)


def test_a_long_thin_hair_keeps_its_colour_to_its_tip_defect():
    # The golden hairs of an ear of wheat turned black along an oval line, about 50 pixels from its head.
    # A pixel far from every solid part now takes the colour of the nearest pixel that has one.
    frame = np.full((60, 400, 3), 230, dtype=np.uint8)
    frame[:, :100] = (210, 150, 40)
    frame[29:31, 100:380] = (200, 160, 60)
    mask = np.zeros((60, 400), dtype=np.uint8)
    mask[:, :100] = 255
    mask[29:31, 100:380] = 120
    cut = pack_moving_scenes.cut_out_person(frame=frame, mask=mask)
    for column in (130, 200, 300, 379):
        colour = cut[30, column, :3].astype(int)
        harness.check(f"the hair is golden {column - 100} pixels from the head, it is {colour}", np.abs(colour - (210, 150, 40)).max() <= 3)
    harness.check(f"no dark pixel lies beside the hair's tip, it is {cut[27, 379, :3]}", cut[27, 379, 0] > 200)


def test_the_record_says_how_tall_the_dancer_stands_and_a_near_view_says_nothing():
    whole = np.zeros((400, 200), dtype=np.uint8)
    whole[80:360, 80:120] = 255
    measured = pack_moving_scenes.measure_dancer(mask_list=[whole] * 4, fps=24)
    harness.check("280 of 400 rows, and 40 below the shoes", measured == {"tall": 0.7, "foot": 0.1, "feet": [0.1]}, str(measured))
    near = np.zeros((400, 200), dtype=np.uint8)
    near[40:, 60:140] = 255
    harness.check("a clip that ends at the shins has no shoes to measure", pack_moving_scenes.measure_dancer(mask_list=[near] * 4, fps=24) == {})


def test_a_dancer_who_ends_with_lifted_arms_keeps_her_own_height_defect():
    # Defect: a dance that ends with both arms over her head was measured up to the hands, so she stood in the film smaller than in her other dances.
    # Fix: a dance filmed towards a last picture is measured in its first half second, in which she stands with low arms.
    standing = np.zeros((400, 200), dtype=np.uint8)
    standing[120:360, 80:120] = 255
    lifted = standing.copy()
    lifted[60:120, 90:110] = 255
    mask_list = [standing] * 12 + [lifted] * 48
    measured = pack_moving_scenes.measure_dancer(mask_list=mask_list, fps=24, stands_only_at_start=True)
    harness.check("240 of 400 rows, from her shoes to her hair", measured["tall"] == 0.6, str(measured))
    whole = pack_moving_scenes.measure_dancer(mask_list=mask_list, fps=24)
    harness.check("every other dance is measured over the whole clip as before", whole["tall"] == 0.75, str(whole))


def test_a_dancer_who_steps_to_the_camera_keeps_her_shoes_on_the_floor_defect():
    # Defect: at the end of a 15 s dance her boots were sunk in the sand up to the ankles, since one height of the shoes stood for the whole clip.
    # Fix: the height is measured at every half second of the clip, and a hop inside it does not lift the floor.
    mask_list = []
    for last_row, count in ((360, 22), (330, 4), (360, 22), (380, 48)):      # she stands, hops, stands, and stands nearer to the camera
        mask = np.zeros((400, 200), dtype=np.uint8)
        mask[last_row - 280:last_row, 80:120] = 255
        mask_list += [mask] * count
    feet = pack_moving_scenes.measure_dancer(mask_list=mask_list, fps=24)["feet"]
    harness.check("40 rows below her shoes at first, in the hop too, and 20 once she is nearer", feet == [0.1] * 4 + [0.05] * 4, str(feet))


def test_a_plant_that_leans_out_of_its_clip_is_named_with_the_second_defect():
    # Defect: a plant leaned out of its clip at the right side after 1.4 s, and its cups stood in the film cut off in a straight line until somebody saw it.
    # Fix: packing names the side and the seconds, so that the film plays only the part before; the lower edge, which every near view crosses, is not named.
    mask_list = []
    for right in (150, 180, 200, 200, 190):
        mask = np.zeros((400, 200), dtype=np.uint8)
        mask[80:, 60:right] = 255
        mask_list.append(mask)
    said = pack_moving_scenes.describe_cut_sides(mask_list=mask_list, fps=2)
    harness.check("the right side, from 1.0 to 1.5 s", said == ["the right side from 1.0 to 1.5 s"], str(said))
    harness.check("a plant that stays inside is not named", pack_moving_scenes.describe_cut_sides(mask_list=mask_list[:2], fps=2) == [])
    speck = np.zeros((400, 200), dtype=np.uint8)
    speck[100:102, 199] = 255
    harness.check("a hair's width at the edge is not seen", pack_moving_scenes.describe_cut_sides(mask_list=[speck], fps=2) == [])


def test_a_thin_cord_at_a_dancers_back_is_left_out_and_her_fingers_stay_defect():
    # Defect: the long solo of a winter dance had a thin black cord hanging at her back, copied from the filmed dancer, and the cut-out kept it.
    # Fix: with `no_cord` a long thin thing without colour leaves the mask; fingers and strands of hair are thin too, but coloured.
    frame = np.full((400, 300, 3), 128, dtype=np.uint8)
    mask = np.zeros((400, 300), dtype=np.uint8)
    frame[100:350, 100:200], mask[100:350, 100:200] = (90, 10, 30), 255         # the red dress
    frame[150:230, 220:222], mask[150:230, 220:222] = (20, 18, 20), 255         # the cord, hanging free
    frame[150:152, 200:222], mask[150:152, 200:222] = (20, 18, 20), 255         # and where it leaves her back
    frame[120:124, 60:100], mask[120:124, 60:100] = (220, 160, 140), 255        # a finger
    cleaned = pack_moving_scenes.drop_cord(frame=frame, mask=mask)
    harness.check("the cord is gone", cleaned[160:230, 215:230].max() == 0, str(cleaned[160:230, 215:230].max()))
    harness.check("the finger stays", cleaned[121:123, 65:95].min() == 255)
    harness.check("the dress stays whole", cleaned[100:350, 100:200].min() == 255)


def test_a_black_ribbon_the_mask_lost_is_whole_again_defect():
    # Defect: a dancer's long black ribbon turned half see-through for a quarter of a second in two dances, since the masks lost it while it flew fast.
    # Fix: with `keep_black` everything black before the grey wall belongs to the dancer; the wall, its shadows and a dark speck stay out.
    frame = np.full((400, 400, 3), 140, dtype=np.uint8)
    mask = np.zeros((400, 400), dtype=np.uint8)
    frame[200:400, 150:250], mask[200:400, 150:250] = (170, 20, 30), 255       # the red dress
    frame[60:100, 20:380], mask[60:100, 20:380] = (10, 11, 14), 90             # the ribbon, half lost
    frame[100:102, 20:380] = (54, 54, 54)                                      # its soft edge
    frame[200:400, 300:360] = (80, 80, 80)                                     # her shadow on the wall
    frame[20:24, 20:24] = (12, 12, 12)                                         # a speck
    frame[0:40, 340:400] = (58, 58, 58)                                        # the dark corner of a studio wall
    frame[300:330, 60:90] = (10, 10, 10)                                       # a black shoe
    frame[330:334, 20:140] = (52, 52, 52)                                      # and the thin dark shadow it throws
    kept = pack_moving_scenes.keep_black(frame=frame, mask=mask)
    harness.check("the dark corner stays out", kept[0:40, 340:400].max() == 0, str(kept[0:40, 340:400].max()))
    harness.check("the shoe's shadow stays out beside the shoe", kept[330:334, 110:140].max() == 0, str(kept[330:334, 110:140].max()))
    harness.check("the ribbon is whole", kept[62:98, 22:378].min() == 255, str(kept[62:98, 22:378].min()))
    harness.check("its edge is soft", 60 < kept[101, 200] < 200, str(kept[101, 200]))
    harness.check("the shadow stays out", kept[200:400, 300:360].max() == 0)
    harness.check("the speck stays out", kept[20:24, 20:24].max() == 0)
    harness.check("the dress is as it was", (kept[202:, 150:250] == mask[202:, 150:250]).all())


def test_a_kept_part_of_a_clip_takes_the_masks_of_its_own_frames():
    with tempfile.TemporaryDirectory() as folder_name:
        folder = Path(folder_name)
        for number in range(6):
            Image.fromarray(np.full((4, 4), number * 10, dtype=np.uint8)).save(folder / f"{number:04d}.png")
        mask_list = pack_moving_scenes.read_masks(mask_folder=folder, first=2, count=3)
        harness.check("frames 2, 3 and 4", [int(mask[0, 0]) for mask in mask_list] == [20, 30, 40])
        try:
            pack_moving_scenes.read_masks(mask_folder=folder, first=4, count=3)
            message = ""
        except SystemExit as stopped:
            message = str(stopped)
        harness.check(f"a missing mask is named, it says {message!r}", "0006.png" in message)


def test_frames_before_and_after_the_path_stay_as_they_are():
    frame_list = [_draw_frame(mark_middle=100), _draw_frame(mark_middle=200), _draw_frame(mark_middle=300)]
    cleaned = pack_moving_scenes.clean_moving_mark(frame_list=frame_list, fps=2.0, path=[[0.4, 0.5, 0.5], [0.6, 0.5, 0.5]], size=[0.1, 0.16])
    harness.check("the frame before the path is untouched", np.array_equal(cleaned[0], frame_list[0]))
    harness.check("the frame on the path is cleaned", cleaned[1][90:110].max() < CLOTH + 10)
    harness.check("the frame after the path is untouched", np.array_equal(cleaned[2], frame_list[2]))
