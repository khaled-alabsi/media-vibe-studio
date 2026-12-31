"""A loop is refused before hours are made of it when a line crosses one of its pictures, when a picture jumps, or when its end does not flow into its start,
by the script `scripts/song-videos/check_picture_loop.py`."""

import importlib.util
from pathlib import Path

import numpy as np

from support import harness

SCRIPT_PATH = Path(__file__).resolve().parents[2] / "scripts" / "song-videos" / "check_picture_loop.py"


def _load_script():
    """Give me the script loaded as a module."""

    spec = importlib.util.spec_from_file_location("check_picture_loop_under_test", SCRIPT_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    return module


def _make_loop(count: int = 400) -> list[np.ndarray]:
    """Give me small pictures of soft hills that swing to the side and back within the loop, as slowly as a sleep video moves."""

    across, down = np.meshgrid(np.arange(160), np.arange(90))

    return [(100 + 40 * np.sin(across / 15 + 0.3 * np.sin(2 * np.pi * number / count)) + 20 * np.cos(down / 20)).astype(np.float32) for number in range(count)]


def _find_seam_faults(picture_list: list[np.ndarray]) -> list[str]:
    """Give me the faults the check names between the last picture and the first."""

    fault_list = _load_script().find_faults(picture_list=picture_list)

    return [fault for fault in fault_list if "last picture to the first" in fault]


def test_a_loop_that_flows_back_into_its_start_is_right() -> None:
    fault_list = _load_script().find_faults(picture_list=_make_loop())

    harness.check(name="a swinging picture that comes back has no fault", is_ok=fault_list == [], detail=str(fault_list))


def test_a_starry_sky_in_which_nothing_travels_is_named_defect() -> None:
    # The defect: a window showed a night sky for hours, and nothing moved in it but the twinkling of its stars.
    # The fix: a look with stars needs a star or a cloud that crosses the sky once in the loop, and the check names a look without one.
    stars = {"box": [0, 0, 1, 0.5], "much": 1.0}
    star = {"kind": "star", "boxes": [[0, 0, 1, 0.5]], "from": [0.9, 0.1], "to": [0.1, 0.2], "size": 0.003}
    script = _load_script()

    for look, words in (({"stars": stars}, "nothing travels"),
                        ({"stars": stars, "travel": [{**star, "kind": "bird"}]}, "not 'bird'"),
                        ({"stars": stars, "travel": [{**star, "boxes": []}]}, "has no boxes"),
                        ({"stars": stars, "travel": [{**star, "to": [0.85, 0.1]}]}, "hardly moves")):
        fault_list = script.find_sky_faults(look=look)
        harness.check(name=f"the look is refused with the words {words!r}", is_ok=len(fault_list) == 1 and words in fault_list[0], detail=str(fault_list))
    for name, look in (("a sky with a travelling star", {"stars": stars, "travel": [star]}), ("a picture with no stars", {})):
        fault_list = script.find_sky_faults(look=look)
        harness.check(name=f"{name} has no fault", is_ok=fault_list == [], detail=str(fault_list))


def test_a_dark_line_across_a_picture_is_named_defect() -> None:
    # The defect: the edge of a drifting part drew a dark line one point high across the whole picture, seen only at full size.
    # The fix: the page reads the picture at a fixed sharpness, and this check names each picture with such a line.
    picture_list = _make_loop()
    picture_list[10][44] -= 20

    fault_list = _load_script().find_faults(picture_list=picture_list)

    is_named = any("line" in fault and "0.33" in fault for fault in fault_list)
    harness.check(name="the line in the eleventh picture is named", is_ok=is_named, detail=str(fault_list))


def test_a_line_that_the_drawing_itself_holds_is_no_fault_defect() -> None:
    # The defect: a loop was refused for a line across its pictures, although the still drawing it was made from holds that very line (the edge of a wall).
    # The fix: the check is given the drawing, and a line counts only when it is clearly stronger than the strongest one of the drawing.
    picture_list = _make_loop()
    drawing = picture_list[0].copy()
    drawing[44] -= 5
    for picture in picture_list:
        picture[44] -= 5

    fault_list = _load_script().find_faults(picture_list=picture_list, drawing=drawing)

    harness.check(name="the drawing's own line is no fault", is_ok=fault_list == [], detail=str(fault_list))


def test_a_line_stronger_than_the_drawing_holds_is_named() -> None:
    picture_list = _make_loop()
    drawing = picture_list[0].copy()
    drawing[44] -= 5
    picture_list[10][60] -= 20

    fault_list = _load_script().find_faults(picture_list=picture_list, drawing=drawing)

    is_named = any("line" in fault and "0.33" in fault for fault in fault_list)
    harness.check(name="a new and stronger line is named beside the drawing's own", is_ok=is_named, detail=str(fault_list))


def test_the_border_of_the_drawing_does_not_hide_a_line() -> None:
    picture_list = _make_loop()
    drawing = picture_list[0].copy()
    drawing[1] -= 60
    picture_list[10][44] -= 20

    fault_list = _load_script().find_faults(picture_list=picture_list, drawing=drawing)

    is_named = any("line" in fault and "0.33" in fault for fault in fault_list)
    harness.check(name="a dark border of the drawing, outside the loop's view, allows no line", is_ok=is_named, detail=str(fault_list))


def test_an_end_that_does_not_flow_into_the_start_is_named() -> None:
    seam_list = _find_seam_faults(picture_list=_make_loop()[:300])

    harness.check(name="a loop that stops before it is back is named at its seam", is_ok=len(seam_list) == 1, detail=str(seam_list))


def test_a_first_picture_with_finer_grain_flows_on_defect() -> None:
    # The defect: loops with rain or stars were refused at their seam, although only the fine grain differed there, which the encoding keeps in the first
    # picture alone.
    # The fix: the seam is judged on small squares averaged to one value, where grain is gone and a real jump stays.
    picture_list = _make_loop()
    grain = np.random.default_rng(seed=1).normal(loc=0, scale=1.4, size=picture_list[0].shape)
    picture_list[0] = (picture_list[0] + grain).astype(np.float32)

    seam_list = _find_seam_faults(picture_list=picture_list)

    harness.check(name="grain alone is no jump at the seam", is_ok=seam_list == [], detail=str(seam_list))


def test_finer_grain_inside_a_dark_loop_is_no_jump_defect() -> None:
    # The defect: a dark night loop was refused for two jumps, although nothing had moved there: the encoding had kept a little more grain in one picture.
    # The fix: a jump counts only when the small squares show it too, where grain is gone. A picture that really moves is still named.
    grained, moved = _make_loop(), _make_loop()
    grained[50] = (grained[50] + np.random.default_rng(seed=2).normal(loc=0, scale=1.4, size=grained[50].shape)).astype(np.float32)
    moved[50] = np.roll(moved[50], shift=1, axis=1)
    script = _load_script()

    fault_list = script.find_faults(picture_list=grained)
    harness.check(name="grain alone is no jump inside the loop", is_ok=fault_list == [], detail=str(fault_list))

    fault_list = script.find_faults(picture_list=moved)
    is_named = any("jumps at second 1.67" in fault for fault in fault_list)
    harness.check(name="a picture that is moved by one point is named", is_ok=is_named, detail=str(fault_list))


def test_a_small_step_in_brightness_at_the_seam_is_named() -> None:
    still = _make_loop()[0]

    seam_list = _find_seam_faults(picture_list=[still + 0.7, *[still] * 39])

    harness.check(name="a whole picture that gets a little brighter at the seam is named", is_ok=len(seam_list) == 1, detail=str(seam_list))
