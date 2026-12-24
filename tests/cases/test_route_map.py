"""The route strip of a shorts video: the agenda's stops above the scene, and a marker that moves stop to stop."""

import json
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from support import harness

import config
from models import output_contract
from services import route_map_service
from services import video_assembly_service

STOPS = [{"label": "Task chains", "scenes": ["s03-chains"]},
         {"label": "The critical path", "scenes": ["s04-path"]},
         {"label": "Protecting the date", "scenes": ["s05-date"]}]
PLACED = [{"slug": "s01-intro", "start": 0.0}, {"slug": "s02-agenda", "start": 15.0},
          {"slug": "s03-chains", "start": 23.0}, {"slug": "s04-path", "start": 33.0},
          {"slug": "s04-return", "start": 31.2, "agendaReturn": True}, {"slug": "s05-date", "start": 45.0}]


def _evaluate_marker_x(expression: str,
                       t: float) -> float:
    """Work out ffmpeg's `if(lt(t,a),b,c)` expression of the marker's left edge at the time `t`."""

    python_expression = expression.replace("if(", "_choose(").replace("lt(", "_is_less(")

    return eval(python_expression, {"_choose": lambda is_true, then, other: then if is_true else other,
                                    "_is_less": lambda left, right: left < right, "t": t})


def _build_overlay(stops: list[dict]) -> route_map_service.RouteOverlayResult | None:
    return route_map_service.build_route_overlay(stops=stops, placed=PLACED, canvas=(1080, 1920), scene_top=440,
                                                 work_dir=Path(tempfile.mkdtemp()))


def test_three_stops_give_a_strip_above_the_scene_and_a_marker_that_moves_stop_to_stop():
    overlay = _build_overlay(STOPS)
    harness.check("the strip and the marker are pictures on disk",
                  overlay is not None and overlay.map_path.is_file() and overlay.marker_path.is_file(), str(overlay))
    # Defect: the strip stood 200 px tall in the screen's upper middle, and the owner found it in the way. Fix: two
    # thirds of that height, pinned 12 px under the screen's top edge.
    band_height = route_map_service.BAND_HEIGHT
    harness.check("the strip is the canvas wide, small, at the screen's very top and above the scene",
                  Image.open(overlay.map_path).size == (1080, band_height) and band_height < 150
                  and overlay.band_top == route_map_service.BAND_TOP and overlay.band_top + band_height <= 440,
                  str((Image.open(overlay.map_path).size, overlay.band_top)))
    harness.check("the route shows from the first stop's scene on", overlay.start_seconds == 23.0,
                  str(overlay.start_seconds))
    first_x = _evaluate_marker_x(overlay.marker_x_expression, 24.0)
    second_x = _evaluate_marker_x(overlay.marker_x_expression, 40.0)
    third_x = _evaluate_marker_x(overlay.marker_x_expression, 50.0)
    harness.check("the marker sits on each stop in turn, left to right", first_x < second_x < third_x,
                  str((first_x, second_x, third_x)))
    sliding_x = _evaluate_marker_x(overlay.marker_x_expression, 33.0 + route_map_service.TRANSITION_S / 2)
    harness.check("and slides between two stops when the next stop's scene starts", first_x < sliding_x < second_x,
                  str((first_x, sliding_x, second_x)))


def test_a_stop_name_keeps_every_word_in_the_strip_defect():
    # Defect: names wrapped at 11 characters and cut to two lines, so "The Critical Path" showed "The Critical". Fix: a
    # name wraps at the space between two stops and its font gets smaller until it fits in two lines.
    draw = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    for label, space in (("The Critical Path", 351.0), ("Protecting the Launch Date From Delays", 175.0)):
        lines, font = route_map_service._fit_label(draw=draw, label=label, font_px=30, max_width=space)
        harness.check(f"'{label}' keeps every word in at most two lines that fit",
                      " ".join(lines) == label and len(lines) <= 2
                      and all(draw.textlength(line, font=font) <= space for line in lines), str(lines))


