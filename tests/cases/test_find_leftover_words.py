"""Words that stayed on a cleaned picture are found, and a picture that holds none of them is left in peace."""

import importlib.util
import sys
from pathlib import Path

import cv2
import numpy as np

from support import harness

SCRIPT_PATH = Path(__file__).resolve().parents[2] / "scripts" / "video-text" / "find_leftover_words.py"
WIDTH, HEIGHT = 400, 300


def _load_script():
    """Give me the script as a module."""

    sys.path.insert(0, str(SCRIPT_PATH.parent))
    spec = importlib.util.spec_from_file_location("find_leftover_words_under_test", SCRIPT_PATH)
    script = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = script                       # a dataclass looks its own module up there
    spec.loader.exec_module(script)

    return script


def _draw_words(row_list: list[int]) -> np.ndarray:
    """Give me white words on black, one line at each row."""

    words = np.zeros((HEIGHT, WIDTH), np.uint8)
    for row in row_list:
        cv2.putText(img=words, text="one of our loops", org=(40, row), fontFace=cv2.FONT_HERSHEY_SIMPLEX, fontScale=1.0, color=240, thickness=3)

    return words


def _make_busy_picture() -> np.ndarray:
    """Give me a grey picture with bright stripes, as a row of metal tubes looks."""

    column_array = 120 + 90 * np.sin(np.arange(WIDTH) / 9.0)

    return np.repeat(column_array[None, :], HEIGHT, axis=0).astype(np.uint8)


def test_a_line_that_stayed_is_found_and_the_line_taken_off_is_not():
    script = _load_script()
    words = _draw_words(row_list=[80, 200])
    picture = np.full((HEIGHT, WIDTH), 30, np.uint8)
    picture = np.maximum(picture, np.where(np.arange(HEIGHT)[:, None] > 150, words, 0)).astype(np.uint8)

    found_list = script.find_leftover_lines(picture=picture, words=words)
    row_list = [row for row, _ in found_list]

    harness.check("one line is found", len(found_list) == 1, str(found_list))
    harness.check("it is the lower one", bool(row_list) and 170 < row_list[0] < 210, str(row_list))


def test_bright_stripes_behind_the_words_are_no_words():
    script = _load_script()

    found_list = script.find_leftover_lines(picture=_make_busy_picture(), words=_draw_words(row_list=[80, 200]))

    harness.check("nothing is found", found_list == [], str(found_list))


def test_a_word_two_frames_after_its_time_is_found_in_one_run():
    script = _load_script()
    words, nothing = _draw_words(row_list=[80]), np.zeros((HEIGHT, WIDTH), np.uint8)
    wall = np.full((HEIGHT, WIDTH), 30, np.uint8)
    with_word = np.maximum(wall, words)
    words_list = [words if 5 <= number <= 9 else nothing for number in range(20)]
    picture_list = [with_word if number in (8, 9, 10, 11) else wall for number in range(20)]

    run_list = script.find_leftover_runs(frame_pairs=iter(zip(picture_list, words_list)))
    span_list = [(run.first_frame, run.last_frame) for run in run_list]

    harness.check("one run from frame 8 to 11", span_list == [(8, 11)], str(span_list))
