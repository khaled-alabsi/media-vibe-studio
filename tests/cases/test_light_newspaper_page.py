"""A newspaper page is shown as bright paper on a dark desk, and only the lines that prove the sentence stand in full light."""

import contextlib
import importlib.util
import io
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from support import harness

SCRIPT_FILE = Path(__file__).resolve().parents[2] / "scripts" / "light_newspaper_page.py"
SCAN_SIZE = (800, 1400)


def _load_script():
    """Give me the script as a module."""

    spec = importlib.util.spec_from_file_location("light_newspaper_page", SCRIPT_FILE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    return module


def _draw_scan() -> Image.Image:
    """Give me a made-up column of print: a dark line every 40 rows on grey paper."""

    scan = Image.new("L", SCAN_SIZE, 170)
    pen = ImageDraw.Draw(scan)
    for row in range(20, SCAN_SIZE[1], 40):
        pen.rectangle((40, row, SCAN_SIZE[0] - 40, row + 8), fill=30)

    return scan


def _measure_paper(picture: Image.Image,
                   top_share: float,
                   bottom_share: float) -> float:
    """Give me the brightness of the paper between two heights of the picture's middle."""

    grey_array = np.asarray(picture.convert("L"), dtype=float)
    height, width = grey_array.shape
    band_array = grey_array[round(top_share * height):round(bottom_share * height), round(0.3 * width):round(0.7 * width)]

    return float(np.percentile(band_array, 90))


def test_only_the_proving_lines_stand_in_full_light():
    script = _load_script()
    picture, box = script.light_page(scan=_draw_scan(), first_row=600, last_row=760, view="move", height_share=0.45)
    lit = _measure_paper(picture=picture, top_share=box["y"] + 0.01, bottom_share=box["y"] + box["h"] - 0.01)
    dimmed = _measure_paper(picture=picture, top_share=box["y"] + box["h"] + 0.05, bottom_share=box["y"] + box["h"] + 0.1)
    desk = np.asarray(picture.convert("L"), dtype=float)[:, :60].mean()
    harness.check("the lit lines are bright", lit > 215)
    harness.check("the rest of the page is darker, and still paper", 120 < dimmed < 160)
    harness.check("the desk beside the paper is dark", desk < 50)


def test_the_box_holds_the_lit_lines_and_the_page_stays_inside_the_side_band():
    script = _load_script()
    _, box = script.light_page(scan=_draw_scan(), first_row=600, last_row=760, view="move", height_share=0.45)
    page_width = script.PAGE_WIDTH_SHARE_DICT["move"]
    harness.check("the box's middle is the height that was asked for", abs(box["y"] + box["h"] / 2 - 0.45) < 0.002)
    harness.check("the box is a little wider than the print", box["w"] > page_width and box["x"] < (1 - page_width) / 2)
    harness.check("a page that stays keeps 120 of 1080 pixels free at each side",
                  (1 - script.PAGE_WIDTH_SHARE_DICT["still"]) / 2 * 1080 >= 120)


def test_the_command_writes_the_picture_and_refuses_rows_outside_the_scan():
    script = _load_script()
    with tempfile.TemporaryDirectory() as folder:
        scan_file, picture_file = Path(folder) / "scan.png", Path(folder) / "page.jpg"
        _draw_scan().save(scan_file)
        printed = io.StringIO()
        with contextlib.redirect_stdout(printed):
            script.main([str(scan_file), str(picture_file), "--lines", "600", "760"])
        with Image.open(picture_file) as picture:
            harness.check("the picture is tall", picture.size == script.PICTURE_SIZE)
        harness.check("the box is printed for the scene's data", "'w': 0.71" in printed.getvalue())
        refused = io.StringIO()
        exit_code = 0
        with contextlib.redirect_stderr(refused):
            try:
                script.main([str(scan_file), str(picture_file), "--lines", "1300", "1500"])
            except SystemExit as error:
                exit_code = error.code
        harness.check("rows outside the scan are refused", exit_code == 2)
        harness.check("the refusal names the scan's height", "1400 pixels high" in refused.getvalue())
