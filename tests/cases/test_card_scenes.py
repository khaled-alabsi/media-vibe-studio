"""The big-number card and the side-by-side comparison: their limits are refused by name, and both render."""

import json
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image
from PIL import ImageDraw

from support import harness

import config
from models.validation_report import ValidationReport
from schemas.visual_spec import VisualSpec
from services import media_probe_service
from services import scene_render_service
from services import template_data_service
from services import timeline_compile_service

# the renderer runs as its own process; its colours are read here with its folder on the path
sys.path.append(str(config.PLAYBOOK_ROOT / "renderer"))
import theme  # noqa: E402

NUMBER = {"template": "number", "header": "The budget",
          "big_number": {"number": "2,000,000", "label": "tokens a month", "note": "gone by the 4th"},
          "animations": [{"animation": 1, "events": [{"action": "show", "targets": ["number", "label"]}]},
                    {"animation": 2, "events": [{"action": "show", "targets": ["note"]}]}]}
COMPARE = {"template": "compare", "header": "Two ways",
           "comparison": {"left": {"id": "a", "title": "Brother A", "points": [{"id": "a1", "text": "Forty sub-agents"}]},
                          "right": {"id": "b", "title": "Brother B", "points": [{"id": "b1", "text": "A cat game mod"}]}},
           "animations": [{"animation": 1, "events": [{"action": "show", "targets": ["a", "b"]}]},
                     {"animation": 2, "events": [{"action": "show", "targets": ["a1", "b1"]},
                                            {"action": "cross_out", "targets": ["b1"]}]}]}


TABLE = {"template": "table", "header": "Who spent what",
         "table": {"columns": ["Brother", "Tokens"],
                   "rows": [{"id": "max", "cells": ["Max", "1,200,000"]}, {"id": "leo", "cells": ["Leo", "500,000"]}]},
         "animations": [{"animation": 1, "events": [{"action": "show", "targets": ["header", "max"]}]},
                   {"animation": 2, "events": [{"action": "show", "targets": ["leo"]},
                                          {"action": "cross_out", "targets": ["leo"]}]}]}
CODE = {"template": "code", "header": "A loop",
        "code": {"language": "python", "lines": ["for task in backlog:", "", "    spawn(task)"]},
        "animations": [{"animation": 1, "events": [{"action": "show", "targets": ["code", "line1", "line2"]}]},
                  {"animation": 2, "events": [{"action": "show", "targets": ["line3"]},
                                         {"action": "highlight", "targets": ["line3"]}]}]}


HEADLINE = {"template": "headline", "header": "Monday",
            "headlines": [{"id": "h1", "text": "Monday: 2 million tokens"}, {"id": "h2", "text": "Thursday: zero"}],
            "animations": [{"animation": 1, "events": [{"action": "show", "targets": ["h1"]}]},
                      {"animation": 2, "events": [{"action": "show", "targets": ["h2"]}]}]}


BARS = {"template": "bars", "header": "Tokens",
        "bar_chart": {"unit": "tokens", "bars": [{"id": "max", "label": "Max", "amount": 1200000, "amount_label": "1.2M"},
                                                 {"id": "leo", "label": "Leo", "amount": 500000}]},
        "animations": [{"animation": 1, "events": [{"action": "show", "targets": ["max"]}]},
                  {"animation": 2, "events": [{"action": "show", "targets": ["leo"]},
                                         {"action": "highlight", "targets": ["max"]}]}]}


TIMELINE = {"template": "timeline", "header": "A week",
            "milestones": [{"id": "mon", "when": "Monday", "text": "Two million tokens arrive"},
                           {"id": "thu", "when": "Thursday", "text": "Usage limit reached"}],
            "animations": [{"animation": 1, "events": [{"action": "show", "targets": ["mon"]}]},
                      {"animation": 2, "events": [{"action": "show", "targets": ["thu"]},
                                             {"action": "highlight", "targets": ["thu"]}]}]}


def _codes(spec: dict) -> set[str]:
    report = ValidationReport("card")
    template_data_service.build_template_data(VisualSpec.model_validate(spec), 2, report, {})

    return harness.codes(report)


def test_a_number_too_long_to_fit_is_refused():
    too_long = json.loads(json.dumps(NUMBER))
    too_long["big_number"]["number"] ="123,456,789,000"
    harness.check("a 15-character number is refused", "LABEL_TOO_LONG" in _codes(too_long))
    harness.check("the example passes", not _codes(NUMBER))


def test_a_comparison_with_a_shared_id_or_too_many_points_is_refused():
    shared = json.loads(json.dumps(COMPARE))
    shared["comparison"]["right"]["points"][0]["id"] = "a1"
    harness.check("two parts with one id are refused", "SPEC_SCHEMA" in _codes(shared))
    crowded = json.loads(json.dumps(COMPARE))
    crowded["comparison"]["left"]["points"] = [{"id": f"p{n}", "text": "x"} for n in range(4)]
    harness.check("four points on a side are refused", "TOO_MANY_ITEMS" in _codes(crowded))