MIN_PHONE_LABEL_HEIGHT_PX = 24                                # the least a name's letters stand tall: 22 px type gave 16
LABEL_COLOUR_DISTANCE = 20                                    # a pixel this close to the label colour is a name's ink


def _measure_label_ink(picture_path: Path) -> tuple[int, int, int, int] | None:
    """Give me the box (left, top, right, bottom) of a name's ink in a strip picture, below the route's dots, or None
    when there is no name."""

    pixels = np.asarray(Image.open(picture_path).convert("RGBA")).astype(float)
    pixels[:route_map_service.LINE_Y + route_map_service.DOT_RADIUS + 2] = 0
    distance = np.sqrt(((pixels[:, :, :3] - np.array(route_map_service.LABEL_COLOR[:3])) ** 2).sum(axis=2))
    is_ink = (distance < LABEL_COLOUR_DISTANCE) & (pixels[:, :, 3] > 200)
    rows, columns = np.flatnonzero(is_ink.any(axis=1)), np.flatnonzero(is_ink.any(axis=0))
    if len(rows) == 0:
        return None

    return int(columns[0]), int(rows[0]), int(columns[-1]), int(rows[-1])


def _place_stops(label_list: list[str]) -> tuple[list[dict], list[dict]]:
    """Stops with these names, one scene each 10 s after the one before from second 20, and their placed scenes."""

    stop_list = [{"label": label, "scenes": [f"s{number:02d}"]} for number, label in enumerate(label_list)]
    placed = [{"slug": f"s{number:02d}", "start": 20.0 + 10.0 * number} for number in range(len(label_list))]

    return stop_list, placed


def test_a_stop_name_stands_34_px_tall_on_the_phone_defect():
    # Defect: in a tall video the route strip's names came out about 20 px tall (22 px type, and a name that did not fit
    # between two stops shrank to 16 px), too small to read on a phone. Fix: names are 34 px, never made smaller to fit.
    harness.check("the name's size is 34 px on the 1080 px canvas", route_map_service.LABEL_PX >= 34,
                  str(route_map_service.LABEL_PX))
    stop_list, placed = _place_stops(["Typing", "Gypsy mix", "Typing again"])
    overlay = route_map_service.build_route_overlay(stops=stop_list, placed=placed, canvas=(1080, 1920), scene_top=440,
                                                    work_dir=Path(tempfile.mkdtemp()))
    ink_box = _measure_label_ink(overlay.map_path)
    harness.check("three names that fit are drawn in the strip, not as pictures of their own",
                  ink_box is not None and overlay.label_picture_list == [], str((ink_box, overlay.label_picture_list)))
    ink_height = ink_box[3] - ink_box[1] + 1
    harness.check("a one-line name's letters, tail letters included, are 30 px tall or more", ink_height >= 30,
                  str(ink_height))
    harness.check("the names lie inside the strip", ink_box[3] < route_map_service.BAND_HEIGHT - 1, str(ink_box))


