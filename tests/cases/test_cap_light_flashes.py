"""A stray light that flares up in single frames of a filmed scene is taken out, and the person in these frames stays sharp."""

import sys
from pathlib import Path

import numpy as np

from support import harness

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts" / "song-videos"))

import cap_light_flashes

DARK, SHIRT, FLARE = 20, 150, 250


def _draw_frame(shirt_left: int) -> np.ndarray:
    """Give me a dark street with a striped shirt that starts at the given column."""

    frame = np.full((96, 160, 3), DARK, dtype=np.uint8)
    frame[30:70, shirt_left:shirt_left + 40] = SHIRT
    frame[30:70:4, shirt_left:shirt_left + 40] = SHIRT - 60

    return frame


def test_the_flare_goes_and_the_shirt_stays_sharp():
    before, flashing, after = _draw_frame(shirt_left=58), _draw_frame(shirt_left=60), _draw_frame(shirt_left=62)
    clean = flashing.copy()
    flashing[5:20, 5:30] = FLARE
    capped = cap_light_flashes.cap_frame(frame=flashing, neighbour_list=[before, after])
    harness.check("the flare is nearly as dark as the street", capped[5:20, 5:30].max() < DARK + 30)
    harness.check("every pixel of the moving shirt is as it was filmed", np.array_equal(capped[30:70, 60:100], clean[30:70, 60:100]))


def test_a_frame_that_is_lighter_as_a_whole_gets_the_tones_of_its_neighbours_defect():
    # Defect: two frames of a dark road were lighter everywhere, by less than the step left above the cap, so they were named as mended and still flickered.
    # Now such a frame's tones are brought back to those of the calm frames, and nothing in it moves.
    before, lifted, after = _draw_frame(shirt_left=58), _draw_frame(shirt_left=60), _draw_frame(shirt_left=62)
    clean = lifted.copy()
    lifted = lifted + 5
    capped = cap_light_flashes.cap_frame(frame=lifted, neighbour_list=[before, after])
    harness.check("every pixel is within one step of the calm frame", np.abs(capped.astype(int) - clean).max() <= 1, str(np.abs(capped.astype(int) - clean).max()))
    darker = clean - 5
    kept = cap_light_flashes.cap_frame(frame=darker, neighbour_list=[before, after])
    harness.check("a darker frame is never made lighter", np.array_equal(kept, darker))


def test_only_frames_brighter_than_their_neighbours_are_named():
    flicker = [30.0, 30, 30, 52, 30, 30, 68, 55, 31, 31, 30]
    harness.check("single flashes and two in a row are found", cap_light_flashes.find_flash_frames(brightness=flicker) == [3, 6, 7])
    getting_brighter = [20.0 + 2 * step for step in range(20)]
    harness.check("a street that slowly gets brighter holds no flash", cap_light_flashes.find_flash_frames(brightness=getting_brighter) == [])
    a_dark_frame = [30.0] * 5 + [12.0] + [30.0] * 5
    harness.check("a frame that is darker is no flash", cap_light_flashes.find_flash_frames(brightness=a_dark_frame) == [])


def test_a_flash_is_capped_by_the_nearest_calm_frames():
    harness.check("two flashes in a row share the calm frames around them",
                  cap_light_flashes.find_calm_neighbours(frame_number=7, flash_frames=[3, 6, 7], frame_count=11) == [5, 8])
    harness.check("a flash in the last frame has one calm frame",
                  cap_light_flashes.find_calm_neighbours(frame_number=10, flash_frames=[10], frame_count=11) == [9])