def _render(spec: dict) -> dict:
    animations = [{"index": index, "start": 1.4 * (index - 1), "end": 1.4 * index - 0.2} for index in (1, 2)]
    timeline, report = timeline_compile_service.compile_timeline(VisualSpec.model_validate(spec),
                                                                 {"slug": "s01-card", "duration": 3.0, "animations": animations},
                                                                 (480, 270), 15)
    harness.check(f"{spec['template']} compiles", report.ok, str(report.as_dict()))
    scene_dir = Path(tempfile.mkdtemp())
    (scene_dir / "timeline.json").write_text(json.dumps(timeline), encoding="utf-8")

    return scene_render_service.render_scene(timeline_path=scene_dir / "timeline.json", scene_dir=scene_dir)


def test_a_table_row_must_have_one_cell_per_column_and_code_lines_must_fit():
    short_row = json.loads(json.dumps(TABLE))
    short_row["table"]["rows"][1]["cells"] = ["Leo"]
    harness.check("a row missing a cell is refused", "SPEC_SCHEMA" in _codes(short_row))
    long_line = json.loads(json.dumps(CODE))
    long_line["code"]["lines"][0] = "x = " + "1 + " * 20
    harness.check("a code line over 60 characters is refused", "LABEL_TOO_LONG" in _codes(long_line))
    harness.check("the examples pass", not _codes(TABLE) and not _codes(CODE))


def test_a_headline_shows_one_phrase_at_a_time():
    long = json.loads(json.dumps(HEADLINE))
    long["headlines"][0]["text"] = "Monday morning the brothers had two million tokens left"
    harness.check("a headline over 40 characters is refused", "LABEL_TOO_LONG" in _codes(long))
    animations = [{"index": index, "start": 1.4 * (index - 1), "end": 1.4 * index - 0.2} for index in (1, 2)]
    timeline, _ = timeline_compile_service.compile_timeline(VisualSpec.model_validate(HEADLINE),
                                                            {"slug": "s01-head", "duration": 3.0, "animations": animations},
                                                            (480, 270), 15)
    scene_dir = Path(tempfile.mkdtemp())
    (scene_dir / "timeline.json").write_text(json.dumps(timeline), encoding="utf-8")
    harness.check("renders", scene_render_service.render_scene(timeline_path=scene_dir / "timeline.json",
                                                               scene_dir=scene_dir)["ok"])
    layout = json.loads((scene_dir / "layout-report.json").read_text(encoding="utf-8"))
    shown = [[text["id"] for text in snapshot["texts"] if text["id"].startswith("item:")]
             for snapshot in layout["snapshots"]]
    harness.check("the second phrase replaces the first", shown == [["item:h1"], ["item:h2"]], str(shown))


def test_a_piece_of_a_code_line_can_be_marked_defect():
    # Defect: the narration named the start, condition and step of one loop header, and the only way to point at
    # each was to split the line over three. Fix: `mark` boxes a piece of a line.
    spec = {"template": "code", "header": "Header", "code": {"language": "js", "lines": ["for (let i = 1; i <= 3; i++) {"]},
            "animations": [{"animation": 1, "events": [{"action": "show", "targets": ["code", "line1"]}]},
                      {"animation": 2, "events": [{"action": "mark", "targets": ["line1"], "text": "i <= 3"}]}]}
    rendered = _render(spec)
    harness.check("a mark renders", rendered["ok"], rendered["error"])
    no_text = json.loads(json.dumps(spec))
    del no_text["animations"][1]["events"][0]["text"]
    animations = [{"index": index, "start": 1.4 * (index - 1), "end": 1.4 * index - 0.2} for index in (1, 2)]
    _, report = timeline_compile_service.compile_timeline(VisualSpec.model_validate(no_text),
                                                          {"slug": "s01-mark", "duration": 3.0, "animations": animations},
                                                          (480, 270), 15)
    harness.check("a mark with no piece is refused", "SPEC_SCHEMA" in harness.codes(report))


def test_a_table_row_can_be_flagged_false_and_still_read_defect():
    # Defect: a check that came out false could only be crossed out, which read as "deleted".
    flagged = json.loads(json.dumps(TABLE))
    flagged["animations"][1]["events"] = [{"action": "show", "targets": ["leo"]}, {"action": "flag", "targets": ["leo"]}]
    rendered = _render(flagged)
    harness.check("a flagged row renders", rendered["ok"], rendered["error"])


