"""The words drawn into a finished video come off its picture, and nothing of another shot or of the old words stays in their place."""

import collections
import importlib.util
from pathlib import Path

import numpy as np

from support import harness

SCRIPT_PATH = Path(__file__).resolve().parents[2] / "scripts" / "video-text" / "replace_drawn_text.py"
WIDTH, HEIGHT = 160, 120
WORD = (slice(50, 62), slice(40, 120))                    # where the letters stand


def _load_script():
    """Give me the script as a module."""

    spec = importlib.util.spec_from_file_location("replace_drawn_text_under_test", SCRIPT_PATH)
    script = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(script)

    return script


def _clean_frames(script, picture_list: list, has_word_list: list) -> list:
    """Give me every frame without its words, cleaned in the order and with the queue the script itself uses."""

    words_on_black = np.zeros((HEIGHT, WIDTH, 3), np.uint8)
    words_on_white = np.full((HEIGHT, WIDTH, 3), 255, np.uint8)
    word_on_black, word_on_white = words_on_black.copy(), words_on_white.copy()
    word_on_black[WORD] = 240
    word_on_white[WORD] = 240

    shot_counter = script.ShotCounter()
    frame_queue = collections.deque()
    for picture, has_word in zip(picture_list, has_word_list):
        frame = picture.copy()
        if has_word:
            frame[WORD] = 240
        uncovered, is_covered, cover = script.uncover_frame(frame=frame,
                                                            words_on_black=word_on_black if has_word else words_on_black,
                                                            words_on_white=word_on_white if has_word else words_on_white)
        shot_number = shot_counter.count_frame(picture=uncovered, is_covered=is_covered)
        frame_queue.append((uncovered, is_covered, cover, shot_number))

    known = script.KnownPicture(width=WIDTH, height=HEIGHT)
    cleaned_list = []
    while frame_queue:
        known.start_shot(shot_number=frame_queue[0][3])
        cleaned_list.append(script.clean_frame(frame_queue=frame_queue, known=known))
        picture, is_covered, cover, _ = frame_queue.popleft()
        known.remember_frame(picture=picture, is_covered=is_covered, cover=cover)

    return cleaned_list


def test_a_label_over_a_whole_dark_shot_left_strips_of_the_shots_beside_it_defect():
    # The defect: a label that stands from a shot's first frame to its last was filled with the pixels of the shot before, since two
    # dark shots differ too little around it: black strips in the shape of the old letters stood behind the new label.
    # The fix: a pixel is only ever taken from a frame of the same shot; a pixel no frame of the shot shows is painted from its neighbours.
    script = _load_script()
    shot_before = np.full((HEIGHT, WIDTH, 3), 40, np.uint8)
    shot_before[WORD] = 0
    shot_before[80:] = 90
    shot = np.full((HEIGHT, WIDTH, 3), 44, np.uint8)
    shot_after = shot_before.copy()

    cleaned_list = _clean_frames(script=script,
                                 picture_list=[shot_before] * 6 + [shot] * 8 + [shot_after] * 12,
                                 has_word_list=[False] * 6 + [True] * 8 + [False] * 12)

    for number in range(6, 14):
        difference = int(np.abs(cleaned_list[number][WORD].astype(int) - 44).max())
        harness.check(f"frame {number} holds its own shot's colour behind the word", difference <= 2, f"{difference} colour steps away")


def test_a_word_that_comes_and_goes_inside_a_shot_is_filled_with_what_stood_there():
    script = _load_script()
    shot = np.full((HEIGHT, WIDTH, 3), 60, np.uint8)
    shot[WORD[0], 70:90] = 200                            # a bright thing that stands only behind the word

    for name, has_word_list in (("seen before the word", [False] * 4 + [True] * 6), ("seen after the word", [True] * 6 + [False] * 6)):
        cleaned_list = _clean_frames(script=script,
                                     picture_list=[shot] * len(has_word_list),
                                     has_word_list=has_word_list)
        for number, cleaned in enumerate(cleaned_list):
            harness.check(f"{name}: frame {number} is the picture itself", np.array_equal(cleaned, shot), "it differs")


def test_a_cut_between_two_dark_shots_begins_a_shot_and_a_moving_camera_does_not():
    script = _load_script()
    dark, less_dark = np.full((HEIGHT, WIDTH, 3), 20, np.uint8), np.full((HEIGHT, WIDTH, 3), 28, np.uint8)
    no_word = np.zeros((HEIGHT, WIDTH), bool)
    cut_counter = script.ShotCounter()
    cut_number_list = [cut_counter.count_frame(picture=picture, is_covered=no_word) for picture in [dark, dark, less_dark, less_dark]]

    moving_counter = script.ShotCounter()
    moving_picture_list = [np.full((HEIGHT, WIDTH, 3), 20 + 3 * step, np.uint8) for step in range(12)]
    moving_number_list = [moving_counter.count_frame(picture=picture, is_covered=no_word) for picture in moving_picture_list]

    harness.check("the cut begins shot 1", cut_number_list == [0, 0, 1, 1], str(cut_number_list))
    harness.check("the moving camera stays in one shot", moving_number_list == [0] * 12, str(moving_number_list))
