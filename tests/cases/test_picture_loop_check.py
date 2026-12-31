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


def _make_loop(count: int = 40) -> list[np.ndarray]:
    """Give me small pictures of soft hills that swing to the side and back within the loop."""

    across, down = np.meshgrid(np.arange(160), np.arange(90))

    return [(100 + 40 * np.sin(across / 15 + 0.5 * np.sin(2 * np.pi * number / count)) + 20 * np.cos(down / 20)).astype(np.float32) for number in range(count)]


def test_a_loop_that_flows_back_into_its_start_is_right() -> None:
    fault_list = _load_script().find_faults(picture_list=_make_loop())

    harness.check(fault_list == [], f"a swinging picture that comes back has no fault, found {fault_list}")


def test_a_dark_line_across_a_picture_is_named_defect() -> None:
    # The defect: the edge of a drifting part drew a dark line one point high across the whole picture, seen only at full size.
    # The fix: the page reads the picture at a fixed sharpness, and this check names each picture with such a line.
    picture_list = _make_loop()
    picture_list[10][44] -= 20

    fault_list = _load_script().find_faults(picture_list=picture_list)

    harness.check(len(fault_list) == 1 and "line" in fault_list[0] and "0.33" in fault_list[0], f"the line in the eleventh picture is named, found {fault_list}")


def test_an_end_that_does_not_flow_into_the_start_is_named() -> None:
    fault_list = _load_script().find_faults(picture_list=_make_loop()[:30])

    harness.check(len(fault_list) == 1 and "last picture to the first" in fault_list[0], f"the seam is named, found {fault_list}")