def test_a_bar_chart_needs_two_to_six_bars_and_no_negative_value():
    one_bar = json.loads(json.dumps(BARS))
    one_bar["bar_chart"]["bars"] = one_bar["bar_chart"]["bars"][:1]
    harness.check("one bar is refused", "TOO_MANY_ITEMS" in _codes(one_bar))
    negative = json.loads(json.dumps(BARS))
    negative["bar_chart"]["bars"][1]["amount"] = -5
    harness.check("a negative bar is refused", "SPEC_SCHEMA" in _codes(negative))
    harness.check("the example passes", not _codes(BARS))


def test_a_timeline_needs_two_to_six_short_cards():
    single = json.loads(json.dumps(TIMELINE))
    single["milestones"] = single["milestones"][:1]
    harness.check("one card is refused", "TOO_MANY_ITEMS" in _codes(single))
    wordy = json.loads(json.dumps(TIMELINE))
    wordy["milestones"][0]["text"] = "Two million tokens arrive and everyone is very happy about it"
    harness.check("a card over 40 characters is refused", "LABEL_TOO_LONG" in _codes(wordy))
    harness.check("the example passes", not _codes(TIMELINE))


def _measure_luminance(rgb: tuple[float, float, float]) -> float:
    """The relative luminance of an sRGB colour (WCAG 2), 0 for black to 1 for white."""

    linear_list = [channel / 255 / 12.92 if channel / 255 <= 0.04045 else ((channel / 255 + 0.055) / 1.055) ** 2.4
                   for channel in rgb]

    return 0.2126 * linear_list[0] + 0.7152 * linear_list[1] + 0.0722 * linear_list[2]


def test_a_title_over_a_bright_photo_keeps_its_subtitle_readable_defect():
    # Defect: round 10's title card wrote its grey subtitle over a photo of a bright wall, under the veil alone, and it
    # was hard to read.
    # Fix: over a photo, a panel of the background colour comes in behind the title's words; the grey subtitle stands
    # on it at a contrast of at least 4.5 to 1 (WCAG's floor for body text), however bright the photo.
    scene_dir = Path(tempfile.mkdtemp())
    photo_path = scene_dir / "bright-wall.png"
    photo = Image.new("RGB", (1920, 1080), (238, 236, 230))
    ImageDraw.Draw(photo).rectangle((700, 600, 1300, 1000), fill=(250, 250, 250))       # a lit sheet of paper
    photo.save(photo_path)
    timeline = {"scene": "s01-intro", "template": "title", "title": "", "resolution": [480, 270], "fps": 15,
                "duration": 3.0, "animations": [{"index": 1, "start": 0.0, "end": 1.2}, {"index": 2, "start": 1.4, "end": 2.6}],
                "data": {"title": "How TCP Opens a Connection", "subtitle": "Three tiny messages before the page loads",
                         "image": str(photo_path), "credit": ""},
                "events": [{"animation": 1, "action": "show", "targets": ["title", "rule"]},
                           {"animation": 2, "action": "show", "targets": ["subtitle"]}]}
    (scene_dir / "timeline.json").write_text(json.dumps(timeline), encoding="utf-8")
    rendered = scene_render_service.render_scene(timeline_path=scene_dir / "timeline.json", scene_dir=scene_dir)
    harness.check("the title over a photo renders", rendered["ok"], rendered["error"])
    if not rendered["ok"]:
        return
    snapshot = json.loads((scene_dir / "layout-report.json").read_text(encoding="utf-8"))["snapshots"][-1]
    box = next(text["box"] for text in snapshot["texts"] if text["id"].endswith("subtitle"))
    last_still = media_probe_service.extract_frames(video=scene_dir / "video.mp4", seconds=[snapshot["time"]],
                                                    out_dir=scene_dir / "stills", width=480)[0]
    pixel_array = np.asarray(Image.open(last_still).convert("RGB"), dtype=float)
    behind_rgb = np.median(pixel_array[int(box[1]):int(box[3]), int(box[0]):int(box[2])].reshape(-1, 3), axis=0)
    subtitle_rgb = tuple(int(theme.TEXT_MUTED.lstrip("#")[index:index + 2], 16) for index in (0, 2, 4))
    lighter, darker = sorted((_measure_luminance(subtitle_rgb), _measure_luminance(tuple(behind_rgb))), reverse=True)
    contrast = (lighter + 0.05) / (darker + 0.05)
    harness.check("the grey subtitle stands at a contrast of at least 4.5 to 1 against what lies behind it",
                  contrast >= 4.5, f"contrast {contrast:.1f}, behind it RGB {behind_rgb.tolist()}, still {last_still}")


def test_both_cards_render():
    for spec in (NUMBER, COMPARE, TABLE, CODE, BARS, TIMELINE):
        rendered = _render(spec)
        harness.check(f"{spec['template']} renders", rendered["ok"], rendered["error"])