def test_names_that_do_not_fit_beside_each_other_show_one_at_a_time_at_full_size_defect():
    # Defect: seven stops left 130 px between two stops, so a name was drawn at 16 px to fit that space. Fix: when the
    # names do not all fit side by side at 34 px, the strip holds the dots and each name is a picture of its own, as
    # wide as the strip, shown while the video is at that stop.
    name_list = ["Why plans slip", "Task chains", "The critical path", "Protecting the launch date",
                 "Buffers that work", "Reading the signals", "Closing the loop"]
    stop_list, placed = _place_stops(name_list)
    overlay = route_map_service.build_route_overlay(stops=stop_list, placed=placed, canvas=(1080, 1920), scene_top=440,
                                                    work_dir=Path(tempfile.mkdtemp()))
    harness.check("the strip itself holds no name", _measure_label_ink(overlay.map_path) is None)
    picture_list = overlay.label_picture_list
    harness.check("each of the seven stops has its own name picture", len(picture_list) == 7, str(picture_list))
    window_list = [(label.start_seconds, label.end_seconds) for label in picture_list]
    expected_list = [(20.0 + 10.0 * number, 30.0 + 10.0 * number if number < 6 else None) for number in range(7)]
    harness.check("a name shows from its stop's scene to the next stop's scene, the last to the video's end",
                  window_list == expected_list, str(window_list))
    height_list = []
    for label in picture_list:
        ink_box = _measure_label_ink(label.path)
        height_list.append(None if ink_box is None else ink_box[3] - ink_box[1] + 1)
    harness.check("every name is drawn, 24 px tall or more, never shrunk to fit",
                  all(height is not None and height >= MIN_PHONE_LABEL_HEIGHT_PX for height in height_list),
                  str(height_list))
    wide_ink = _measure_label_ink(picture_list[3].path)
    harness.check("a long name is wider than the gap between two stops, as the strip allows",
                  wide_ink[2] - wide_ink[0] > 0.9 * 130, str(wide_ink))
    harness.check("each name picture is the strip's size, so it lies over it as it stands",
                  all(Image.open(label.path).size == Image.open(overlay.map_path).size for label in picture_list))


def test_the_assembly_lays_each_stop_name_picture_over_the_strip_while_its_stop_lasts_defect():
    # Defect: seven stops drew every name at 16 px to fit between two stops. Fix: each name is a picture the assembly
    # lays over the strip from its stop's scene to the next stop's (the last to the video's end).
    name_list = ["Why plans slip", "Task chains", "The critical path", "Protecting the launch date",
                 "Buffers that work", "Reading the signals", "Closing the loop"]
    stop_list, placed = _place_stops(name_list)
    root = Path(tempfile.mkdtemp())
    (root / output_contract.LOOP_ITEMS_FILE).write_text(json.dumps({"agenda": {"stops": stop_list}}), encoding="utf-8")
    steps: list[str] = []
    input_files = [root / "joined.mp4"]
    input_prefix: dict[Path, list[str]] = {}
    last = video_assembly_service._add_tall_canvas(steps=steps, input_files=input_files, input_prefix=input_prefix,
                                                   output_root=root, placed=placed, video=config.settings.video,
                                                   work_dir=root / "route", seconds=95.0)
    name_step_list = [step for step in steps if "routelabel" in step]
    harness.check("one overlay a stop, after the strip's and the marker's",
                  len(name_step_list) == 7 and last == "routelabel6", str(steps))
    harness.check("the first name shows from the first stop's scene to the second's",
                  "enable='between(t,20.000,30.000)'" in name_step_list[0], name_step_list[0])
    harness.check("the last name shows to the end of the video",
                  "enable='between(t,80.000,95.000)'" in name_step_list[6], name_step_list[6])
    picture_seconds = f"{95.0 + video_assembly_service.ENDING_HOLD_S:.3f}"
    harness.check("each name picture is a looped input that lasts past the held ending, after the strip and the marker",
                  len(input_files) == 10 and all(input_prefix[path][-1] == picture_seconds for path in input_files[1:]),
                  str(input_files))
    harness.check("each overlay reads its own input", all(f"[{3 + number}:v]" in step
                                                          for number, step in enumerate(name_step_list)),
                  str(name_step_list))


def test_one_stop_or_a_stop_whose_scene_is_not_in_the_video_gives_no_route():
    harness.check("one stop gives no route", _build_overlay(STOPS[:1]) is None)
    # The owner: a video of two parts needs no roadmap. Fix: two stops get no strip; the agenda shows two cards.
    harness.check("two stops give no route", _build_overlay(STOPS[:2]) is None)
    missing = [*STOPS[:2], {"label": "Gone", "scenes": ["s09-not-made"]}]
    harness.check("a stop whose scene is missing gives no route", _build_overlay(missing) is None)
