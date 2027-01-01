"""The plants of a flower bed: pictures of two shapes lie whole in one clip for the cutter, and each comes back cut to its plant, with the place of its stem."""

import sys
from pathlib import Path

import numpy as np

from support import harness

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts" / "song-videos"))

import pack_flower_bed

WALL, PETAL, STEM = 120, (220, 40, 160), (30, 90, 40)


def _draw_plant(width: int,
                height: int,
                stem_at: int) -> tuple[np.ndarray, np.ndarray]:
    """Give me a picture of a flower on a stem before a grey wall, and its mask."""

    picture = np.full((height, width, 3), WALL, dtype=np.uint8)
    mask = np.zeros((height, width), dtype=np.uint8)
    picture[40:100, stem_at - 30:stem_at + 50] = PETAL
    mask[40:100, stem_at - 30:stem_at + 50] = 255
    picture[100:height - 20, stem_at - 3:stem_at + 3] = STEM
    mask[100:height - 20, stem_at - 3:stem_at + 3] = 255

    return picture, mask


def test_a_tall_and_a_wide_picture_lie_whole_in_frames_of_one_size():
    tall, _ = _draw_plant(width=160, height=300, stem_at=80)
    wide, _ = _draw_plant(width=300, height=160, stem_at=100)
    frame_list, box_list = pack_flower_bed.lay_on_frames(picture_list=[tall, wide])
    harness.check("both frames have one size", frame_list[0].shape == frame_list[1].shape)
    harness.check("the size is even, as a clip needs it", frame_list[0].shape[0] % 2 == 0 and frame_list[0].shape[1] % 2 == 0)
    for picture, frame, (left, top) in zip([tall, wide], frame_list, box_list):
        height, width = picture.shape[:2]
        harness.check("the picture is whole in its frame", np.array_equal(frame[top:top + height, left:left + width], picture))
        harness.check("the free part goes on with the wall", abs(int(frame[0, 0, 0]) - WALL) <= 2)


def test_a_plant_is_cut_to_itself_and_knows_where_its_stem_stands():
    picture, mask = _draw_plant(width=200, height=300, stem_at=80)
    mask[10:13, 180:183] = 255                                     # dust the cutter left in a corner
    plant, stem = pack_flower_bed.crop_plant(picture=picture, mask=mask)
    harness.check(f"the cut picture is the plant alone, it is {plant.shape}", 240 <= plant.shape[0] <= 254 and 80 <= plant.shape[1] <= 94)
    harness.check("it is see-through beside the stem", plant[-20, 2, 3] == 0)
    harness.check("the petal keeps its colour", np.abs(plant[30, 40, :3].astype(int) - PETAL).max() <= 2)
    harness.check(f"the stem stands at its own place, {stem:.3f}", abs(stem - 36 / plant.shape[1]) < 0.03)


def test_a_small_lantern_that_hangs_apart_from_its_plant_stays():
    picture, mask = _draw_plant(width=200, height=300, stem_at=80)
    picture[120:150, 150:180] = PETAL
    mask[120:150, 150:180] = 255
    plant, _ = pack_flower_bed.crop_plant(picture=picture, mask=mask)
    harness.check("the lantern is in the cut picture", plant[..., 3][:, -20:].max() == 255)
