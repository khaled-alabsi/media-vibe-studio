"""A mark on the clothes of a start picture is painted out, and the picture of before stays."""

import argparse
import sys
import tempfile
from pathlib import Path

import cv2
import numpy as np

from support import harness

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts" / "song-videos"))

import paint_marks_out

SHORTS, MARK, SKIN = (60, 40, 20), (255, 255, 255), (120, 150, 200)


def _draw_shorts() -> np.ndarray:
    """Give me dark shorts with a white mark on them, and skin on the right."""

    picture = np.full(shape=(100, 200, 3), fill_value=SHORTS, dtype=np.uint8)
    picture[:, 150:] = SKIN
    picture[40:50, 60:80] = MARK

    return picture


def test_the_mark_is_gone_and_the_rest_stays():
    picture = _draw_shorts()
    clean = paint_marks_out.paint_marks_out(picture=picture, box_list=[(0.28, 0.36, 0.42, 0.54)])
    distance = np.abs(clean[36:54, 56:84].astype(int) - SHORTS).max()
    harness.check("the place of the mark has the colour of the shorts", distance <= 3, str(distance))
    harness.check("the skin is as before", np.array_equal(clean[:, 150:], picture[:, 150:]))


def _draw_wrist() -> tuple[np.ndarray, np.ndarray]:
    """Give me skin that is warm on the left and cool on the right with fine lines, clean and with a soft dark patch on it."""

    share_array = np.linspace(start=0, stop=1, num=300)[None, :, None]
    clean = np.repeat(np.array(SKIN) * (1 - share_array) + np.array((170, 150, 150)) * share_array, repeats=200, axis=0)
    clean[::8] -= 10
    row_array, column_array = np.mgrid[0:200, 0:300]
    patch = np.exp(-(((column_array - 150) / 22) ** 2 + ((row_array - 100) / 18) ** 2) ** 2)[:, :, None]

    return clean.astype(np.uint8), (clean * (1 - 0.5 * patch)).astype(np.uint8)


def test_a_dark_patch_on_skin_is_lifted_with_no_hard_edge_defect():
    # A shadow like a bruise on a wrist was painted out in hard triangles where warm skin met cool skin.
    # With is_skin the colour now runs softly from one side to the other, and the skin keeps its fine lines.
    clean, picture = _draw_wrist()
    lifted = paint_marks_out.lift_patches_on_skin(picture=picture, box_list=[(0.35, 0.28, 0.65, 0.72)])
    distance = np.abs(lifted.astype(int) - clean).max()
    harness.check("the patch has the colour of the skin round it, lines included", distance <= 14, str(distance))
    step = np.abs(np.diff(lifted[100].astype(int), axis=0)).max()
    harness.check("no hard edge runs through it", step <= 4, str(step))
    harness.check("the skin outside the box is as before", np.array_equal(lifted[:, :100], picture[:, :100]))


def test_the_picture_of_before_stays_and_a_second_run_starts_from_it():
    with tempfile.TemporaryDirectory() as folder:
        picture_path = Path(folder) / "shorts.png"
        cv2.imwrite(str(picture_path), _draw_shorts())
        paint_marks_out.clean_picture(picture_path=picture_path, box_list=[(0.0, 0.0, 0.1, 0.1)])
        before_path = paint_marks_out.clean_picture(picture_path=picture_path, box_list=[(0.28, 0.36, 0.42, 0.54)])
        harness.check("its name says that it has the mark", before_path.name == "shorts-with-mark.png", before_path.name)
        harness.check("the picture of before is unchanged", np.array_equal(cv2.imread(str(before_path)), _draw_shorts()))
        harness.check("the picture itself is clean", cv2.imread(str(picture_path))[45, 70].max() < 100)


def test_a_box_outside_the_picture_or_without_a_size_is_refused():
    for text in ("0.5,0.5,0.4,0.6", "10,20,30,40", "0.1,0.2,0.3"):
        try:
            paint_marks_out.read_box(text=text)
            is_refused = False
        except argparse.ArgumentTypeError:
            is_refused = True
        harness.check(f"{text} is refused", is_refused)
    harness.check("a box inside is read", paint_marks_out.read_box(text="0.1,0.2,0.3,0.4") == (0.1, 0.2, 0.3, 0.4))
