"""The `chalkboard` template: a teacher writing on a real board in a tall, a wide and a square frame, and the pen sound
that follows each stroke the scene writes live."""

import json
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image
from pydantic import ValidationError

from support import harness

import config
from models.validation_report import ValidationReport
from schemas.visual_spec import SpecEvent
from schemas.visual_spec import VisualSpec
from services import chalkboard_lesson_service
from services import scene_render_service
from services import sound_effect_service
from services import timeline_compile_service
from services import web_template_contract_service

CONTRACT = json.loads((config.WEB_TEMPLATES_DIR / "chalkboard.contract.json").read_text(encoding="utf-8"))
FORMATS = {"tall": (1080, 1920), "wide": (1920, 1080), "square": (1080, 1080)}
ANIMATION_S = 3.0
MIN_WORD_PX = 44.0                                            # a word on a phone is at least this high on the screen
RATE = 24000


def _build_spec(data: dict,
                events: list[dict]) -> dict:
    animation_list = [{"animation": animation, "events": [{key: value for key, value in event.items() if key != "animation"}
                                           for event in events if event["animation"] == animation]}
                 for animation in sorted({event["animation"] for event in events})]

    return {"template": "chalkboard", "header": "Personalpronomen", "web_data": data, "animations": animation_list}


CHARACTER_FACES = {"faces": [{"id": "finn", "face": "young-man-finn", "left": 140, "top": 410, "right": 520, "bottom": 790},
                             {"id": "zoe", "face": "young-woman-zoe", "left": 560, "top": 410, "right": 940, "bottom": 790}],
                   "contentTop": 820}


def _render(spec: dict,
            format_name: str,
            faces: bool = False,
            extra: dict | None = None,
            with_video: bool = False) -> tuple[dict, Path]:
    """Render `spec` in a format and give me the layout report and the scene's folder. Without `with_video` it makes the
    report and the keyframes only, the same report about five times sooner: a case that encoded every frame it never
    read made this file take most of an hour."""

    animation_count = len(spec["animations"])
    animations = [{"index": number, "start": ANIMATION_S * (number - 1), "end": ANIMATION_S * number} for number in range(1, animation_count + 1)]
    timeline, report = timeline_compile_service.compile_timeline(
        VisualSpec.model_validate(spec), {"slug": "s01-chalk", "animations": animations, "duration": ANIMATION_S * animation_count + 0.5},
        FORMATS[format_name], 30)
    assert report.ok, report.render_summary()
    timeline["videoSeed"] = "test-video"
    if faces:
        timeline["characterFaces"] = CHARACTER_FACES
    timeline["layoutOnly"] = not with_video
    timeline.update(extra or {})
    work_dir = Path(tempfile.mkdtemp())
    (work_dir / "timeline.json").write_text(json.dumps(timeline), encoding="utf-8")
    rendered = scene_render_service.render_scene(timeline_path=work_dir / "timeline.json", scene_dir=work_dir)
    assert rendered["ok"], rendered["error"]

    return json.loads((work_dir / "layout-report.json").read_text(encoding="utf-8")), work_dir


def test_the_chalkboard_contract_accepts_its_example_and_refuses_a_cell_that_is_not_there():
    example = CONTRACT["example"]
    report = _check(example["data"], example["events"])
    harness.check("the contract's own example passes its checks", report.ok, report.render_summary())
    broken = _check(example["data"], [{"animation": 1, "action": "write", "targets": ["nobody"]}])
    harness.check("a `write` of a cell the data lacks is refused", "EVENT_TARGET_UNKNOWN" in harness.codes(broken),
                  broken.render_summary())
    arrow = _check(example["data"], [{"animation": 1, "action": "arrow", "targets": ["ich->wir"]}])
    harness.check("an arrow is named from->to", arrow.ok, arrow.render_summary())


def _check(data: dict,
           events: list[dict]):
    report = ValidationReport(subject="chalkboard")
    web_template_contract_service.check_scene("chalkboard", data, events, report)

    return report


def test_each_format_shows_the_board_with_large_words_inside_the_frame():
    example = CONTRACT["example"]
    spec = _build_spec(example["data"], example["events"])
    for format_name, (width, height) in FORMATS.items():
        layout, _ = _render(spec, format_name)
        texts = layout["snapshots"][-1]["texts"]
        outside = [text["id"] for text in texts if text["box"][0] < 0 or text["box"][1] < 0
                   or text["box"][2] > width or text["box"][3] > height]
        harness.check(f"{format_name}: no word is cut off by the frame", not outside, str(outside))
        small = [f"{text['id']} {text['screenLineHeightPx']}" for text in texts
                 if text["id"].startswith(("cell:", "sentence:", "title")) and text["screenLineHeightPx"] < MIN_WORD_PX * 1.2]
        harness.check(f"{format_name}: the words are large enough for a phone", not small, str(small))
        harness.check(f"{format_name}: the title and every cell are on the board",
                      {"title", "cell:ich", "cell:du", "cell:wir", "sentence:sum"} <= {text["id"] for text in texts},
                      str([text["id"] for text in texts]))
        # no two words stand on each other
        boxes = {text["id"]: text["box"] for text in texts}
        crossed = [(first, second) for first in boxes for second in boxes if first < second
                   and min(boxes[first][2], boxes[second][2]) - max(boxes[first][0], boxes[second][0]) > 4
                   and min(boxes[first][3], boxes[second][3]) - max(boxes[first][1], boxes[second][1]) > 4]
        harness.check(f"{format_name}: no two words overlap", not crossed, str(crossed))


def test_eight_words_each_on_its_own_row_stand_in_order_inside_the_frame_defect():
    # Defect (round 21's open item "rows stop at 4"): a board holds 8 things, but a thing's row stopped at 4, so a person who
    # wanted each word on its own row could not. Fix: the rows go up to 8; the board draws them in order, all inside the frame.
    words = ["eins", "zwei", "drei", "vier", "fünf", "sechs", "sieben", "acht"]
    data = {"cells": [{"id": f"w{number}", "text": word, "stage": number} for number, word in enumerate(words, start=1)]}
    events = [{"animation": 1, "action": "write", "targets": [f"w{number}" for number in range(1, 9)]}]
    for format_name, (width, height) in FORMATS.items():
        layout, _ = _render(_build_spec(data, events), format_name)
        boxes = {text["id"]: text["box"] for text in layout["snapshots"][-1]["texts"] if text["id"].startswith("cell:")}
        harness.check(f"{format_name}: all eight words are drawn", len(boxes) == 8, str(sorted(boxes)))
        outside = [name for name, box in boxes.items() if box[0] < 0 or box[1] < 0 or box[2] > width or box[3] > height]
        harness.check(f"{format_name}: no word is cut off by the frame", not outside, str(outside))
        axis = 0 if width > height else 1      # a wide board sets its rows from left to right, a tall or square one from the top down
        starts = [boxes.get(f"cell:w{number}", [0, 0, 0, 0])[axis] for number in range(1, 9)]
        harness.check(f"{format_name}: row 1 comes first and row 8 last", starts == sorted(starts), str(starts))


FULL_BOARD_DATA = {"underline": "yellow", "title_written": False,
                   "cells": [{"id": "ich", "text": "ich", "note": "I", "frame": "box", "stage": 1},
                             {"id": "du", "text": "du", "note": "you, one friend", "frame": "box", "stage": 1},
                             {"id": "wir", "text": "wir", "note": "we", "frame": "box", "colour": "yellow", "stage": 2},
                             {"id": "plural", "text": "Plural", "note": "more than one", "frame": "box", "colour": "blue", "stage": 3},
                             {"id": "ihr", "text": "ihr", "note": "you all", "frame": "box", "colour": "blue", "stage": 3}],
                   "sentences": [{"id": "s1", "text": "Anna is tired. She is tired.", "underline": "pink"},
                                 {"id": "s2", "text": "ich + du = wir", "underline": "pink"}]}
MIN_TAUGHT_WORD_PX = 90.0                                     # a taught word in the 1080 x 1920 frame is never written smaller
# under two large faces eight words, their meanings and three sentences share the 680 px down to the band a phone's player covers
# (page_kit.js, TALL_CONTENT_BOTTOM_MARGIN_PX 420): measured 72 px
MIN_TAUGHT_WORD_UNDER_FACES_PX = 70.0


def test_a_full_board_shrinks_its_sentences_and_gaps_first_and_a_taught_word_stays_the_largest_text():
    events = [{"animation": 1, "action": "write", "targets": ["wir"]}, {"animation": 2, "action": "write", "targets": ["s2"]}]
    layout, _ = _render(_build_spec(FULL_BOARD_DATA, events), "tall")
    texts = {text["id"]: text for text in layout["snapshots"][-1]["texts"]}
    words = {name: text["screenLineHeightPx"] for name, text in texts.items() if name.startswith("cell:")}
    notes = {name: text["screenLineHeightPx"] for name, text in texts.items() if name.startswith("note:")}
    sentences = {name: text["screenLineHeightPx"] for name, text in texts.items() if name.startswith("sentence:")}
    harness.check("every taught word is at least 90 px tall with three stages and two sentences on the board",
                  min(words.values()) >= MIN_TAUGHT_WORD_PX, str(words))
    harness.check("every sentence is smaller than every taught word", max(sentences.values()) < min(words.values()),
                  f"{sentences} vs {words}")
    harness.check("every meaning is smaller than its word and about half of it",
                  all(0.35 * words["cell:" + name[5:]] <= size <= 0.65 * words["cell:" + name[5:]] for name, size in notes.items()),
                  f"{notes} vs {words}")
    boxes = {name: text["box"] for name, text in texts.items()}
    crossed = [(first, second) for first in boxes for second in boxes if first < second
               and min(boxes[first][2], boxes[second][2]) - max(boxes[first][0], boxes[second][0]) > 4
               and min(boxes[first][3], boxes[second][3]) - max(boxes[first][1], boxes[second][1]) > 4]
    harness.check("on the full board no two words overlap and none is cut off by the frame",
                  not crossed and all(box[0] >= 0 and box[1] >= 0 and box[2] <= 1080 and box[3] <= 1920 for box in boxes.values()),
                  str(crossed))


FOUR_STAGE_DATA = {"title_written": False, "underline": "yellow",
                   "cells": [{"id": "ich", "text": "ich", "note": "I", "frame": "box", "stage": 1},
                             {"id": "du", "text": "du", "note": "you", "frame": "box", "stage": 1},
                             {"id": "wir", "text": "wir", "note": "we", "frame": "circle", "colour": "yellow", "stage": 2},
                             {"id": "plural", "text": "Plural", "colour": "soft", "stage": 3},
                             {"id": "ihr", "text": "ihr", "note": "you all", "frame": "box", "colour": "blue", "stage": 3},
                             {"id": "er", "text": "er", "note": "he", "stage": 4},
                             {"id": "sie", "text": "sie", "note": "she", "stage": 4},
                             {"id": "es", "text": "es", "note": "it", "stage": 4, "mark": "yellow"}],
                   "sentences": [{"id": "anna", "text": "Anna is tired. She is tired.", "colour": "soft"},
                                 {"id": "sum", "text": "ich + du = wir", "underline": "pink"}]}


def _crossings(texts: dict) -> list:
    boxes = {name: text["box"] for name, text in texts.items()}

    return [(first, second) for first in boxes for second in boxes if first < second
            and min(boxes[first][2], boxes[second][2]) - max(boxes[first][0], boxes[second][0]) > 2
            and min(boxes[first][3], boxes[second][3]) - max(boxes[first][1], boxes[second][1]) > 2]


def test_four_stages_with_two_or_three_sentences_fit_the_board_with_nothing_laid_on_another_item():
    three = {**FOUR_STAGE_DATA, "sentences": FOUR_STAGE_DATA["sentences"] + [{"id": "practice", "text": "___ lernen Deutsch", "underline": "white"}]}
    for name, data in (("two sentences", FOUR_STAGE_DATA), ("three sentences", three)):
        events = [{"animation": 1, "action": "write", "targets": ["er", "sie", "es"]}, {"animation": 2, "action": "mark", "targets": ["ihr"]}]
        layout, _ = _render(_build_spec(data, events), "tall")
        texts = {text["id"]: text for text in layout["snapshots"][-1]["texts"]}
        harness.check(f"{name}: no two words overlap", not _crossings(texts), str(_crossings(texts)))
        harness.check(f"{name}: every taught word is at least 90 px tall",
                      min(text["screenLineHeightPx"] for key, text in texts.items() if key.startswith("cell:")) >= MIN_TAUGHT_WORD_PX)
        sentences = sorted((text["box"] for key, text in texts.items() if key.startswith("sentence:")), key=lambda box: box[1])
        gaps = [second[1] - first[3] for first, second in zip(sentences, sentences[1:])]
        harness.check(f"{name}: stacked sentences have a gap between them", all(gap >= 8 for gap in gaps), str(gaps))
        notes_bottom = max(text["box"][3] for key, text in texts.items() if key.startswith("note:"))
        harness.check(f"{name}: the meanings stand clear of the first sentence", sentences[0][1] - notes_bottom >= 20,
                      f"{sentences[0][1]} vs {notes_bottom}")
        harness.check(f"{name}: nothing is cut off by the frame",
                      all(text["box"][0] >= 0 and text["box"][2] <= 1080 and text["box"][3] <= 1920 for text in texts.values()))


def test_under_the_faces_of_two_characters_the_board_puts_stages_side_by_side_and_lays_nothing_on_another_item():
    for count in (2, 3):
        sentences = FOUR_STAGE_DATA["sentences"] + [{"id": "practice", "text": "___ lernen Deutsch", "underline": "white"}][:count - 2]
        data = {**FOUR_STAGE_DATA, "sentences": sentences}
        events = [{"animation": 1, "action": "write", "targets": ["er", "sie", "es"]}, {"animation": 2, "action": "mark", "targets": ["es"]}]
        layout, _ = _render(_build_spec(data, events), "tall", faces=True)
        texts = {text["id"]: text for text in layout["snapshots"][-1]["texts"]}
        under = {key: text for key, text in texts.items() if key != "title"}
        harness.check(f"{count} sentences under the faces: no two words overlap", not _crossings(texts), str(_crossings(texts)))
        harness.check(f"{count} sentences under the faces: everything stands under the faces' row",
                      all(text["box"][1] >= 820 for text in under.values()), str(min(text["box"][1] for text in under.values())))
        smallest_word = min(text["screenLineHeightPx"] for key, text in texts.items() if key.startswith("cell:"))
        largest_other = max(text["screenLineHeightPx"] for key, text in texts.items() if key.startswith(("note:", "sentence:")))
        harness.check(f"{count} sentences under the faces: every taught word is at least 70 px tall and a third larger than the rest",
                      smallest_word >= MIN_TAUGHT_WORD_UNDER_FACES_PX and smallest_word >= 4 / 3 * largest_other,
                      f"{smallest_word:.0f} px, the largest other writing {largest_other:.0f} px")
        harness.check(f"{count} sentences under the faces: nothing is cut off by the frame",
                      all(text["box"][0] >= 0 and text["box"][2] <= 1080 and text["box"][3] <= 1920 for text in texts.values()))


def _owner_boxes(strokes: list[dict]) -> dict:
    """The box of everything the hand wrote for each piece (`cell:er`, `note:er`, `mark:er`, `frame:er`), in board pixels."""

    boxes: dict = {}
    for stroke in strokes:
        box = boxes.setdefault(stroke["owner"], list(stroke["box"]))
        boxes[stroke["owner"]] = [min(box[0], stroke["box"][0]), min(box[1], stroke["box"][1]),
                                  max(box[2], stroke["box"][2]), max(box[3], stroke["box"][3])]

    return boxes


def _mark_crossings(boxes: dict, ids: list[str]) -> list:
    """Every mark whose box meets another piece's box, its own word, frame and meaning excepted."""

    found = []
    for name in ids:
        ring = boxes["mark:" + name]
        for other, box in boxes.items():
            if other == "mark:" + name or other.startswith("title"):
                continue
            kind, _, owner = other.partition(":")
            if owner == name and kind in ("cell", "frame"):
                continue                                       # the ring goes round its own word and frame
            if min(ring[2], box[2]) - max(ring[0], box[0]) > 1 and min(ring[3], box[3]) - max(ring[1], box[1]) > 1:
                found.append(("mark:" + name, other))

    return found


def test_a_mark_never_crosses_another_word_a_meaning_or_another_mark_in_a_packed_row():
    row = {"title_written": False, "underline": "yellow",
           "cells": [{"id": "er", "text": "er", "note": "he", "stage": 1}, {"id": "sie", "text": "sie", "note": "she", "stage": 1},
                     {"id": "es", "text": "es", "note": "it", "stage": 1}]}
    ids = ["er", "sie", "es"]
    events = [{"animation": 1, "action": "write", "targets": ids}, {"animation": 2, "action": "mark", "targets": ids}]
    layout, _ = _render(_build_spec(row, events), "tall")
    boxes = _owner_boxes(layout["penStrokes"])
    harness.check("a row of three words: every mark was written", all("mark:" + name in boxes for name in ids), str(list(boxes)))
    harness.check("a row of three words: no mark crosses another word, meaning or mark", not _mark_crossings(boxes, ids),
                  str(_mark_crossings(boxes, ids)))
    full = {**FOUR_STAGE_DATA, "sentences": FOUR_STAGE_DATA["sentences"] + [{"id": "practice", "text": "___ lernen Deutsch", "underline": "white"}]}
    ids = [cell["id"] for cell in full["cells"]]
    events = [{"animation": 1, "action": "write", "targets": ids}, {"animation": 2, "action": "mark", "targets": ids}]
    layout, _ = _render(_build_spec(full, events), "tall", faces=True)
    boxes = _owner_boxes(layout["penStrokes"])
    harness.check("all eight words marked under the faces: no mark crosses another word, meaning or mark",
                  not _mark_crossings(boxes, ids), str(_mark_crossings(boxes, ids)))
    notes = {name: box for name, box in boxes.items() if name.startswith("note:")}
    harness.check("every mark stays above its own meaning",
                  all(boxes["mark:" + name[5:]][3] <= box[1] + 2 for name, box in notes.items()), str(notes))


MATRIX_SUM_DATA = {"title_written": True, "underline": "yellow",
                   "cells": [{"id": "a_left", "math": "\\begin{pmatrix} 1 & 2 \\\\ 3 & 4 \\end{pmatrix}", "stage": 1},
                             {"id": "a_right", "math": "+ \\begin{pmatrix} 5 & 6 \\\\ 7 & 8 \\end{pmatrix}", "stage": 1},
                             {"id": "a_tl", "math": "1 + 5 = 6", "stage": 2}, {"id": "a_tr", "math": "2 + 6 = 8", "stage": 2},
                             {"id": "a_bl", "math": "3 + 7 = 10", "stage": 3}, {"id": "a_br", "math": "4 + 8 = 12", "stage": 3},
                             {"id": "a_sum", "math": "= \\begin{pmatrix} 6 & 8 \\\\ 10 & 12 \\end{pmatrix}", "stage": 4, "mark": "yellow"}]}


def test_two_sums_in_a_row_keep_a_clear_gap_and_a_formulas_mark_never_crosses_it():
    ids = [cell["id"] for cell in MATRIX_SUM_DATA["cells"]]
    events = [{"animation": 1, "action": "write", "targets": ids}, {"animation": 2, "action": "mark", "targets": ["a_sum"]}]
    layout, _ = _render(_build_spec(MATRIX_SUM_DATA, events), "tall")
    boxes = _owner_boxes(layout["penStrokes"])
    for left, right in (("a_tl", "a_tr"), ("a_bl", "a_br")):
        gap = boxes["cell:" + right][0] - boxes["cell:" + left][2]
        height = boxes["cell:" + left][3] - boxes["cell:" + left][1]
        harness.check(f"{left} and {right}: the gap between the two sums is at least the height of their writing",
                      gap >= height, f"gap {gap:.0f} px, writing {height:.0f} px high")
    mark, matrix = boxes["mark:a_sum"], boxes["cell:a_sum"]
    harness.check("the mark of a matrix goes round it or under its bottom row, never through it",
                  mark[1] >= matrix[3] - 4 or (mark[1] < matrix[1] and mark[3] > matrix[3]), f"mark {mark} matrix {matrix}")



def test_a_times_sign_is_drawn_as_a_small_cross_never_as_the_letter_x():
    # Defect: the board's handwriting drew "\\times" as an x as tall as the digits; a reviewer read "3 x 2 = 6" as
    # the letter x. Fix: the sign is two short crossing strokes on the formula's middle line, smaller than a digit.
    data = {"title_written": True, "cells": [{"id": "t_mul", "math": "3 \\times 2 = 6", "stage": 1}]}
    layout, _ = _render(_build_spec(data, [{"animation": 1, "action": "write", "targets": ["t_mul"]}]), "tall")
    strokes = [stroke for stroke in layout["penStrokes"] if stroke["owner"] == "cell:t_mul"]
    lines = [stroke for stroke in strokes if stroke["kind"] == "line"]
    harness.check("the times sign is two crossing strokes", len(lines) == 2, str([(s["kind"], s["box"]) for s in strokes]))
    cell = _owner_boxes(strokes)["cell:t_mul"]
    if len(lines) == 2:
        cross_high = max(line["box"][3] for line in lines) - min(line["box"][1] for line in lines)
        digits_high = cell[3] - cell[1]
        harness.check("the cross is smaller than the digits", cross_high < 0.6 * digits_high,
                      f"cross {cross_high} px, writing {digits_high} px")

SIGN_CELLS = {"s_div": ("12 \\div 4 = 3", 3), "s_dot": ("2 \\cdot 3 \\pm 1", 4), "s_pi": ("A = \\pi r^{2}", 3),
              "s_cmp": ("x \\le 5 \\neq y - 1", 6), "s_sum": ("\\sum_{i=1}^{n} i", 1), "s_int": ("\\int_{0}^{1} x \\, dx", 1),
              "s_root": ("\\sqrt[3]{8} \\approx 2", 3), "s_lim": ("\\lim_{x \\to \\infty} \\theta", 4)}


def test_every_maths_sign_the_board_takes_is_drawn_in_chalk_defect():
    # Defect: the pen font has no ÷, ·, ±, minus, <, ≤, ≠, ≈, ∞, Greek letter, sum or integral sign; the board wrote
    # "÷", "·" and "±" (promised by its contract) as nothing, and \pi or \le as the letters "pi", "le". Fix: every such
    # sign is drawn as chalk strokes, a sum's and a limit's bounds stand above and below it, a root takes its index.
    data = {"title_written": True,
            "cells": [{"id": cell_id, "math": math, "stage": 1 + index // 2} for index, (cell_id, (math, _)) in enumerate(SIGN_CELLS.items())]}
    events = [{"animation": 1 + index // 2, "action": "write", "targets": [cell_id]} for index, cell_id in enumerate(SIGN_CELLS)]
    report = _check(data, events)
    harness.check("a board of every sign passes its checks", report.ok, report.render_summary())
    layout, _ = _render(_build_spec(data, events), "tall")
    for cell_id, (math, drawn_lines) in SIGN_CELLS.items():
        lines = [stroke for stroke in layout["penStrokes"] if stroke["owner"] == f"cell:{cell_id}" and stroke["kind"] == "line"]
        harness.check(f"`{math}` draws its signs in chalk ({drawn_lines} lines at least)", len(lines) >= drawn_lines,
                      f"{len(lines)} lines")
    sum_strokes = [stroke for stroke in layout["penStrokes"] if stroke["owner"] == "cell:s_sum"]
    sum_sign = next((stroke for stroke in sum_strokes if stroke["kind"] == "line"), None)
    letters = [stroke for stroke in sum_strokes if stroke["kind"] != "line"]
    if sum_sign:
        above = [stroke for stroke in letters if stroke["box"][3] <= sum_sign["box"][1] + 2]
        below = [stroke for stroke in letters if stroke["box"][1] >= sum_sign["box"][3] - 2]
        harness.check("a sum's bounds stand above and below its sign", bool(above) and bool(below),
                      f"sign {sum_sign['box']}, letters {[stroke['box'] for stroke in letters]}")


def test_a_roots_bar_stands_clear_above_a_tall_digit_defect():
    # Defect: in "\\sqrt{9} = 3" the root's bar touched the 9: the layout counted every glyph as 0.75 of the size
    # above the line, while the pen font's 9 reaches 0.80, a b 0.86 and an i's dot 0.90. Fix: a text is as tall as
    # its tallest glyph, so a root's bar, a bound and a fraction's bar keep their gap over a 9 or a b.
    data = {"title_written": True, "cells": [{"id": "r9", "math": "\\sqrt{9} = 3", "stage": 1}]}
    layout, _ = _render(_build_spec(data, [{"animation": 1, "action": "write", "targets": ["r9"]}]), "tall")
    strokes = [stroke for stroke in layout["penStrokes"] if stroke["owner"] == "cell:r9"]
    sign = min((stroke for stroke in strokes if stroke["kind"] == "line"), key=lambda stroke: stroke["box"][1], default=None)
    nine = min((stroke for stroke in strokes if stroke["kind"] != "line"), key=lambda stroke: stroke["box"][0], default=None)
    harness.check("the root is drawn with its sign and its 9", sign is not None and nine is not None, str([s["box"] for s in strokes]))
    if sign and nine:
        gap, high = nine["box"][1] - sign["box"][1], nine["box"][3] - nine["box"][1]
        harness.check("the bar stands at least a fifth of the 9's height above it", gap >= 0.18 * high,
                      f"bar top {sign['box'][1]:.0f}, 9 top {nine['box'][1]:.0f}, 9 {high:.0f} px high")


def test_a_long_worked_line_never_shrinks_the_sum_sign_above_it_defect():
    # Defect: a sum written above `= 1 + 2 + 3 + 4` stood about 180 px tall in a 1920 px frame over an empty board: the
    # board writes its cells at the size the widest line fits, and only a row of several sums could be written smaller
    # on its own. Fix: a row of one formula may be written smaller alone too, so the sign keeps a size a phone shows.
    data = {"title_written": True, "cells": [{"id": "sum", "math": "\\sum_{i=1}^{4} i", "stage": 1},
                                             {"id": "adds", "math": "= 1 + 2 + 3 + 4", "stage": 2},
                                             {"id": "total", "math": "= 10", "stage": 3}]}
    events = [{"animation": 1, "action": "write", "targets": ["sum"]}, {"animation": 2, "action": "write", "targets": ["adds"]},
              {"animation": 3, "action": "write", "targets": ["total"]}]
    layout, _ = _render(_build_spec(data, events), "tall")
    # the sigma is four straight strokes that start at its left edge; the `1` of `i=1` is straight strokes too, further right
    lines = [stroke for stroke in layout["penStrokes"] if stroke["owner"] == "cell:sum" and stroke["kind"] == "line"]
    harness.check("the sum sign is drawn", bool(lines))
    if lines:
        left = min(stroke["box"][0] for stroke in lines)
        sign = [stroke["box"] for stroke in lines if stroke["box"][0] <= left + 10]
        high = max(box[3] for box in sign) - min(box[1] for box in sign)
        # measured in the area clear of a phone's player: 169 px with the fix, 164 px when the long line set the sum's size
        harness.check("the sum sign stands at least 167 px tall", high >= 167, f"{high:.0f} px, strokes {sign}")


def test_a_ring_round_a_formula_holds_its_bounds_defect():
    # Defect: the ring marking a sum crossed the `i=1` under it: a ring may leave a word's bare corners outside, and a
    # formula's bounds stand in those corners. Fix: a ring round a formula holds its box's corners.
    data = {"title_written": True, "cells": [{"id": "sum", "math": "\\sum_{i=1}^{4} i", "mark": "yellow", "stage": 1},
                                             {"id": "adds", "math": "= 1 + 2 + 3 + 4", "stage": 2}]}
    events = [{"animation": 1, "action": "write", "targets": ["sum"]}, {"animation": 2, "action": "mark", "targets": ["sum"]},
              {"animation": 3, "action": "write", "targets": ["adds"]}]
    layout, _ = _render(_build_spec(data, events), "tall")
    boxes = _owner_boxes(layout["penStrokes"])
    ring, cell = boxes.get("mark:sum"), boxes.get("cell:sum")
    harness.check("the sum and its ring are drawn", bool(ring) and bool(cell), str(sorted(boxes)))
    if ring and cell:
        cx, cy, rx, ry = (ring[0] + ring[2]) / 2, (ring[1] + ring[3]) / 2, (ring[2] - ring[0]) / 2, (ring[3] - ring[1]) / 2
        harness.check("the mark is a ring round the sum, not an underline", ry > 0.4 * (cell[3] - cell[1]), f"ring {ring} sum {cell}")
        strokes = [stroke["box"] for stroke in layout["penStrokes"] if stroke["owner"] == "cell:sum"]
        # each stroke's corners, pulled in by the hand's wobble (a few px), lie inside the ellipse
        outside = [box for box in strokes for x, y in ((box[0] + 4, box[1] + 4), (box[2] - 4, box[1] + 4), (box[0] + 4, box[3] - 4), (box[2] - 4, box[3] - 4))
                   if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 > 1.0]
        harness.check("every stroke of the sum, its bounds too, stands inside the ring", not outside, f"ring {ring}, outside {outside}")


def test_a_circle_round_a_matrix_holds_its_brackets_defect():
    # Defect: the yellow circle the owner put round a sum matrix cut through the matrix's two tall brackets, because the
    # circle was only 1.25 times the formula's height. Fix: a circle round a formula is as large as the ellipse that
    # holds the formula's box corners (about 1.42 times its width and height).
    sum_matrix = "\\begin{pmatrix} 6 & 8 \\\\ 10 & 12 \\end{pmatrix}"
    data = {"cells": [{"id": "sum", "math": sum_matrix, "note": "A + B", "frame": "circle", "colour": "yellow", "stage": 1}]}
    events = [{"animation": 1, "action": "write", "targets": ["sum"]}]
    layout, _ = _render(_build_spec(data, events), "tall")
    boxes = _owner_boxes(layout["penStrokes"])
    frame, cell = boxes.get("frame:sum"), boxes.get("cell:sum")
    harness.check("the matrix and its circle are drawn", bool(frame) and bool(cell), str(sorted(boxes)))
    if frame and cell:
        cx, cy, rx, ry = (frame[0] + frame[2]) / 2, (frame[1] + frame[3]) / 2, (frame[2] - frame[0]) / 2, (frame[3] - frame[1]) / 2
        strokes = [stroke["box"] for stroke in layout["penStrokes"] if stroke["owner"] == "cell:sum"]
        # each stroke's corners, pulled in by the hand's wobble (a few px), lie inside the circle's ellipse
        outside = [box for box in strokes for x, y in ((box[0] + 4, box[1] + 4), (box[2] - 4, box[1] + 4), (box[0] + 4, box[3] - 4), (box[2] - 4, box[3] - 4))
                   if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 > 1.0]
        harness.check("every stroke of the matrix, its brackets too, stands inside the circle", not outside,
                      f"circle {frame}, outside {outside}")


def test_a_comma_after_a_fraction_stands_at_its_foot_defect():
    # Defect: in `1/10, 1/100` the comma stood on the row's line, beside the top of the fraction's bottom number, and
    # read as a prime (`10'`). Fix: a comma after a fraction is written at the fraction's foot.
    data = {"title_written": True, "cells": [{"id": "vals", "math": "\\frac{1}{10}, \\frac{1}{100}", "stage": 1}]}
    layout, _ = _render(_build_spec(data, [{"animation": 1, "action": "write", "targets": ["vals"]}]), "tall")
    strokes = [stroke for stroke in layout["penStrokes"] if stroke["owner"] == "cell:vals"]
    # a fraction's bar is a flat line; the pen draws the digit 1 as lines too, so a bar is told apart by its shape
    bars = sorted((stroke for stroke in strokes if stroke["kind"] == "line"
                   and stroke["box"][2] - stroke["box"][0] > 3 * (stroke["box"][3] - stroke["box"][1])), key=lambda stroke: stroke["box"][0])
    harness.check("both fractions' bars are drawn", len(bars) == 2, str([(s["kind"], s["box"]) for s in strokes]))
    if len(bars) == 2:
        bar, second = bars
        # the comma is the stroke between the first bar's right end and the second bar's left end
        comma = [stroke for stroke in strokes if stroke["kind"] != "line" and stroke["box"][0] >= bar["box"][2] - 2
                 and stroke["box"][2] <= second["box"][0] + 2]
        lowest_digit = max(stroke["box"][3] for stroke in strokes if stroke["box"][1] > bar["box"][3]
                           and stroke["box"][0] >= bar["box"][0] - 2 and stroke["box"][2] <= bar["box"][2] + 2)
        harness.check("a comma follows the first fraction", bool(comma), str([(s["kind"], s["box"]) for s in strokes]))
        if comma:
            harness.check("the comma stands at the fraction's foot, never beside its bottom number's top",
                          comma[0]["box"][1] >= lowest_digit - 0.5 * (lowest_digit - bar["box"][3]),
                          f"comma {comma[0]['box']}, bar {bar['box']}, bottom number reaches {lowest_digit}")


HARD_SIGN_CELLS = {"h_calc": r"\partial \nabla \forall \exists \oint", "h_sets": r"\in \notin \subset \subseteq \cup \cap \emptyset",
                   "h_logic": r"\Rightarrow \iff \neg \equiv \sim \mapsto", "h_greek": r"\epsilon \delta \rho \tau \psi \eta \Omega \Gamma",
                   "h_marks": r"\vec{v} \hat{x} \bar{x} \|v\| f'"}


def test_every_sign_of_calculus_sets_logic_and_greek_is_drawn_in_chalk_never_spelled_defect():
    # Defect: the owner asked for "very complex mathematical support"; the board wrote \partial as the word "partial",
    # and had no sign for a set, an arrow of logic, a norm, a prime or eight more Greek letters. Fix: each one is drawn
    # as chalk strokes, so a cell of only signs holds no written letters at all.
    data = {"title_written": True,                                      # a board holds 4 stages: the last two cells share one
            "cells": [{"id": cell_id, "math": math, "stage": min(4, 1 + index)} for index, (cell_id, math) in enumerate(HARD_SIGN_CELLS.items())]}
    events = [{"animation": 1 + index, "action": "write", "targets": [cell_id]} for index, cell_id in enumerate(HARD_SIGN_CELLS)]
    layout, _ = _render(_build_spec(data, events), "tall")
    for cell_id, math in HARD_SIGN_CELLS.items():
        strokes = [stroke for stroke in layout["penStrokes"] if stroke["owner"] == f"cell:{cell_id}"]
        letters = [stroke for stroke in strokes if stroke["kind"] != "line"]
        allowed = 0 if cell_id != "h_marks" else 10                    # v, x, x, v, f: the letters the marks stand on, 1 or 2 strokes each
        harness.check(f"`{math}` is drawn in chalk, never spelled out", strokes and len(letters) <= allowed,
                      f"{len(strokes)} strokes, {len(letters)} written letters")


def test_a_bracket_after_left_is_as_tall_as_the_fraction_it_holds_defect():
    # Defect: `\lim (1 + \frac{1}{n})^{n}` wrote its brackets as letters, half as tall as the fraction inside them. Fix:
    # `\left( ... \right)` draws each bracket as tall as what it holds; `cases` draws a brace, `vmatrix` two bars.
    data = {"title_written": True, "cells": [{"id": "lim", "math": r"\left(1 + \frac{1}{n}\right)^{n}", "stage": 1},
                                             {"id": "det", "math": r"\begin{vmatrix} a & b \\ c & d \end{vmatrix}", "stage": 2},
                                             {"id": "cases", "math": r"\begin{cases} x & x \ge 0 \\ -x & x < 0 \end{cases}", "stage": 3}]}
    events = [{"animation": 1, "action": "write", "targets": ["lim"]}, {"animation": 2, "action": "write", "targets": ["det"]},
              {"animation": 3, "action": "write", "targets": ["cases"]}]
    layout, _ = _render(_build_spec(data, events), "tall")
    strokes = [stroke for stroke in layout["penStrokes"] if stroke["owner"] == "cell:lim"]
    flat = [stroke for stroke in strokes if stroke["kind"] == "line" and stroke["box"][2] - stroke["box"][0] > 3 * (stroke["box"][3] - stroke["box"][1])]
    tall = sorted((stroke for stroke in strokes if stroke["kind"] == "line"), key=lambda stroke: stroke["box"][1] - stroke["box"][3])[:2]
    harness.check("the fraction's bar and two brackets are drawn", bool(flat) and len(tall) == 2, str([(s["kind"], s["box"]) for s in strokes]))
    if flat and len(tall) == 2:
        bar = flat[0]["box"]                                            # the fraction: what stands over its bar's width
        fraction = [stroke["box"] for stroke in strokes if stroke["box"][0] >= bar[0] - 2 and stroke["box"][2] <= bar[2] + 2]
        fraction_high = max(box[3] for box in fraction) - min(box[1] for box in fraction)
        for bracket in tall:
            harness.check("each bracket is at least as tall as the fraction", bracket["box"][3] - bracket["box"][1] >= 0.9 * fraction_high,
                          f"bracket {bracket['box']}, fraction {fraction_high:.0f} px high")
    for cell_id, wanted in (("det", 2), ("cases", 1)):
        cell = [stroke for stroke in layout["penStrokes"] if stroke["owner"] == f"cell:{cell_id}"]
        whole = max(stroke["box"][3] for stroke in cell) - min(stroke["box"][1] for stroke in cell)
        sides = [stroke for stroke in cell if stroke["kind"] == "line" and stroke["box"][3] - stroke["box"][1] >= 0.8 * whole]
        harness.check(f"`{cell_id}` stands between {wanted} tall side stroke(s)", len(sides) == wanted, f"{len(sides)} of {len(cell)} strokes, {whole:.0f} px high")


def test_a_plot_draws_its_axes_points_lines_and_cluster_rings_in_their_chalk_defect():
    # Defect: the owner asked the board to draw diagrams (a scatter plot, clusters, 2D and 3D axes, points joined by
    # lines); a cell could hold only a word or a formula. Fix: a cell's `plot` is drawn as chalk strokes: two axes with
    # their arrow heads, a dot for each point, a line through named points, a ring round each cluster in its colour.
    plot = {"x": [0, 6], "y": [0, 6], "ticks": False,
            "points": [{"at": [1, 1], "name": "A", "group": "g"}, {"at": [2, 1], "group": "g"}, {"at": [5, 4], "name": "B"}],
            "lines": [{"through": ["A", "B"], "colour": "pink"}], "clusters": [{"group": "g", "colour": "yellow"}]}
    space = {"axes": "3d", "points": [{"at": [2, 3, 4], "name": "P"}], "lines": [{"through": [[0, 0, 0], "P"], "arrow": True}]}
    data = {"title_written": True, "cells": [{"id": "plot", "plot": plot, "stage": 1}, {"id": "space", "plot": space, "stage": 2}]}
    events = [{"animation": 1, "action": "write", "targets": ["plot"]}, {"animation": 2, "action": "write", "targets": ["space"]}]
    report = _check(data, events)
    harness.check("a board with a plot passes its checks", report.ok, report.render_summary())
    layout, _ = _render(_build_spec(data, events), "tall")
    strokes = [stroke for stroke in layout["penStrokes"] if stroke["owner"] == "cell:plot"]
    colours = [stroke.get("colour") or stroke.get("colourName") for stroke in strokes]
    box = _owner_boxes(layout["penStrokes"]).get("cell:plot")
    harness.check("the plot is drawn as a large picture, not a word", box is not None and box[2] - box[0] >= 380 and box[3] - box[1] >= 300, str(box))
    # 2 axes, 2 arrow heads, 3 points of 2 strokes each, 1 line, 1 ring, and the names A, B, x, y
    harness.check("every part of the plot is drawn", len(strokes) >= 2 + 2 + 6 + 1 + 1 + 4, f"{len(strokes)} strokes")
    harness.check("the line and the cluster's ring are in their own chalk", "pink" in colours and "yellow" in colours, str(sorted(set(map(str, colours)))))
    space_strokes = [stroke for stroke in layout["penStrokes"] if stroke["owner"] == "cell:space"]
    # 3 axes, 3 arrow heads, 3 guide lines, 2 dot strokes, the vector and its head, and the names x, y, z, P
    harness.check("the 3D plot draws its three axes, the point's guides and the vector", len(space_strokes) >= 3 + 3 + 3 + 2 + 2 + 4,
                  f"{len(space_strokes)} strokes")


def test_a_plane_alone_in_its_stage_fills_most_of_a_tall_board_s_width_defect():
    # Defect: a plane with three arrows was drawn at the words' own size, about half a tall board wide, its numbers a
    # third of the sums written under it; the reviewer called it too small twice. Fix: a whole drawing is drawn 1.45
    # times the words' size.
    plot = {"x": [0, 5], "y": [0, 4], "equal": True, "labels": ["across", "up"],
            "lines": [{"through": [[0, 0], [4, 3]], "arrow": True, "colour": "green"}]}
    data = {"title_written": True, "cells": [{"id": "pl", "plot": plot, "stage": 1},
                                             {"id": "s", "text": "across: 3 + 1 = 4", "stage": 2}]}
    events = [{"animation": 1, "action": "write", "targets": ["pl", "s"]}]
    layout, _ = _render(_build_spec(data, events), "tall")
    box = _owner_boxes(layout["penStrokes"])["cell:pl"]
    harness.check("the plane stands at least 700 px wide on a 1080 px wide board", box[2] - box[0] >= 700, str(box))


def test_a_number_line_writes_its_zero_so_an_arrow_from_zero_starts_on_a_mark_defect():
    # Defect: a number line skipped its 0, so a voice saying "the arrow starts at zero" showed an arrow starting on an
    # unmarked spot left of the 1, and its numbers were half a chart's size, too small on a phone. Fix: a number line
    # writes a mark and a number at 0, and its numbers stand larger.
    with_zero = {"axes": "1d", "x": [-0.5, 6], "ticks": True, "labels": [""]}
    without = {"axes": "1d", "x": [0.5, 6], "ticks": True, "labels": [""]}
    data = {"title_written": True, "cells": [{"id": "a", "plot": with_zero, "stage": 1}, {"id": "b", "plot": without, "stage": 2}]}
    events = [{"animation": 1, "action": "write", "targets": ["a"]}, {"animation": 2, "action": "write", "targets": ["b"]}]
    layout, _ = _render(_build_spec(data, events), "tall")
    counts = {owner: sum(1 for stroke in layout["penStrokes"] if stroke["owner"] == owner) for owner in ("cell:a", "cell:b")}
    # the same marks 1 to 5 on both lines; the line holding 0 adds a mark and the number 0
    harness.check("the number line holding 0 draws a mark and a number at 0", counts["cell:a"] >= counts["cell:b"] + 2, str(counts))


def test_a_ready_made_chart_is_drawn_one_step_an_animation_while_the_voice_explains_it_defect():
    # Defect: a diagram was drawn whole in one animation, and the worker had to place every axis, bar and label itself; the
    # owner: "I don't want it to be all drawn at once ... some pre-configured diagrams that take some argument". Fix: a
    # cell's `chart` names a kind and its numbers; the cell's id writes its first step and `<id>:2`, `<id>:3` the next.
    data = {"title_written": True, "cells": [{"id": "sales", "stage": 1,
                                              "chart": {"kind": "bar_chart", "names": ["Jan", "Feb"], "values": [3, 5]}},
                                             {"id": "word", "stage": 2, "text": "sales"}]}
    events = [{"animation": 1, "action": "write", "targets": ["sales"]}, {"animation": 2, "action": "write", "targets": ["sales:2"]},
              {"animation": 3, "action": "write", "targets": ["sales:3"]}]
    report = _check(data, events)
    harness.check("a chart's steps are known targets", report.ok, report.render_summary())
    wrong = _check(data, [{"animation": 1, "action": "write", "targets": ["word:2"]}])
    harness.check("a step of a cell with no drawing is refused", "EVENT_TARGET_UNKNOWN" in harness.codes(wrong), wrong.render_summary())
    layout, _ = _render(_build_spec(data, events), "tall")
    starts = {}
    for stroke in layout["penStrokes"]:
        starts.setdefault(stroke["owner"], stroke["begin"])
    for animation, owner in enumerate(("cell:sales", "cell:sales:2", "cell:sales:3"), start=1):
        harness.check(f"{owner} is drawn from animation {animation} on", owner in starts and starts[owner] >= ANIMATION_S * (animation - 1) - 0.01,
                      str(starts))
    bars = [stroke for stroke in layout["penStrokes"] if stroke["owner"] == "cell:sales:3"]
    harness.check("the second bar is drawn in its own step, with its name and value", len(bars) >= 3, f"{len(bars)} strokes")


MATRIX_PRODUCT_DATA = {"title_written": True, "underline": "yellow",
                       "cells": [{"id": "m_a", "math": "\\begin{pmatrix} 1 & 2 \\\\ 3 & 4 \\end{pmatrix}", "stage": 1},
                                 {"id": "m_b", "math": "\\times \\begin{pmatrix} 5 & 6 \\\\ 7 & 8 \\end{pmatrix}", "stage": 1},
                                 {"id": "m_tl", "math": "1 \\times 5 + 2 \\times 7 = 19", "stage": 2},
                                 {"id": "m_tr", "math": "1 \\times 6 + 2 \\times 8 = 22", "stage": 2},
                                 {"id": "m_bl", "math": "3 \\times 5 + 4 \\times 7 = 43", "stage": 3},
                                 {"id": "m_br", "math": "3 \\times 6 + 4 \\times 8 = 50", "stage": 3},
                                 {"id": "m_prod", "math": "= \\begin{pmatrix} 19 & 22 \\\\ 43 & 50 \\end{pmatrix}", "stage": 4}],
                       "sentences": [{"id": "m_rule", "text": "row times column", "underline": "pink"}]}


def test_two_long_sums_of_one_stage_are_written_one_under_the_other_so_the_matrices_stay_large():
    ids = [cell["id"] for cell in MATRIX_PRODUCT_DATA["cells"]]
    layout, _ = _render(_build_spec(MATRIX_PRODUCT_DATA, [{"animation": 1, "action": "write", "targets": ids}]), "tall")
    boxes = _owner_boxes(layout["penStrokes"])
    matrix_high = boxes["cell:m_a"][3] - boxes["cell:m_a"][1]
    harness.check("the first matrix is written large enough to read on a phone", matrix_high >= 150, f"{matrix_high:.0f} px high")
    for left, right in (("m_tl", "m_tr"), ("m_bl", "m_br")):
        stacked = boxes["cell:" + right][1] >= boxes["cell:" + left][3]
        gap = boxes["cell:" + right][0] - boxes["cell:" + left][2]
        harness.check(f"{left} and {right} stand one under the other, or a clear gap apart",
                      stacked or gap >= boxes["cell:" + left][3] - boxes["cell:" + left][1], f"{boxes['cell:' + left]} {boxes['cell:' + right]}")
    harness.check("the two matrices of the product stay on one row", boxes["cell:m_b"][1] < boxes["cell:m_a"][3],
                  f"{boxes['cell:m_a']} {boxes['cell:m_b']}")
    # Defect: two sums a row were shrunk to fit its width, about 40 px tall, over a board half empty. Fix: the choice to
    # write them one under the other weighs the size the sums are written at, not only the part's scale.
    small = {cell: boxes["cell:" + cell][3] - boxes["cell:" + cell][1] for cell in ("m_tl", "m_tr", "m_bl", "m_br")
             if boxes["cell:" + cell][3] - boxes["cell:" + cell][1] < 55}
    harness.check("every worked sum is written at least 55 px tall", not small, str(small))


def test_slow_arrows_show_which_row_and_which_column_a_product_entry_takes():
    # Defect: the product's sums were written with nothing showing which numbers they take; the owner: "you should
    # have drawn arrows (slow) showing which do operations with which". Fix: an arrow's end may name a row, a column or
    # an entry of a cell's matrix; an arrow from a row to itself runs along it, and every arrow is drawn slowly.
    arrows = [{"from": "m_a:row 1", "to": "m_a:row 1"}, {"from": "m_b:column 1", "to": "m_b:column 1"},
              {"from": "m_tl", "to": "m_prod:entry 1 1"}]
    data = {**MATRIX_PRODUCT_DATA, "title_written": False, "arrows": arrows}
    names = [f"{arrow['from']}->{arrow['to']}" for arrow in arrows]
    # the formulas are on the board from an earlier scene; this scene draws only the arrows, one an animation
    events = [{"animation": index + 1, "action": "arrow", "targets": [name]} for index, name in enumerate(names)]
    report = _check(data, events)
    harness.check("arrows to a row, a column and an entry pass the contract", report.ok, report.render_summary())
    layout, _ = _render(_build_spec(data, events), "tall")
    strokes = layout["penStrokes"]
    boxes = _owner_boxes(strokes)
    shafts = {name: next((stroke for stroke in strokes if stroke["owner"] == "arrow:" + name), None) for name in names}
    harness.check("every arrow is drawn", all(shafts.values()), str(sorted(boxes)))
    if not all(shafts.values()):
        return
    row, column, into = (shafts[name]["box"] for name in names)
    texts = {text["id"]: text["box"] for text in layout["snapshots"][-1]["texts"]}
    a, b, product = texts["cell:m_a"], texts["cell:m_b"], texts["cell:m_prod"]
    harness.check("the row arrow runs across the first matrix, in its top half",
                  row[0] <= a[0] + 0.25 * (a[2] - a[0]) and row[2] >= a[2] - 0.25 * (a[2] - a[0])
                  and row[3] - row[1] < 0.3 * (a[3] - a[1]) and (row[1] + row[3]) / 2 < (a[1] + a[3]) / 2, f"{row} in {a}")
    harness.check("the column arrow runs down the second matrix, in its left half",
                  column[1] <= b[1] + 0.25 * (b[3] - b[1]) and column[3] >= b[3] - 0.25 * (b[3] - b[1])
                  and (column[0] + column[2]) / 2 < (b[0] + b[2]) / 2, f"{column} in {b}")
    harness.check("the arrow to the result ends at its top left entry, never its middle",
                  min(into[0], into[2]) < (product[0] + product[2]) / 2 + 0.1 * (product[2] - product[0]), f"{into} at {product}")

    def pixels_a_second(stroke: dict) -> float:
        return stroke["length"] / (stroke["end"] - stroke["begin"])

    # the two sweeps fit their animations at the slow pace; a long arrow may be sped up to finish inside its 3 s animation
    fast = [round(pixels_a_second(shafts[name])) for name in names[:2] if pixels_a_second(shafts[name]) > 400]
    harness.check("the row and column arrows are drawn slowly, under 400 px a second (a plain line takes at least 490)", not fast, str(fast))


def test_an_arrow_to_a_lower_entry_goes_round_the_upper_one_and_reaches_it():
    # Defect: on a tall board the two column matrices of a sum stood one under the other, and the arrow from the first
    # matrix's bottom entry to the second's stopped at the second matrix's top edge, next to its top entry, since the
    # straight way to the bottom entry crossed the top one. Fix: it goes round past the bracket into the entry's ring.
    data = {"title_written": False, "cells": [
        {"id": "a", "math": "\\begin{bmatrix} 3 \\\\ 1 \\end{bmatrix} +", "stage": 1},
        {"id": "b", "math": "\\begin{bmatrix} 1 \\\\ 2 \\end{bmatrix} =", "stage": 1},
        {"id": "c", "math": "\\begin{bmatrix} 4 \\\\ 3 \\end{bmatrix}", "stage": 1}],
        "arrows": [{"from": "a:entry 2 1", "to": "b:entry 2 1"}]}
    name = "a:entry 2 1->b:entry 2 1"
    events = [{"animation": 1, "action": "arrow", "targets": [name]}]
    report = _check(data, events)
    harness.check("an arrow between two entries passes the contract", report.ok, report.render_summary())
    layout, _ = _render(_build_spec(data, events), "tall")
    arrow = [stroke["box"] for stroke in layout["penStrokes"] if stroke["owner"] == "arrow:" + name]
    texts = {text["id"]: text["box"] for text in layout["snapshots"][-1]["texts"]}
    b = texts["cell:b"]
    lowest = max(box[3] for box in arrow) if arrow else 0
    harness.check("the arrow reaches the lower half of the second matrix, where its bottom entry stands",
                  lowest > (b[1] + b[3]) / 2, f"arrow bottom {lowest} in {b}")


def test_a_note_stands_nearer_its_own_formula_than_the_next_row():
    # Defect: in a recap of three noted sums, one stage each, every note stood nearer the sum below than its own, so
    # "line" read as the heading of the plane's sum. Fix: a note keeps room under it before the next row.
    data = {"title_written": False, "cells": [
        {"id": "l1", "math": "3 + 2 = 5", "note": "line", "stage": 1},
        {"id": "l2", "math": "(3,1)+(1,2)=(4,3)", "note": "plane", "stage": 2},
        {"id": "l3", "math": "(3,2,3)", "note": "space", "stage": 3},
        {"id": "M", "math": "\\begin{bmatrix} 6 & 8 \\\\ 10 & 12 \\end{bmatrix}", "stage": 4}]}
    events = [{"animation": 1, "action": "write", "targets": [cell["id"] for cell in data["cells"]]}]
    layout, _ = _render(_build_spec(data, events), "tall")
    boxes = _owner_boxes(layout["penStrokes"])
    far = []
    for own, below in (("l1", "l2"), ("l2", "l3"), ("l3", "M")):
        note, cell, nxt = boxes["note:" + own], boxes["cell:" + own], boxes["cell:" + below]
        above_gap, below_gap = note[1] - cell[3], nxt[1] - note[3]
        if below_gap <= above_gap * 1.3:
            far.append(f"{own}: {above_gap:.0f} px over it, {below_gap:.0f} px under it")
    harness.check("each note stands clearly nearer its own formula than the next row", not far, "; ".join(far))


def test_an_earlier_scenes_arrows_stay_on_the_board_in_the_next_scenes():
    # Defect: the rings and arrows of the adding scene vanished at the cut to the next scene, whose spec did not give
    # them again. Fix: the lesson's board carries every earlier arrow into each later scene, drawn from the first frame.
    first = {"slug": "s01", "animations": [], "web_data": {"cells": [{"id": "a", "math": "\\begin{pmatrix} 1 & 2 \\\\ 3 & 4 \\end{pmatrix}", "stage": 1},
                                                                  {"id": "sum", "math": "1 + 5 = 6", "stage": 2}],
                                                        "arrows": [{"from": "a:entry 1 1", "to": "sum"}]}}
    second = {"slug": "s02", "animations": [], "web_data": {"cells": [{"id": "k", "math": "3", "stage": 3}]}}
    boards = chalkboard_lesson_service.build_lesson_boards([first, second])
    harness.check("the second scene carries the first scene's arrow", boards["s02"]["arrows"] == first["web_data"]["arrows"], str(boards["s02"]))
    harness.check("a scene never carries its own arrows twice", boards["s01"]["arrows"] == [], str(boards["s01"]))


def test_an_erased_band_leaves_the_board_and_is_not_carried_into_the_next_scene():
    # Defect: by the product's fourth sum every row and column was banded, so the bands no longer showed which pair
    # that sum multiplies. Fix: an `erase` event wipes an arrow off the board, and the next scene does not bring it back.
    arrows = [{"from": "a:row 1", "to": "a:row 1"}, {"from": "a:row 2", "to": "a:row 2"}]
    first = {"slug": "s01", "animations": [{"events": [{"action": "erase", "targets": ["a:row 1->a:row 1"]}]}],
             "web_data": {"cells": [{"id": "a", "math": "\\begin{pmatrix} 1 & 2 \\\\ 3 & 4 \\end{pmatrix}", "stage": 1}], "arrows": arrows}}
    second = {"slug": "s02", "animations": [], "web_data": {"cells": [{"id": "k", "math": "3", "stage": 2}]}}
    boards = chalkboard_lesson_service.build_lesson_boards([first, second])
    harness.check("the erased band is not carried on", boards["s02"]["arrows"] == [arrows[1]], str(boards["s02"]))
    data = dict(MATRIX_PRODUCT_DATA, title_written=False, arrows=[{"from": "m_a:row 1", "to": "m_a:row 1"}])
    events = [{"animation": 1, "action": "arrow", "targets": ["m_a:row 1->m_a:row 1"]},
              {"animation": 2, "action": "erase", "targets": ["m_a:row 1->m_a:row 1"]}]
    report = _check(data, events)
    harness.check("an erase of an arrow passes the contract", report.ok, report.render_summary())
    layout, work_dir = _render(_build_spec(data, events), "tall")
    band = next(stroke["box"] for stroke in layout["penStrokes"] if stroke["owner"].startswith("arrow:"))
    drawn, wiped = (_yellow_in(frame, band) for frame in sorted((work_dir / "keyframes").glob("*.png")))
    harness.check("the band is on the board after its animation", drawn > 8, str(drawn))
    harness.check("the band is gone after the erase", wiped < drawn / 3, f"{wiped} vs {drawn}")


def _count_yellow_chalk(path, box) -> int:
    """How many pixels inside `box` are yellow chalk (red well above blue)."""

    return sum(1 for red, _, blue in Image.open(path).convert("RGB").crop(tuple(int(value) for value in box)).getdata() if red - blue > 60)


def test_a_mark_with_an_end_animation_is_wiped_off_there_and_not_carried_into_the_next_scene_defect():
    # Defect: a chalk ring stayed on its word until the scene ended, so a scene could not point at one word after another.
    # Fix: a `mark` event may name an animation (`until`) at whose end the chalk wipes the ring off; without it the ring stays,
    # and the scenes after the wiped one do not start with it.
    data = {"title_written": False, "underline": "yellow",
            "cells": [{"id": "er", "text": "er", "note": "he", "stage": 1, "mark": "yellow"},
                      {"id": "sie", "text": "sie", "note": "she", "stage": 2}]}
    kept = [{"animation": 1, "action": "write", "targets": ["er"]}, {"animation": 2, "action": "mark", "targets": ["er"]},
            {"animation": 3, "action": "write", "targets": ["sie"]}]
    wiped = [kept[0], {**kept[1], "until": 3}, kept[2]]
    harness.check("a mark with an end animation passes the contract", _check(data, wiped).ok, _check(data, wiped).render_summary())
    layout, kept_dir = _render(_build_spec(data, kept), "tall")
    ring = next(stroke["box"] for stroke in layout["penStrokes"] if stroke["owner"] == "mark:er")
    kept_frames = sorted((kept_dir / "keyframes").glob("*.png"))
    _, wiped_dir = _render(_build_spec(data, wiped), "tall")
    wiped_frames = sorted((wiped_dir / "keyframes").glob("*.png"))
    with_ring = _count_yellow_chalk(kept_frames[-1], ring)
    harness.check("with no end the ring is still on the board at the scene's end", with_ring > 500, str(with_ring))
    harness.check("the ring is on the board before its end animation", _count_yellow_chalk(wiped_frames[1], ring) > 500,
                  str(_count_yellow_chalk(wiped_frames[1], ring)))
    harness.check("the ring is gone at the end of its end animation", _count_yellow_chalk(wiped_frames[-1], ring) < with_ring / 10,
                  f"{_count_yellow_chalk(wiped_frames[-1], ring)} vs {with_ring}")
    first = {"slug": "s01", "animations": [{"events": [{"action": "mark", "targets": ["er"], "until": 1}]}], "web_data": data}
    second = {"slug": "s02", "animations": [], "web_data": {"cells": [{"id": "k", "text": "ihr", "stage": 3}]}}
    first_kept = {"slug": "s01", "animations": [{"events": [{"action": "mark", "targets": ["er"]}]}], "web_data": data}
    harness.check("a ring wiped in its scene is not marked at the next scene's start",
                  chalkboard_lesson_service.build_lesson_boards([first, second])["s02"]["marked"] == [], "carried on")
    harness.check("a ring with no end is marked at the next scene's start",
                  chalkboard_lesson_service.build_lesson_boards([first_kept, second])["s02"]["marked"] == ["er"], "not carried on")


def test_the_laser_dot_goes_round_the_entry_a_point_event_names():
    # The owner asked for a laser the presenter shows with, so the viewer looks where the voice is: a `point` event
    # takes a red dot round the named place of the board while its animation is spoken, and writes nothing.
    data = {"title_written": False, "cells": [{"id": "a", "math": "\\begin{pmatrix} 1 & 2 \\\\ 3 & 4 \\end{pmatrix}", "stage": 1}]}
    events = [{"animation": 1, "action": "point", "targets": ["a:entry 2 1"]}]
    report = _check(data, events)
    harness.check("a point event passes the contract", report.ok, report.render_summary())
    dot_list, first_count, layout = _find_laser_dots(data, events)
    left, top, right, bottom = _find_cell_box(layout, "a")
    harness.check("the laser writes nothing of its own", all(not stroke["owner"].startswith("laser") for stroke in layout["penStrokes"]), "")
    harness.check("a red dot is on the board while its animation is spoken", first_count > 15 and len(dot_list) >= 8, f"{first_count} px, {len(dot_list)} frames")
    ring_x, ring_y = float(np.mean([x for x, _ in dot_list])), float(np.mean([y for _, y in dot_list]))
    harness.check("the dot goes round the bottom-left entry", left < ring_x < (left + right) / 2 and (top + bottom) / 2 < ring_y < bottom,
                  f"ring {ring_x:.0f},{ring_y:.0f} in matrix {left},{top},{right},{bottom}")
    harness.check("the dot never rests on the entry", min(float(np.hypot(x - ring_x, y - ring_y)) for x, y in dot_list) >= 12,
                  str([(round(x), round(y)) for x, y in dot_list]))


LASER_SAMPLES_PER_SECOND = 5                                  # frames taken of the laser's animation, to follow the dot over time
LASER_SAMPLES_FROM_S = 0.9                                    # after the dot has faded in
LASER_SAMPLES_SECONDS = 2.6                                   # to the end of the clip: longer than one lap or one sweep to and fro


def _find_laser_dots(data: dict,
                     events: list[dict]) -> tuple[list[tuple[float, float]], int, dict]:
    """Render a tall scene with `events` and give me where the laser's dot stands in each sample frame of its animation, as
    (x, y) of the middle of its bright red, how many bright red pixels the first frame holds, and the layout report."""
    import subprocess
    layout, work_dir = _render(_build_spec(data, events), "tall", with_video=True)
    frame_pattern = str(work_dir / "laser-%02d.png")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", str(LASER_SAMPLES_FROM_S), "-t", str(LASER_SAMPLES_SECONDS),
                    "-i", str(work_dir / "video.mp4"), "-vf", f"fps={LASER_SAMPLES_PER_SECOND}", frame_pattern], check=True)
    dot_list, first_count = [], 0
    for frame in sorted(work_dir.glob("laser-*.png")):
        pixels = np.asarray(Image.open(frame).convert("RGB")).astype(int)
        bright_red = (pixels[:, :, 0] > 200) & (pixels[:, :, 0] - pixels[:, :, 1] > 110)   # the video's colours are compressed
        rows, columns = np.nonzero(bright_red)
        if not first_count:
            first_count = len(rows)
        if len(rows):
            dot_list.append((float(columns.mean()), float(rows.mean())))

    return dot_list, first_count, layout


def _find_cell_box(layout: dict,
                   cell_id: str) -> tuple[float, float, float, float]:
    """Give me the box of the cell `cell_id` on the board, as (left, top, right, bottom), when no event wrote it."""

    box = next(piece["box"] for piece in layout["drawnPieces"] if piece["id"] == f"cell:{cell_id}")

    return box[0], box[1], box[2], box[3]


def test_a_point_event_has_no_size_and_the_laser_dot_stays_a_small_point_defect():
    # Defect: the videos showed the laser as a big red blob over the words, because a `point` event could set the dot's
    # size (4 times larger) and the workers used it to cover what they marked. Fix: the dot has one small size, a
    # `point` event has no size, and a thing is marked by the dot underlining or circling it.
    data = {"title_written": False, "cells": [{"id": "a", "math": "\\begin{pmatrix} 1 & 2 \\\\ 3 & 4 \\end{pmatrix}", "stage": 1}]}
    harness.check("an event has no size field", "size" not in SpecEvent.model_fields, "")
    usual = _find_laser_dots(data, [{"animation": 1, "action": "point", "targets": ["a:entry 2 1"]}])[1]
    sized = _find_laser_dots(data, [{"animation": 1, "action": "point", "targets": ["a:entry 2 1"], "size": 4}])[1]
    harness.check("a point event naming a size draws the same small dot, not one 16 times the area", sized < 3 * max(usual, 15),
                  f"with size 4: {sized} bright red px, without: {usual} px")
    harness.check("the dot is a small point, under 80 bright red pixels", 0 < usual < 80, f"{usual} px")


def test_the_laser_circles_the_entry_a_point_event_with_trace_circle_names():
    # The owner wanted the laser to circle what it marks instead of sitting on it: a `point` event with `trace` "circle"
    # takes the dot round its target, so over its animation the dot stands on every side of the entry and never rests on it.
    data = {"title_written": False, "cells": [{"id": "a", "math": "\\begin{pmatrix} 1 & 2 \\\\ 3 & 4 \\end{pmatrix}", "stage": 1}]}
    events = [{"animation": 1, "action": "point", "targets": ["a:entry 2 1"], "trace": "circle"}]
    harness.check("a point event with a trace passes the contract", _check(data, events).ok, "")
    dot_list, _, layout = _find_laser_dots(data, events)
    left, top, right, bottom = _find_cell_box(layout, "a")
    harness.check("the dot is seen in at least eight frames", len(dot_list) >= 8, str(len(dot_list)))
    ring_x, ring_y = float(np.mean([x for x, _ in dot_list])), float(np.mean([y for _, y in dot_list]))
    harness.check("the ring is on the matrix", left < ring_x < right and top < ring_y < bottom,
                  f"ring {ring_x:.0f},{ring_y:.0f} in matrix {left:.0f},{top:.0f},{right:.0f},{bottom:.0f}")
    distance_list = [float(np.hypot(x - ring_x, y - ring_y)) for x, y in dot_list]
    harness.check("the dot never rests in the middle of the ring", min(distance_list) >= 12, str([round(d) for d in distance_list]))
    sector_set = {int(((np.arctan2(y - ring_y, x - ring_x) + np.pi) / (2 * np.pi)) * 8) % 8 for x, y in dot_list}
    harness.check("the dot stands in at least six of the eight directions round the ring in turn", len(sector_set) >= 6,
                  str(sorted(sector_set)))


def test_the_laser_underlines_the_cell_a_point_event_with_trace_underline_names():
    # The owner wanted the laser to underline what it marks: a `point` event with `trace` "underline" sweeps the dot to
    # and fro along the line under its target, so its dots stand below the formula and cover most of its width.
    data = {"title_written": False, "cells": [{"id": "a", "math": "x = 12 + 5", "stage": 1}]}
    events = [{"animation": 1, "action": "point", "targets": ["a"], "trace": "underline"}]
    harness.check("a point event with a trace passes the contract", _check(data, events).ok, "")
    dot_list, _, layout = _find_laser_dots(data, events)
    left, top, right, bottom = _find_cell_box(layout, "a")
    harness.check("the dot is seen in at least eight frames", len(dot_list) >= 8, str(len(dot_list)))
    harness.check("every dot stands under the formula, close to it", all(bottom <= y <= bottom + 90 for _, y in dot_list),
                  f"formula bottom {bottom:.0f}, dots {[round(y) for _, y in dot_list]}")
    harness.check("the dots cover most of the formula's width",
                  max(x for x, _ in dot_list) - min(x for x, _ in dot_list) >= 0.7 * (right - left),
                  f"dots {min(x for x, _ in dot_list):.0f} to {max(x for x, _ in dot_list):.0f}, formula {left:.0f} to {right:.0f}")


MATRIX_CELL = "\\begin{pmatrix} 1 & 2 \\\\ 3 & 4 \\end{pmatrix}"
LASER_RING_MARGIN_PX = 6                                      # the dot keeps at least this far outside the thing it circles


def test_a_point_on_a_matrix_with_no_trace_circles_the_whole_matrix_brackets_included_defect():
    # Defect: the laser sat as a dot in the middle of a matrix, and with `trace` "circle" it went round the numbers only,
    # across the brackets. Fix: with no `trace` a point on a matrix takes the dot all the way round the matrix's whole box,
    # brackets included, with a margin, and a ring named by `trace` "circle" does the same.
    data = {"title_written": False, "cells": [{"id": "a", "math": MATRIX_CELL, "stage": 1}]}
    for trace in (None, "circle"):
        events = [{"animation": 1, "action": "point", "targets": ["a"], **({"trace": trace} if trace else {})}]
        dot_list, _, layout = _find_laser_dots(data, events)
        left, top, right, bottom = _find_cell_box(layout, "a")
        where = f"trace {trace}: matrix {left:.0f},{top:.0f},{right:.0f},{bottom:.0f}, dots {[(round(x), round(y)) for x, y in dot_list]}"
        harness.check(f"trace {trace}: the dot is seen in at least eight frames", len(dot_list) >= 8, str(len(dot_list)))
        outside = all(x < left - LASER_RING_MARGIN_PX or x > right + LASER_RING_MARGIN_PX
                      or y < top - LASER_RING_MARGIN_PX or y > bottom + LASER_RING_MARGIN_PX for x, y in dot_list)
        harness.check(f"trace {trace}: the dot stays outside the matrix and its brackets", outside, where)
        harness.check(f"trace {trace}: the dot goes past both brackets and above and below the matrix",
                      min(x for x, _ in dot_list) < left and max(x for x, _ in dot_list) > right
                      and min(y for _, y in dot_list) < top and max(y for _, y in dot_list) > bottom, where)
        middle_x, middle_y = (left + right) / 2, (top + bottom) / 2
        sector_set = {int(((np.arctan2(y - middle_y, x - middle_x) + np.pi) / (2 * np.pi)) * 8) % 8 for x, y in dot_list}
        harness.check(f"trace {trace}: the dot stands in at least six of the eight directions round the matrix", len(sector_set) >= 6,
                      str(sorted(sector_set)))


def test_a_point_on_one_line_of_text_with_no_trace_underlines_it_defect():
    # Defect: a point with no `trace` put the dot on the middle of a word, over its letters. Fix: with no `trace` a point
    # on one line of text sweeps the dot to and fro along a line under it.
    data = {"title_written": False, "cells": [{"id": "w", "text": "Kommst du mit", "stage": 1}]}
    events = [{"animation": 1, "action": "point", "targets": ["w"]}]
    dot_list, _, layout = _find_laser_dots(data, events)
    left, top, right, bottom = _find_cell_box(layout, "w")
    harness.check("the dot is seen in at least eight frames", len(dot_list) >= 8, str(len(dot_list)))
    harness.check("every dot stands under the line of text, close to it", all(bottom <= y <= bottom + 90 for _, y in dot_list),
                  f"text bottom {bottom:.0f}, dots {[round(y) for _, y in dot_list]}")
    harness.check("the dots cover most of the line's width",
                  max(x for x, _ in dot_list) - min(x for x, _ in dot_list) >= 0.7 * (right - left),
                  f"dots {min(x for x, _ in dot_list):.0f} to {max(x for x, _ in dot_list):.0f}, text {left:.0f} to {right:.0f}")


def test_no_point_ends_with_the_dot_resting_in_the_middle_of_its_target_defect():
    # Defect: the owner saw the laser rest as a dot in the middle of a matrix, "confusing: it does not say the whole
    # object is meant". Fix: whatever a point names (a matrix, a formula, a word, a row of a matrix), with or without
    # `trace`, the dot goes along a line or a ring and never stands on the target's middle.
    data = {"title_written": False, "cells": [{"id": "a", "math": MATRIX_CELL, "stage": 1}, {"id": "f", "math": "x = 12 + 5", "stage": 2},
                                              {"id": "w", "text": "Kommst du mit", "stage": 3}]}
    for target in ("a", "f", "w", "a:row 2"):
        events = [{"animation": 1, "action": "point", "targets": [target]}]
        dot_list, _, layout = _find_laser_dots(data, events)
        left, top, right, bottom = _find_cell_box(layout, target.split(":")[0])
        if ":" in target:                                     # a row of the matrix: its lower half, where its entries stand
            top = (top + bottom) / 2
        middle_x, middle_y = (left + right) / 2, (top + bottom) / 2
        distance_list = [float(np.hypot(x - middle_x, y - middle_y)) for x, y in dot_list]
        harness.check(f"{target}: the dot is seen in at least five frames", len(dot_list) >= 5, str(len(dot_list)))
        harness.check(f"{target}: the dot never stands within 20 px of the target's middle", min(distance_list) >= 20,
                      str([round(d) for d in distance_list]))
        harness.check(f"{target}: the dot moves along a line or a ring", max(x for x, _ in dot_list) - min(x for x, _ in dot_list) >= 60
                      or max(y for _, y in dot_list) - min(y for _, y in dot_list) >= 60, str(dot_list))


def test_a_point_event_with_another_trace_is_refused():
    data = {"title_written": False, "cells": [{"id": "a", "math": "x = 5", "stage": 1}]}
    try:
        VisualSpec.model_validate(_build_spec(data, [{"animation": 1, "action": "point", "targets": ["a"], "trace": "zigzag"}]))
    except ValidationError:
        harness.check("a trace other than underline or circle is refused", True, "")
        return
    harness.check("a trace other than underline or circle is refused", False, "the spec was accepted")


def test_worked_steps_on_a_wide_board_keep_a_clear_gap_and_room_for_their_arrows():
    # A worked equation on a wide board has a formula in each of four stages, written from left to right. They stood
    # about 30 to 45 px apart (a quarter of the usual gap, no more than the spaces inside a formula), so "2x = 8" and
    # "x = 8/2" read as "2x = 8x = 8/2" and the arrow between them was a stub 40 px wide: between two stages with a
    # formula the gap keeps about a word, and the words shrink to make room.
    data = {"underline": "yellow", "title_written": True, "clean_board": True,
            "cells": [{"id": "e1", "math": "2x + 3 = 11", "stage": 1}, {"id": "e2", "math": "2x = 11 - 3", "stage": 1},
                      {"id": "e3", "math": "2x = 8", "stage": 2}, {"id": "e4", "math": "x = \\frac{8}{2}", "stage": 3},
                      {"id": "e5", "math": "x = 4", "stage": 4, "frame": "circle", "colour": "yellow", "mark": "pink"}],
            "arrows": [{"from": "e1", "to": "e2", "colour": "blue"}, {"from": "e3", "to": "e4", "colour": "blue"},
                       {"from": "e4", "to": "e5", "colour": "green"}]}
    events = [{"animation": 1, "action": "write", "targets": ["e1", "e2", "e3", "e4", "e5"]},
              {"animation": 2, "action": "arrow", "targets": ["e3->e4", "e4->e5"]}]
    layout, _ = _render(_build_spec(data, events), "wide")
    boxes = _owner_boxes(layout["penStrokes"])
    least_gap_px, least_arrow_px = 80, 60                 # in a 1920 px frame: twice a formula's own spaces; an arrow that reads
    for left, right in (("e3", "e4"), ("e4", "e5")):
        right_edge = max(boxes[f"cell:{left}"][2], boxes.get(f"frame:{left}", [0, 0, 0, 0])[2])
        left_edge = min(boxes[f"cell:{right}"][0], boxes.get(f"frame:{right}", [9999, 0, 0, 0])[0])
        harness.check(f"{left} and {right} stand at least {least_gap_px} px apart", left_edge - right_edge >= least_gap_px,
                      f"{left_edge - right_edge:.0f} px")
    arrow = boxes["arrow:e3->e4"]
    harness.check("the arrow between two stages is longer than a stub", arrow[2] - arrow[0] >= least_arrow_px, f"{arrow[2] - arrow[0]:.0f} px")


def _matrix(rows: list[list[int]]) -> str:
    return "\\begin{pmatrix} " + " \\\\ ".join(" & ".join(str(entry) for entry in row) for row in rows) + " \\end{pmatrix}"


def _size_of(box: list) -> tuple:
    return box[2] - box[0], box[3] - box[1]


def _check_one_size_in_a_row(names: list, boxes: dict, where: str, least_height: float) -> None:
    sizes = [_size_of(boxes[f"cell:{name}"]) for name in names]
    harness.check(f"{where}: {names} are written at one size", max(height for _, height in sizes) <= 1.06 * min(height for _, height in sizes) + 2, str(sizes))
    harness.check(f"{where}: none is written small", min(height for _, height in sizes) >= least_height, str(sizes))
    lefts = [boxes[f"cell:{name}"][0] for name in names]
    harness.check(f"{where}: they stand in a row, left to right, apart", lefts == sorted(lefts)
                  and all(boxes[f"cell:{right}"][0] >= boxes[f"cell:{left}"][2] + 30 for left, right in zip(names, names[1:])),
                  str([boxes[f"cell:{name}"] for name in names]))
    middles = [(boxes[f"cell:{name}"][1] + boxes[f"cell:{name}"][3]) / 2 for name in names]
    harness.check(f"{where}: they stand level", max(middles) - min(middles) <= 40, str(middles))


def test_matrices_of_one_stage_stand_side_by_side_at_one_size_on_a_wide_board():
    # "Multiplying matrices": A and B in one stage were pulled apart, B drawn at about 70 % of A and above it, standing
    # over the lines that work the sums out. Two matrices of one stage (A times B) stand in a row at one size.
    data = {"underline": "green", "title_written": True, "clean_board": True,
            "cells": [{"id": "A", "math": _matrix([[1, 2], [3, 4]]), "stage": 1, "note": "matrix A"},
                      {"id": "B", "math": _matrix([[2, 0], [1, 2]]), "stage": 1, "note": "matrix B"},
                      {"id": "s11", "math": "1 \\times 2 + 2 \\times 1 = 4", "stage": 2},
                      {"id": "s22", "math": "3 \\times 0 + 4 \\times 2 = 8", "stage": 2},
                      {"id": "C", "math": _matrix([[4, 4], [10, 8]]), "stage": 3, "note": "A times B", "colour": "yellow"}],
            "arrows": [{"from": "s11", "to": "C:entry 1 1", "colour": "yellow"}, {"from": "s22", "to": "C:entry 2 2", "colour": "yellow"}]}
    events = [{"animation": 1, "action": "write", "targets": ["A", "B"]}, {"animation": 2, "action": "write", "targets": ["s11", "s22"]},
              {"animation": 3, "action": "write", "targets": ["C"]}]
    layout, _ = _render(_build_spec(data, events), "wide")
    _check_one_size_in_a_row(["A", "B"], _owner_boxes(layout["penStrokes"]), "wide, two matrices and their sums", 120)


def test_three_matrices_of_one_stage_stand_in_a_row_at_one_size_on_a_wide_board():
    data = {"title_written": True, "clean_board": True,
            "cells": [{"id": name, "math": _matrix(rows), "stage": 1} for name, rows in
                      (("A", [[1, 2], [3, 4]]), ("B", [[2, 0], [1, 2]]), ("C", [[5, 6], [7, 8]]))]}
    layout, _ = _render(_build_spec(data, [{"animation": 1, "action": "write", "targets": ["A", "B", "C"]}]), "wide")
    _check_one_size_in_a_row(["A", "B", "C"], _owner_boxes(layout["penStrokes"]), "wide, three matrices", 120)


def test_a_matrix_and_a_plain_formula_of_one_stage_stand_in_a_row_on_a_wide_board():
    data = {"title_written": True, "clean_board": True,
            "cells": [{"id": "A", "math": _matrix([[1, 2], [3, 4]]), "stage": 1},
                      {"id": "f", "math": "x + 2 = 7", "stage": 1}]}
    layout, _ = _render(_build_spec(data, [{"animation": 1, "action": "write", "targets": ["A", "f"]}]), "wide")
    boxes = _owner_boxes(layout["penStrokes"])
    names = ["A", "f"]
    lefts = [boxes[f"cell:{name}"][0] for name in names]
    harness.check("a matrix and a plain formula stand in a row, left to right, apart",
                  lefts == sorted(lefts) and boxes["cell:f"][0] >= boxes["cell:A"][2] + 30, str([boxes[f"cell:{name}"] for name in names]))
    harness.check("the plain formula is written at a readable size", _size_of(boxes["cell:f"])[1] >= MIN_WORD_PX, str(boxes["cell:f"]))
    middles = [(boxes[f"cell:{name}"][1] + boxes[f"cell:{name}"][3]) / 2 for name in names]
    harness.check("they stand level", max(middles) - min(middles) <= 40, str(middles))


def test_two_matrices_of_one_stage_on_a_tall_board_keep_one_size_whether_they_stand_in_a_row_or_one_under_the_other():
    data = {"title_written": True, "clean_board": True,
            "cells": [{"id": "A", "math": _matrix([[1, 2, 3], [4, 5, 6], [7, 8, 9]]), "stage": 1, "note": "matrix A"},
                      {"id": "B", "math": _matrix([[9, 8, 7], [6, 5, 4], [3, 2, 1]]), "stage": 1, "note": "matrix B"}]}
    layout, _ = _render(_build_spec(data, [{"animation": 1, "action": "write", "targets": ["A", "B"]}]), "tall")
    boxes = _owner_boxes(layout["penStrokes"])
    first, second = boxes["cell:A"], boxes["cell:B"]
    harness.check("the tall board writes the two matrices at one size", abs(_size_of(first)[1] - _size_of(second)[1]) <= 0.06 * _size_of(first)[1] + 2,
                  f"{_size_of(first)} and {_size_of(second)}")
    apart = first[2] <= second[0] or second[2] <= first[0] or first[3] <= second[1] or second[3] <= first[1]
    harness.check("the tall board keeps them apart", apart, f"{first} and {second}")


def test_an_arrow_to_an_entry_of_a_matrix_goes_round_the_meaning_written_under_the_matrix():
    # The arrow from "3 x 0 + 4 x 2 = 8" to the circled 8 of the answer matrix crossed the words "A times B" under it.
    # The arrow now goes round them, so the words look the same after the arrow is drawn as before.
    data = {"title_written": True, "clean_board": True,
            "cells": [{"id": "A", "math": _matrix([[1, 2], [3, 4]]), "stage": 1, "note": "matrix A"},
                      {"id": "B", "math": _matrix([[2, 0], [1, 2]]), "stage": 1, "note": "matrix B"},
                      {"id": "s11", "math": "1 \\times 2 + 2 \\times 1 = 4", "stage": 2},
                      {"id": "s22", "math": "3 \\times 0 + 4 \\times 2 = 8", "stage": 2},
                      {"id": "C", "math": _matrix([[4, 4], [10, 8]]), "stage": 3, "note": "A times B", "colour": "yellow"}],
            "arrows": [{"from": "s22", "to": "C:entry 2 2", "colour": "pink"}]}
    writing = [{"animation": 1, "action": "write", "targets": ["A", "B", "s11", "s22", "C"]}]
    layout, work_dir = _render(_build_spec(data, writing + [{"animation": 2, "action": "arrow", "targets": ["s22->C:entry 2 2"]}]), "wide")
    note = [int(value) for value in _owner_boxes(layout["penStrokes"])["note:C"]]
    crop = (note[0] + 4, note[1] + 4, note[2] - 4, note[3] - 4)
    last = Image.open(sorted((work_dir / "keyframes").glob("*.png"))[-1]).convert("RGB").crop(crop)
    pink = sum(1 for red, green, blue in last.getdata() if red - green > 40 and red - blue > 20)      # the arrow's chalk; the words are white
    changed = pink
    harness.check("the arrow stays out of the words under the matrix", changed <= 15, f"{changed} pink pixels of the arrow inside the words' box {crop}")


def _equals_x(strokes: list[dict]) -> float | None:
    """The middle of a formula's first "=" in board pixels: the first two thin, wide strokes standing one over the other."""

    bars = sorted((stroke["box"] for stroke in strokes if stroke["box"][3] - stroke["box"][1] <= 16 and stroke["box"][2] - stroke["box"][0] >= 25),
                  key=lambda box: box[0])
    for first, second in zip(bars, bars[1:]):
        if abs(first[0] - second[0]) <= 15 and abs(first[2] - second[2]) <= 15 and abs(first[1] - second[1]) <= 40:
            return (first[0] + first[2] + second[0] + second[2]) / 4

    return None


def test_solved_lines_on_a_wide_board_stand_in_a_column_with_their_equals_signs_in_line():
    # Five solved lines, each arrow leading to the next, stood on one row ("2x + 3 = 112x = 11 - 3...") with diagonal
    # arrows. A worked equation is read top to bottom: the lines stand in a column, each under the one before with its
    # "=" in line and a short arrow straight down; a column that would make them too small goes on in a second column
    # to its right, starting at the top.
    lines = ["2x + 3 = 11", "2x = 11 - 3", "2x = 8", "x = \\frac{8}{2}", "x = 4"]
    data = {"underline": "yellow", "title_written": True, "clean_board": True,
            "cells": [{"id": f"e{number}", "math": math, "stage": 1} for number, math in enumerate(lines, 1)],
            "arrows": [{"from": f"e{number}", "to": f"e{number + 1}", "colour": "blue"} for number in range(1, 5)],
            "sentences": [{"id": "check", "text": "Check: 2 times 4, plus 3, is 11", "underline": "pink"}]}
    events = [{"animation": 1, "action": "write", "targets": [f"e{number}" for number in range(1, 6)]},
              {"animation": 2, "action": "arrow", "targets": [f"e{number}->e{number + 1}" for number in range(1, 5)]}]
    layout, _ = _render(_build_spec(data, events), "wide")
    boxes = _owner_boxes(layout["penStrokes"])
    strokes = {name: [stroke for stroke in layout["penStrokes"] if stroke["owner"] == f"cell:{name}"] for name in ("e1", "e2", "e3", "e4", "e5")}
    equals = {name: _equals_x(found) for name, found in strokes.items()}
    harness.check("every solved line shows its \"=\"", all(value is not None for value in equals.values()), str(equals))
    if any(value is None for value in equals.values()):
        return
    columns: list[list[str]] = []
    for name in ("e1", "e2", "e3", "e4", "e5"):                                   # a line joins the column whose "=" it stands on
        column = next((found for found in columns if abs(equals[found[0]] - equals[name]) <= 8), None)
        column.append(name) if column else columns.append([name])
    harness.check("the first column holds the first lines, one under the other", len(columns[0]) >= 2 and columns[0][:2] == ["e1", "e2"], str(columns))
    for column in columns:
        tops = [boxes[f"cell:{name}"][1] for name in column]
        harness.check(f"{column} read from the top down", tops == sorted(tops), str(tops))
        for name in column:
            harness.check(f"{name} is written at a readable size", boxes[f"cell:{name}"][3] - boxes[f"cell:{name}"][1] >= MIN_WORD_PX, str(boxes[f"cell:{name}"]))
        for upper, lower in zip(column, column[1:]):
            arrow = boxes[f"arrow:{upper}->{lower}"]
            harness.check(f"the arrow from {upper} to {lower} points straight down, under the \"=\"",
                          arrow[2] - arrow[0] <= 45 and arrow[3] - arrow[1] >= 30 and arrow[0] <= equals[upper] <= arrow[2], str(arrow))
    if len(columns) > 1:
        harness.check("a second column starts at the top, level with the first", abs(boxes[f"cell:{columns[1][0]}"][1] - boxes[f"cell:{columns[0][0]}"][1]) <= 120,
                      f"{boxes[f'cell:{columns[1][0]}'][1]} against {boxes[f'cell:{columns[0][0]}'][1]}")


def test_the_arrow_to_the_next_column_of_solved_lines_crosses_no_line_defect():
    # Seven solved lines went into three columns of 3, 3 and 1. The arrow from the first column's last line to the
    # next column's first line climbed straight back across the column and struck "2x = 11 - 3" through, and the last
    # line stood alone at mid height. The lines are now shared 3, 2, 2, every column starts at the top, and the arrow
    # to the next column runs up the gap between the columns.
    lines = ["2x + 3 = 11", "2x = 11 - 3", "2x = 8", "x = \\frac{8}{2}", "x = 4", "x = 4", "4 = 4"]
    names = [f"e{number}" for number in range(1, len(lines) + 1)]
    data = {"underline": "yellow", "title_written": True, "clean_board": True,
            "cells": [{"id": name, "math": math, "stage": 1} for name, math in zip(names, lines)],
            "arrows": [{"from": upper, "to": lower, "colour": "blue"} for upper, lower in zip(names, names[1:])],
            "sentences": [{"id": "check", "text": "Check: 2 times 4, plus 3, is 11", "underline": "pink"}]}
    events = [{"animation": 1, "action": "write", "targets": names},
              {"animation": 2, "action": "arrow", "targets": [f"{upper}->{lower}" for upper, lower in zip(names, names[1:])]}]
    layout, work_dir = _render(_build_spec(data, events), "wide")
    boxes = _owner_boxes(layout["penStrokes"])
    lefts = [boxes[f"cell:{name}"][0] for name in names]
    columns: list[list[str]] = []
    for name, left in zip(names, lefts):                                           # a line right of the last one starts a column
        if columns and left <= boxes[f"cell:{columns[-1][-1]}"][2]:
            columns[-1].append(name)
        else:
            columns.append([name])
    harness.check("the seven lines are shared 3, 2, 2 between three columns", [len(column) for column in columns] == [3, 2, 2], str(columns))
    tops = [boxes[f"cell:{column[0]}"][1] for column in columns]
    harness.check("every column starts at the top", max(tops) - min(tops) <= 120, str(tops))
    last = Image.open(sorted((work_dir / "keyframes").glob("*.png"))[-1]).convert("RGB")
    for name in names:
        box = [int(value) for value in boxes[f"cell:{name}"]]
        crop = last.crop((box[0] + 4, box[1] + 4, box[2] - 4, box[3] - 4))
        blue = sum(1 for red, green, blue in crop.getdata() if blue - red > 35)      # the arrows' chalk; the lines are white
        harness.check(f"no arrow runs through {name}", blue <= 15, f"{blue} blue pixels inside {box}")


def test_a_points_name_stands_clear_of_the_right_angle_square_at_its_corner():
    # The name of a point stood up and right of it, which is where the small square of a right angle at that corner is
    # drawn: "A" at [0, 0] of a triangle was written on the square. The name now stands in the free stretch outside
    # the lines and angle marks that meet at the point.
    plot = {"axes": "none", "x": [-1, 5], "y": [-1, 5],
            "points": [{"at": [0, 0], "name": "A", "colour": "green", "step": 1}, {"at": [4, 0], "step": 1}, {"at": [0, 3], "step": 1}],
            "lines": [{"through": [[0, 0], [4, 0], [0, 3], [0, 0]], "colour": "white", "step": 1}],
            "angles": [{"at": [0, 0], "from": [4, 0], "to": [0, 3], "right": True, "colour": "pink", "step": 1}]}
    data = {"title_written": True, "clean_board": True, "cells": [{"id": "t", "plot": plot, "stage": 1}]}
    layout, _ = _render(_build_spec(data, [{"animation": 1, "action": "write", "targets": ["t"]}]), "wide")
    strokes = [stroke for stroke in layout["penStrokes"] if stroke["owner"] == "cell:t"]
    pink = [stroke["box"] for stroke in strokes if stroke["colour"] == "pink"]                 # the square is two strokes
    square = [[min(box[0] for box in pink), min(box[1] for box in pink), max(box[2] for box in pink), max(box[3] for box in pink)]] if pink else []
    name = [stroke["box"] for stroke in strokes if stroke["colour"] == "green" and stroke["kind"] == "word"]
    harness.check("the right angle's square and the name were both written", len(square) == 1 and len(name) >= 1, f"{len(pink)} square strokes, {len(name)} name strokes")
    if len(square) == 1 and name:
        box = square[0]
        for left, top, right, bottom in name:
            apart = left >= box[2] or right <= box[0] or top >= box[3] or bottom <= box[1]
            harness.check("the name's stroke stands clear of the right angle's square", apart, f"name {[left, top, right, bottom]} square {box}")


def _yellow_in(path, box) -> float:
    """How much warmer than blue the chalk is, on average, inside `box` (a yellow band lifts red over blue)."""

    pixels = list(Image.open(path).convert("RGB").crop(tuple(int(value) for value in box)).getdata())
    return sum(red - blue for red, _, blue in pixels) / len(pixels) - 12


def test_a_sentence_keeps_a_clear_gap_above_and_below_and_the_underlined_one_is_not_written_small():
    data = {"title_written": False, "underline": "yellow",
            "cells": [{"id": "ich", "text": "ich", "note": "I", "frame": "box", "stage": 1},
                      {"id": "du", "text": "du", "note": "you", "frame": "box", "stage": 1},
                      {"id": "wir", "text": "wir", "note": "we", "frame": "circle", "colour": "yellow", "stage": 2}],
            "sentences": [{"id": "anna", "text": "Anna is tired. She is tired.", "colour": "soft"},
                          {"id": "sum", "text": "ich + du = wir", "underline": "pink"}]}
    events = [{"animation": 1, "action": "write", "targets": ["wir"]}, {"animation": 2, "action": "mark", "targets": ["wir"]},
              {"animation": 3, "action": "write", "targets": ["sum"]}]
    for name, faces in (("on the whole board", False), ("under the faces", True)):
        layout, _ = _render(_build_spec(data, events), "tall", faces=faces)
        texts = {text["id"]: text for text in layout["snapshots"][-1]["texts"]}
        word = texts["cell:wir"]["screenLineHeightPx"]
        above = texts["sentence:anna"]["box"][1] - max(texts["note:wir"]["box"][3], texts["note:ich"]["box"][3], texts["note:du"]["box"][3])
        between = texts["sentence:sum"]["box"][1] - texts["sentence:anna"]["box"][3]
        harness.check(f"{name}: the first sentence stands clear of the meanings above it", above >= 0.35 * word, f"{above} vs word {word}")
        harness.check(f"{name}: the sentences stand clear of each other", between >= 0.3 * word, f"{between} vs word {word}")
        harness.check(f"{name}: the underlined sentence is at least 60 px", texts["sentence:sum"]["screenLineHeightPx"] >= 60 * 1.15,
                      str(texts["sentence:sum"]["screenLineHeightPx"]))
        harness.check(f"{name}: the underlined sentence is smaller than a word", texts["sentence:sum"]["screenLineHeightPx"] < word)


def _lesson_scenes() -> list[dict]:
    """Three consecutive scenes of one lesson, each repeating the earlier words as a designer does, with marks."""

    ich = {"id": "ich", "text": "ich", "note": "I", "frame": "box", "stage": 1}
    du = {"id": "du", "text": "du", "note": "you", "frame": "box", "stage": 1}
    wir = {"id": "wir", "text": "wir", "note": "we", "frame": "circle", "colour": "yellow", "stage": 2}
    plural = {"id": "plural", "text": "Plural", "colour": "soft", "stage": 3}
    ihr = {"id": "ihr", "text": "ihr", "note": "you all", "frame": "box", "colour": "blue", "stage": 3}
    anna = {"id": "anna", "text": "Anna is tired. She is tired.", "colour": "soft"}
    total = {"id": "sum", "text": "ich + du = wir", "underline": "pink"}
    head = {"title_written": False, "underline": "yellow"}

    def animations(*events: tuple) -> list[dict]:
        return [{"animation": number, "events": [{"action": action, "targets": targets}]} for number, (action, targets) in enumerate(events, 1)]

    return [{"slug": "s02", "web_data": {**head, "cells": [ich, du], "sentences": [anna]}, "animations": animations(("write", ["ich", "du"]))},
            {"slug": "s03", "web_data": {**head, "cells": [ich, du, wir], "sentences": [anna, total]},
             "animations": animations(("write", ["wir"]), ("mark", ["wir"]), ("write", ["sum"]))},
            {"slug": "s04", "web_data": {**head, "cells": [ich, du, wir, plural, ihr], "sentences": [anna, total]},
             "animations": animations(("write", ["plural", "ihr"]), ("mark", ["ihr"]))}]


def _lesson_render(scene: dict, lesson: dict, tmp_extra: dict | None = None) -> dict:
    spec = {"template": "chalkboard", "header": "Personalpronomen", "web_data": scene["web_data"], "animations": scene["animations"]}
    layout, _ = _render(spec, "tall", faces=True, extra={**lesson[scene["slug"]], **(tmp_extra or {})})

    return layout


def test_a_lessons_scenes_share_one_board_so_nothing_moves_or_shrinks_at_a_cut_and_marks_carry_over():
    scenes = _lesson_scenes()
    lesson = chalkboard_lesson_service.build_lesson_boards(scenes)
    harness.check("the lesson's board holds every word and sentence of every scene, once",
                  [cell["id"] for cell in lesson["s02"]["board"]["cells"]] == ["ich", "du", "wir", "plural", "ihr"]
                  and [sentence["id"] for sentence in lesson["s02"]["board"]["sentences"]] == ["anna", "sum"])
    harness.check("a scene is told the marks of the scenes before it and no other",
                  lesson["s02"]["marked"] == [] and lesson["s03"]["marked"] == [] and lesson["s04"]["marked"] == ["wir"],
                  str({slug: lesson[slug]["marked"] for slug in lesson}))
    stripped = [{**scene, "web_data": {**scene["web_data"], "sentences": [{key: value for key, value in sentence.items() if key != "underline"}
                                                                     for sentence in scene["web_data"]["sentences"]]}}
                if scene["slug"] == "s04" else scene for scene in scenes]
    harness.check("a field a later scene leaves out stays as an earlier scene gave it (the sentence's underline)",
                  any(sentence.get("underline") == "pink" for sentence in chalkboard_lesson_service.build_lesson_boards(stripped)["s04"]["board"]["sentences"]))
    layouts = {scene["slug"]: _lesson_render(scene, lesson) for scene in scenes[:3]}
    for earlier, later in (("s02", "s03"), ("s03", "s04")):
        before = {piece["id"]: piece for piece in layouts[earlier]["drawnPieces"]}
        after = {piece["id"]: piece for piece in layouts[later]["drawnPieces"]}
        shared = [name for name in before if name in after and not name.startswith("title") and not name.startswith("mark:")]
        moved = [name for name in shared if max(abs(a - b) for a, b in zip(before[name]["box"], after[name]["box"])) > 1]
        harness.check(f"{earlier} to {later}: every word, frame, meaning, sentence and line both show is drawn in the same place and size",
                      shared and not moved, f"{shared} {[(name, before[name]['box'], after[name]['box']) for name in moved]}")
        texts_before = {text["id"]: text for text in layouts[earlier]["snapshots"][-1]["texts"]}
        texts_after = {text["id"]: text for text in layouts[later]["snapshots"][0]["texts"]}
        sizes = [name for name in texts_before if name in texts_after and abs(texts_before[name]["screenLineHeightPx"] - texts_after[name]["screenLineHeightPx"]) > 0.02 * texts_before[name]["screenLineHeightPx"]]   # the camera breathes by 1.2 percent
        harness.check(f"{earlier} to {later}: no word changes its size at the cut", not sizes, str(sizes))
    marks = {piece["id"]: piece for piece in layouts["s04"]["drawnPieces"]}
    ring_before = {piece["id"]: piece for piece in layouts["s03"]["drawnPieces"]}["mark:wir"]
    harness.check("s04 shows the mark of wir from the first frame, as a piece it does not write", "mark:wir" in marks and not marks["mark:wir"]["live"],
                  str(marks.get("mark:wir")))
    harness.check("the carried mark is the same ring, in the same place, as the scene that made it",
                  max(abs(a - b) for a, b in zip(ring_before["box"], marks["mark:wir"]["box"])) <= 1, f"{ring_before} {marks['mark:wir']}")
    harness.check("a scene's pen strokes list only what it writes live, never the carried mark",
                  not any(stroke["owner"] == "mark:wir" for stroke in layouts["s04"]["penStrokes"]))
    harness.check("a word another scene brings later is not drawn yet", "cell:plural" not in {piece["id"] for piece in layouts["s02"]["drawnPieces"]})
    marking_again = {**scenes[2], "animations": scenes[2]["animations"] + [{"animation": 3, "events": [{"action": "mark", "targets": ["wir", "ihr"]}]}]}
    again = _lesson_render(marking_again, lesson)
    pieces_again = {piece["id"]: piece for piece in again["drawnPieces"]}
    harness.check("a word marked again in a later scene keeps its carried mark from the first frame, never wiped and redrawn",
                  "mark:wir" in pieces_again and not pieces_again["mark:wir"]["live"]
                  and not any(stroke["owner"] == "mark:wir" for stroke in again["penStrokes"]), str(pieces_again.get("mark:wir")))
    harness.check("a word first marked in that same event is still marked live", pieces_again.get("mark:ihr", {}).get("live") is True,
                  str(pieces_again.get("mark:ihr")))
    harness.check("a scene is told every word and sentence the scenes before it wrote",
                  lesson["s02"]["carried"] == [] and lesson["s04"]["carried"] == ["ich", "du", "anna", "wir", "sum"], str(lesson["s04"]["carried"]))
    forgetful = {**scenes[2], "web_data": {**scenes[2]["web_data"], "sentences": [sentence for sentence in scenes[2]["web_data"]["sentences"] if sentence["id"] != "sum"]}}
    forgot = {piece["id"] for piece in _lesson_render(forgetful, lesson)["drawnPieces"]}
    harness.check("a sentence an earlier scene wrote is drawn even when this scene's spec leaves it out",
                  any(name.endswith("sum") and not name.startswith("mark:") for name in forgot), str(sorted(forgot)))


PRONOUN_EXAMPLE_LIST = [("I am tired.", "Ich bin müde."), ("I want to play football.", "Ich will Fußball spielen."),
                        ("I drink coffee.", "Ich trinke Kaffee.")]


def _build_pronoun_scene(slug: str,
                         word: str,
                         meaning: str) -> dict:
    """One word of a long lesson on a wiped board: the word, then three examples, German above English."""

    sentence_list = []
    for number, (english, german) in enumerate(PRONOUN_EXAMPLE_LIST, 1):
        sentence_list += [{"id": f"{slug}_de{number}", "text": german, "underline": "white"},
                          {"id": f"{slug}_en{number}", "text": english, "colour": "soft"}]
    web_data = {"clean_board": True, "title_written": True, "underline": "yellow",
                "cells": [{"id": f"{slug}_word", "text": word, "note": meaning, "frame": "box", "stage": 1}],
                "sentences": sentence_list}
    write_list = [f"{slug}_word"] + [sentence["id"] for sentence in sentence_list]
    animation_list = [{"animation": number, "events": [{"action": "write", "targets": [name]}]}
                 for number, name in enumerate(write_list, 1)]

    return {"slug": slug, "web_data": web_data, "animations": animation_list}


def test_a_long_lessons_next_word_starts_on_a_wiped_board_with_only_its_own_words():
    # Defect: a lesson of seven words, each with three examples in two languages, laid every scene out on one board of
    # the whole lesson, far more than a screen holds. Fix: a scene can wipe the board (`clean_board`), and the scenes
    # from it on share a board of their own.
    scene_list = _lesson_scenes()[:2] + [_build_pronoun_scene("s05", "er", "he"), _build_pronoun_scene("s06", "sie", "she")]
    lesson = chalkboard_lesson_service.build_lesson_boards(scene_list)
    harness.check("the wiped board holds only the words written on it since",
                  [cell["id"] for cell in lesson["s05"]["board"]["cells"]] == ["s05_word"], str(lesson["s05"]["board"]["cells"]))
    harness.check("nothing from before the wipe is carried or marked on it",
                  lesson["s05"]["carried"] == [] and lesson["s05"]["marked"] == [], str(lesson["s05"]))
    harness.check("each word of the lesson wipes again, so its scene shows its own word alone",
                  [cell["id"] for cell in lesson["s06"]["board"]["cells"]] == ["s06_word"] and lesson["s06"]["carried"] == [],
                  str(lesson["s06"]))
    harness.check("the scenes before the first wipe keep their shared board",
                  [cell["id"] for cell in lesson["s02"]["board"]["cells"]] == ["ich", "du", "wir"], str(lesson["s02"]["board"]))
    event_list = [{"animation": animation["animation"], **event} for animation in scene_list[2]["animations"] for event in animation["events"]]
    report = _check(scene_list[2]["web_data"], event_list)
    harness.check("the contract takes a wiped board with six sentences", report.ok, report.render_summary())
    layout = _lesson_render(scene_list[2], lesson)
    texts = {text["id"]: text for text in layout["snapshots"][-1]["texts"]}
    harness.check("a word and six sentences under the faces: no two overlap", not _crossings(texts), str(_crossings(texts)))
    harness.check("the taught word stays at least 90 px tall",
                  min(text["screenLineHeightPx"] for key, text in texts.items() if key.startswith("cell:")) >= MIN_TAUGHT_WORD_PX)
    harness.check("nothing is cut off by the frame",
                  all(text["box"][0] >= 0 and text["box"][2] <= 1080 and text["box"][3] <= 1920 for text in texts.values()))
    harness.check("no word of the scenes before the wipe is drawn", not any("cell:ich" in name for name in texts), str(sorted(texts)))


PARTS_DATA = {"parts": ["singular", "plural"], "part_titles": {"plural": "Mehrzahl"}, "underline": "yellow", "title_written": False,
              "cells": [{"id": "ich", "text": "ich", "note": "I", "frame": "box", "stage": 1, "part": "singular"},
                        {"id": "ihr", "text": "ihr", "note": "you all", "frame": "box", "colour": "blue", "stage": 1, "part": "plural"},
                        {"id": "sie", "text": "sie", "note": "they", "frame": "box", "stage": 2, "part": "plural"}],
              "sentences": [{"id": "lernt", "text": "Ihr lernt Deutsch.", "underline": "pink", "part": "plural"}]}


def test_every_part_has_a_heading_and_a_part_with_few_words_makes_them_large_and_spreads_its_stages():
    events = [{"animation": 1, "action": "write", "targets": ["ich"]}, {"animation": 2, "action": "go", "targets": ["plural"]}]
    layout, _ = _render(_build_spec(PARTS_DATA, events), "tall")
    texts = {text["id"]: text for text in layout["snapshots"][-1]["texts"]}
    harness.check("after the camera went to the second part, its heading is on the screen", "heading:plural" in texts, str(list(texts)))
    harness.check("the heading is the one `part_titles` gives", texts["heading:plural"]["text"] == "Mehrzahl", str(texts["heading:plural"]))
    harness.check("the heading is at the top of the screen", texts["heading:plural"]["box"][1] < 400, str(texts["heading:plural"]["box"]))
    first, second = texts["cell:ihr"], texts["cell:sie"]
    harness.check("a part with two stages makes its words larger than the 150 px of a full board", first["screenLineHeightPx"] >= 1.19 * 150,
                  str(first["screenLineHeightPx"]))
    harness.check("its stages are spread over the drawing area, not a narrow band", second["box"][1] - first["box"][1] >= 450,
                  f"{first['box']} {second['box']}")
    harness.check("nothing in the part overlaps", not _crossings(texts), str(_crossings(texts)))
    # a matrix lesson's later scene started on its second part and wrote the lesson's title ("Adding two matrices")
    # over that part's heading ("Times a number"): the title stays on the part the lesson's first scene started on
    first = {"slug": "s01", "web_data": PARTS_DATA, "animations": []}
    later = {"slug": "s02", "web_data": {**PARTS_DATA, "starts_on": "plural"}, "animations": []}
    lesson = chalkboard_lesson_service.build_lesson_boards([first, later])
    harness.check("the lesson board names the part its first scene started on", lesson["s02"]["board"].get("title_part") == "singular",
                  str(lesson["s02"]["board"].get("title_part")))
    layout, _ = _render(_build_spec(later["web_data"], [{"animation": 1, "action": "write", "targets": ["sie"]}]), "tall",
                        extra={"board": lesson["s02"]["board"]})
    texts = {text["id"]: text for text in layout["snapshots"][0]["texts"]}
    harness.check("a later scene starting on the second part shows that part's heading, not the lesson's title",
                  "heading:plural" in texts and texts["heading:plural"]["text"] == "Mehrzahl", str(list(texts)))
    unnamed = {**PARTS_DATA, "part_titles": {}}
    layout, _ = _render(_build_spec(unnamed, events), "tall")
    harness.check("a part with no title in `part_titles` is headed with its own name",
                  any(text["id"] == "heading:plural" and text["text"] == "Plural" for text in layout["snapshots"][-1]["texts"]))


def test_the_hand_finishes_each_animation_s_writing_inside_the_animation():
    data = {"title_written": False, "cells": [{"id": "du", "text": "du", "note": "you, one friend", "frame": "box", "stage": 1}],
            "sentences": [{"id": "lernt", "text": "Ihr lernt Deutsch.", "underline": "pink"}]}
    events = [{"animation": 1, "action": "write", "targets": ["du"]}, {"animation": 2, "action": "write", "targets": ["lernt"]}]
    layout, _ = _render(_build_spec(data, events), "tall")
    unfinished = [stroke for stroke in layout["penStrokes"] if stroke["end"] > ANIMATION_S * (int(stroke["begin"] // ANIMATION_S) + 1) - 0.05]
    harness.check("every stroke ends before the animation it began in", not unfinished, str(unfinished[:2]))
    harness.check("the last stroke ends before the scene's closing fade", layout["penStrokes"][-1]["end"] <= ANIMATION_S * 2 + 0.5 - 0.1)


def test_only_what_the_events_name_is_written_and_the_rest_is_on_the_board_silently():
    example = CONTRACT["example"]
    live_layout, _ = _render(_build_spec(example["data"], example["events"]), "tall")
    everything = [{"animation": 1, "action": "write", "targets": ["ich", "du"]},
                  {"animation": 2, "action": "arrow", "targets": ["ich->wir", "du->wir"]},
                  {"animation": 2, "action": "write", "targets": ["wir"]},
                  {"animation": 3, "action": "write", "targets": ["sum"]}]
    full_layout, _ = _render(_build_spec(example["data"], everything), "tall")
    live, full = live_layout["penStrokes"], full_layout["penStrokes"]
    harness.check("the scene that names little writes few strokes", 0 < len(live) < len(full), f"{len(live)} vs {len(full)}")
    first_event = min(event["animation"] for event in example["events"])
    harness.check("nothing is written before the first event's animation", min(stroke["begin"] for stroke in live) >= ANIMATION_S * (first_event - 1) - 0.01,
                  str(live[0]))
    ordered = all(live[index]["end"] <= live[index + 1]["begin"] + 1e-6 for index in range(len(live) - 1))
    harness.check("one hand: a stroke begins after the one before it ended", ordered, str(live[:3]))
    harness.check("a stroke ends before the scene's closing fade", max(stroke["end"] for stroke in full) <= ANIMATION_S * 3 + 0.5 - 0.5,
                  str(full[-1]))
    harness.check("every stroke has a length and a kind",
                  all(stroke["length"] > 0 and stroke["kind"] in ("word", "line") for stroke in full), str(full[:2]))


def test_a_layout_only_render_writes_the_same_report_and_keyframes_without_a_video():
    """Defect: every case of this file encoded a whole video it never read, 25 to 55 s a render, and the file took most
    of an hour. Fix: a `layoutOnly` timeline seeks only the frames the crossing check samples and makes no video; its
    report and keyframes must be the ones the full render makes, or the layout tests would check another scene."""

    example = CONTRACT["example"]
    spec = _build_spec(example["data"], example["events"])
    full_layout, full_dir = _render(spec, "tall", with_video=True)
    quick_layout, quick_dir = _render(spec, "tall")
    harness.check("the layout-only render makes no video", not (quick_dir / "video.mp4").exists())
    harness.check("the full render still makes its video", (full_dir / "video.mp4").is_file())
    harness.check("both renders write the same layout report", quick_layout == full_layout,
                  f"{len(json.dumps(quick_layout))} vs {len(json.dumps(full_layout))} characters")
    # the same picture, not the same bytes: on a busy machine the browser draws the board's photo a hair differently from one render to the
    # next (measured between two equal renders: 0.002 of 255 grey levels on average); a missing word changes it by far more
    keyframes = [[np.asarray(Image.open(frame).convert("L")).astype(int) for frame in sorted((folder / "keyframes").glob("*.png"))]
                 for folder in (full_dir, quick_dir)]
    changes = [float(np.abs(full - quick).mean()) for full, quick in zip(*keyframes)]
    harness.check("both renders keep the same keyframes",
                  len(keyframes[0]) == len(keyframes[1]) > 0 and max(changes) < 0.02, f"{len(keyframes[0])} vs {len(keyframes[1])}, changed by {changes}")


def test_the_board_is_chosen_by_the_videos_seed():
    example = CONTRACT["example"]
    spec = _build_spec(example["data"], example["events"])
    stills = {}
    for seed in ("video-a", "video-a", "video-b"):
        animations = [{"index": number, "start": 2.0 * (number - 1), "end": 2.0 * number} for number in range(1, 4)]
        timeline, _ = timeline_compile_service.compile_timeline(
            VisualSpec.model_validate(spec), {"slug": "s01-chalk", "animations": animations, "duration": 6.5}, FORMATS["wide"], 30)
        timeline["videoSeed"] = seed
        timeline["layoutOnly"] = True                          # the keyframes are enough; the video is never read
        work_dir = Path(tempfile.mkdtemp())
        (work_dir / "timeline.json").write_text(json.dumps(timeline), encoding="utf-8")
        scene_render_service.render_scene(timeline_path=work_dir / "timeline.json", scene_dir=work_dir)
        keyframes = sorted((work_dir / "keyframes").glob("*.png"))
        stills.setdefault(seed, []).append(keyframes[0].read_bytes())
    harness.check("one video's seed gives the same board on every render", stills["video-a"][0] == stills["video-a"][1])
    harness.check("another video's seed gives another board", stills["video-a"][0] != stills["video-b"][0])


def _stroke_track(strokes: list[tuple[float, float, str, str]],
                  seconds: float,
                  seed: str = "video-a") -> np.ndarray:
    narration = np.zeros(int(seconds * RATE), dtype=np.float32)

    return sound_effect_service.add_pen_sounds(narration=narration, rate=RATE, strokes=strokes, seed=seed)


def test_the_chalk_sounds_only_while_a_stroke_is_written_and_once_for_each_stroke():
    strokes = [(1.0, 1.6, "word", "white"), (2.0, 2.3, "word", "white"), (3.0, 4.2, "line", "yellow"),
               (5.0, 5.15, "word", "white")]
    track = _stroke_track(strokes, 7.0)

    def energy(begin: float, end: float) -> float:
        return float(np.sum(np.abs(track[int(begin * RATE): int(end * RATE)])))

    def level(begin: float, end: float) -> float:
        return energy(begin, end) / max(1, int((end - begin) * RATE))

    harness.check("silence before the first pen-down", energy(0.0, 0.99) == 0.0)
    for index, (begin, end, kind, _) in enumerate(strokes):
        harness.check(f"stroke {index + 1} ({kind}) is heard while it is written", energy(begin, end) > 0.0)
        next_begin = strokes[index + 1][0] if index + 1 < len(strokes) else 7.0
        # after the pen lifts only the room's short echo is left, and it dies away well before the next pen-down
        quiet_from = end + 0.3
        harness.check(f"near silence at the pen-up of stroke {index + 1} until the next pen-down",
                      level(quiet_from, next_begin - 0.001) < 0.05 * level(begin, end),
                      f"{level(quiet_from, next_begin - 0.001):.6f} against {level(begin, end):.6f}")
    peaks = [float(np.max(np.abs(track[int(begin * RATE): int((begin + 0.04) * RATE)]))) for begin, _, _, _ in strokes]
    harness.check("each stroke opens with its tap", all(peak > 0.0 for peak in peaks), str(peaks))
    harness.check("the chalk stays under its ceiling", float(np.max(np.abs(track))) <= sound_effect_service.PEN_CEILING + 1e-6,
                  str(np.max(np.abs(track))))
    # a circle is one stroke and sounds like one: inside the stroke, away from its two ramps, the scratch is steady
    # (the recordings hold only short fading strokes, and a slice of them sounds like several)
    window = int(0.05 * RATE)
    steady = track[int(3.25 * RATE): int(3.95 * RATE)]
    levels = np.array([np.sqrt(np.mean(steady[at: at + window] ** 2)) for at in range(0, len(steady) - window, window)])
    harness.check("a long stroke is one steady scratch, not several", float(levels.std() / levels.mean()) < 0.35,
                  f"{levels.std() / levels.mean():.2f}")


def test_a_chalk_colour_keeps_its_sound_for_the_whole_video():
    # two strokes of one colour sound alike (a stick's own pitch and tone), another colour differs
    def spectral_centre(samples: np.ndarray) -> float:
        spectrum = np.abs(np.fft.rfft(samples))
        return float((np.arange(len(spectrum)) * spectrum).sum() / spectrum.sum())

    strokes = [(1.0, 2.0, "word", "white"), (3.0, 4.0, "word", "white"), (5.0, 6.0, "word", "pink"),
               (7.0, 8.0, "word", "pink")]
    track = _stroke_track(strokes, 9.0)
    centres = [spectral_centre(track[int((begin + 0.2) * RATE): int((end - 0.2) * RATE)]) for begin, end, _, _ in strokes]
    same = max(abs(centres[0] - centres[1]), abs(centres[2] - centres[3]))
    harness.check("strokes of one colour sound alike", same < 0.15 * min(centres), str(centres))
    # there are only the owner's two chalk sounds: a third colour takes the first one again
    harness.check("there are exactly two chalk sounds, the second the first pitched a little higher",
                  len(sound_effect_service.PEN_STICKS) == 2
                  and sound_effect_service.PEN_STICKS[0]["recording"] == sound_effect_service.PEN_STICKS[1]["recording"]
                  and 1.0 < sound_effect_service.PEN_STICKS[1]["pitch"] / sound_effect_service.PEN_STICKS[0]["pitch"] < 1.2)
    three = [(1.0, 2.0, "word", "white"), (3.0, 4.0, "word", "pink"), (5.0, 6.0, "word", "yellow")]
    track = _stroke_track(three, 7.0)
    centres = [spectral_centre(track[int((begin + 0.2) * RATE): int((end - 0.2) * RATE)]) for begin, end, _, _ in three]
    harness.check("a third colour sounds like the first", abs(centres[2] - centres[0]) < 0.15 * centres[0], str(centres))


def test_prepared_parts_make_no_sound_and_a_video_s_seed_decides_the_sound():
    narration = np.zeros(RATE * 3, dtype=np.float32)
    silent = sound_effect_service.add_pen_sounds(narration=narration, rate=RATE, strokes=[], seed="video-a")
    harness.check("a scene that writes nothing live adds no sound", not np.any(silent))
    profile = [0.3, 1.0, 0.6]
    plan = sound_effect_service.build_pen_plan([{"start": 10.0, "penStrokes": [{"begin": 1.0, "end": 1.5, "kind": "word", "colour": "white",
                                                                              "profile": profile},
                                                                             {"begin": 2.0, "end": 2.5, "kind": "line"}]},
                                                {"start": 30.0, "penStrokes": []}, {"start": 40.0}])
    harness.check("a stroke's time in the video is its scene's start plus its own and its speed profile goes with it",
                  plan == [(11.0, 11.5, "word", "white", profile), (12.0, 12.5, "line", "white", None)], str(plan))
    strokes = [(0.5, 1.2, "word", "white"), (1.5, 2.2, "line", "yellow")]
    first = _stroke_track(strokes, 3.0, "video-a")
    again = _stroke_track(strokes, 3.0, "video-a")
    other = _stroke_track(strokes, 3.0, "video-b")
    harness.check("one video sounds the same on every render", np.array_equal(first, again))
    harness.check("another video sounds different", not np.array_equal(first, other))
    voice = np.full(RATE * 3, 0.3, dtype=np.float32)
    mixed = sound_effect_service.add_pen_sounds(narration=voice, rate=RATE, strokes=strokes, seed="video-a")
    harness.check("the narration under the chalk keeps its length and is not replaced", len(mixed) == len(voice)
                  and np.allclose(mixed[:int(0.4 * RATE)], 0.3))


def test_the_chalkboard_is_a_tall_template_and_the_scene_arrival_effect_is_left_out():
    harness.check("a tall run may offer the chalkboard", "chalkboard" in config.settings.render.tall_templates)
    animations = [{"index": 1, "start": 0.0, "end": 2.0}, {"index": 2, "start": 2.0, "end": 4.0}]
    planned = sound_effect_service.build_effect_plan([{"start": 5.0, "timeline": {"template": "chalkboard", "animations": animations,
                                                                                  "events": [{"animation": 1, "action": "write"}]}}],
                                                     sound_set="arcade")
    harness.check("the board's arrival makes no sound: the board carries over", planned == [], str(planned))
    sound_list = json.loads((config.PLAYBOOK_ROOT / "assets" / "sound" / "index.json").read_text(encoding="utf-8"))["sounds"]
    ids = {sound["id"] for sound in sound_list}
    harness.check("both chalk recordings are in the sound library with their files",
                  set(sound_effect_service.PEN_RECORDINGS) <= ids
                  and all((config.PLAYBOOK_ROOT / "assets" / "sound" / sound["file"]).is_file()
                          for sound in sound_list if sound["id"] in sound_effect_service.PEN_RECORDINGS))


TWO_PART_DATA = {"parts": ["singular", "plural"], "underline": "yellow",
                 "cells": [{"id": "ich", "text": "ich", "note": "I", "frame": "box", "stage": 1, "part": "singular"},
                           {"id": "wir", "text": "wir", "frame": "circle", "colour": "yellow", "stage": 2, "part": "singular"},
                           {"id": "ihr", "text": "ihr", "frame": "box", "colour": "blue", "stage": 1, "part": "plural"}],
                 "sentences": [{"id": "sum", "text": "ich + du = wir", "underline": "pink", "part": "singular"},
                               {"id": "lernt", "text": "ihr lernt", "part": "plural"}]}
TWO_PART_EVENTS = [{"animation": 1, "action": "write", "targets": ["wir"]}, {"animation": 2, "action": "write", "targets": ["sum"]},
                   {"animation": 3, "action": "go", "targets": ["plural"]}, {"animation": 3, "action": "write", "targets": ["ihr"]},
                   {"animation": 4, "action": "write", "targets": ["lernt"]}]


def test_a_go_names_a_part_the_board_has():
    report = _check(TWO_PART_DATA, TWO_PART_EVENTS)
    harness.check("a board of two parts with a `go` to its second part passes its checks", report.ok, report.render_summary())
    broken = _check(TWO_PART_DATA, [{"animation": 1, "action": "go", "targets": ["middle"]}])
    harness.check("a `go` to a part the board lacks is refused", "EVENT_TARGET_UNKNOWN" in harness.codes(broken),
                  broken.render_summary())


def test_the_camera_rests_with_a_drift_and_glides_to_the_part_the_hand_writes_on():
    layout, _ = _render(_build_spec(TWO_PART_DATA, TWO_PART_EVENTS), "tall")
    snapshots = layout["snapshots"]
    shown = [{text["id"] for text in snapshot["texts"]} for snapshot in snapshots]
    harness.check("the first part is on the screen while the camera rests there and the second part is not measured",
                  "cell:ich" in shown[0] and "cell:ihr" not in shown[0], str(shown[0]))
    harness.check("after the glide the second part is on the screen and the first is not",
                  "cell:ihr" in shown[-1] and "cell:ich" not in shown[-1], str(shown[-1]))
    title_x = [next(text["box"][0] for text in snapshot["texts"] if text["id"] == "title") for snapshot in snapshots[:2]]
    harness.check("at rest the board drifts by a few pixels and no more", 0.5 < abs(title_x[0] - title_x[1]) < 25, str(title_x))
    live = layout["penStrokes"]
    glide_start = max(stroke["end"] for stroke in live if stroke["begin"] < 2 * ANIMATION_S)
    first_on_second = min(stroke["begin"] for stroke in live if stroke["begin"] > 2 * ANIMATION_S)
    harness.check("the hand waits for the camera: the first stroke on the second part begins about 3 s after the last on the first",
                  first_on_second - glide_start > 2.5, f"{glide_start} then {first_on_second}")


def test_the_hand_is_slower_in_curves_and_quicker_on_an_underline_and_reports_its_speed():
    layout, _ = _render(_build_spec(TWO_PART_DATA, TWO_PART_EVENTS), "tall")
    live = layout["penStrokes"]
    harness.check("every live stroke reports 24 speeds, its fastest 1",
                  all(len(stroke["profile"]) == 24 and abs(max(stroke["profile"]) - 1) < 1e-6 for stroke in live), str(live[0]))
    circle = next(stroke for stroke in live if stroke["colour"] == "yellow" and stroke["kind"] == "line")
    harness.check("a curve slows the hand: the circle's speed falls well below its fastest", min(circle["profile"]) < 0.85, str(circle["profile"]))
    harness.check("the hand speeds up at a stroke's start and slows at its end", circle["profile"][0] < 0.7 and circle["profile"][-1] < 0.7,
                  str(circle["profile"]))

    def pixels_a_second(stroke: dict) -> float:
        return stroke["length"] / (stroke["end"] - stroke["begin"])

    underline = next(stroke for stroke in live if stroke["colour"] == "pink")
    harness.check("an underline is written much faster than a circle", pixels_a_second(underline) > 1.5 * pixels_a_second(circle),
                  f"{pixels_a_second(underline):.0f} against {pixels_a_second(circle):.0f} px a second")


MATHS_DATA = {"cells": [{"id": "frac", "math": "\\frac{a + b}{2}", "note": "der Bruch", "colour": "yellow", "stage": 1},
                        {"id": "pow", "math": "x^{2} + 1", "frame": "box", "stage": 1},
                        {"id": "root", "math": "\\sqrt{x + 4}", "colour": "blue", "stage": 2},
                        {"id": "mat", "math": "\\begin{pmatrix} 1 & 2 \\\\ 3 & 4 \\end{pmatrix}", "colour": "pink", "stage": 2}]}
MATHS_EVENTS = [{"animation": 1, "action": "write", "targets": ["frac"]}, {"animation": 2, "action": "write", "targets": ["pow"]},
                {"animation": 3, "action": "write", "targets": ["root"]}, {"animation": 4, "action": "write", "targets": ["mat"]}]


def test_a_cell_holds_a_formula_instead_of_a_word_and_needs_one_of_the_two():
    report = _check(MATHS_DATA, MATHS_EVENTS)
    harness.check("a board of formulas passes its checks", report.ok, report.render_summary())
    empty = _check({"cells": [{"id": "nothing", "stage": 1}]}, [])
    harness.check("a cell with neither a `text` nor a `math` is refused", "SPEC_SCHEMA" in harness.codes(empty), empty.render_summary())


def test_a_formula_not_written_yet_draws_nothing_and_the_board_still_draws_defect():
    # Defect: "+ Formula" in the studio adds a cell whose formula is empty, and the board page stopped with "text is not
    # iterable". Fix: a cell that has a formula is a formula even while it is empty, and an empty one draws nothing.
    data = {"title_written": False, "cells": [{"id": "w", "text": "wir", "stage": 1}, {"id": "f", "math": "", "stage": 1}]}
    events = [{"animation": 1, "action": "write", "targets": ["w", "f"]}]
    layout, _ = _render(_build_spec(data, events), "tall", extra={"fps": 4})
    owners = _owner_boxes(layout["penStrokes"])
    harness.check("the word beside the empty formula is written", "cell:w" in owners, sorted(owners))
    harness.check("the empty formula writes no chalk", "cell:f" not in owners, sorted(owners))


def test_the_chalkboard_writes_a_fraction_a_power_a_root_and_a_matrix_stroke_by_stroke():
    layout, _ = _render(_build_spec(MATHS_DATA, MATHS_EVENTS), "tall")
    texts = {text["id"]: text for text in layout["snapshots"][-1]["texts"]}
    harness.check("every formula is on the board", {"cell:frac", "cell:pow", "cell:root", "cell:mat"} <= set(texts), str(sorted(texts)))
    outside = [text_id for text_id, text in texts.items()
               if text["box"][0] < 0 or text["box"][2] > 1080 or text["box"][1] < 0 or text["box"][3] > 1920]
    harness.check("no formula is cut off by the frame", not outside, str(outside))
    small = [f"{text_id} {text['screenLineHeightPx']}" for text_id, text in texts.items()
             if text_id.startswith("cell:") and text["screenLineHeightPx"] < MIN_WORD_PX * 1.2]
    harness.check("the smallest part of a formula (a power, a matrix cell) is still large enough for a phone", not small, str(small))
    boxes = {text_id: text["box"] for text_id, text in texts.items()}
    crossed = [(first, second) for first in boxes for second in boxes if first < second
               and min(boxes[first][2], boxes[second][2]) - max(boxes[first][0], boxes[second][0]) > 4
               and min(boxes[first][3], boxes[second][3]) - max(boxes[first][1], boxes[second][1]) > 4]
    harness.check("no two formulas or notes stand on each other", not crossed, str(crossed))
    live = layout["penStrokes"]
    lines = [stroke for stroke in live if stroke["kind"] == "line"]
    # a fraction's bar, a root's sign with its bar, a matrix's two brackets, a power's box (four sides)
    harness.check("the bar, the root's sign, the brackets and the box are written as lines", len(lines) >= 8, str(len(lines)))
    harness.check("each formula is written one stroke after another with one hand",
                  all(live[index]["end"] <= live[index + 1]["begin"] + 1e-6 for index in range(len(live) - 1)))
    harness.check("each stroke reports its speed for the chalk sound", all(len(stroke["profile"]) == 24 for stroke in live))
    plan = sound_effect_service.build_pen_plan([{"start": 0.0, "penStrokes": live}])
    track = _stroke_track(plan, live[-1]["end"] + 1.0)
    harness.check("the chalk sounds while the formulas are written", float(np.abs(track).max()) > 0.0)



def test_a_mark_can_ring_the_one_word_of_a_sentence_the_voice_points_at():
    # Defect: the voice said "in a question, the word comes after the verb" over "Kommst du mit?", and the board could
    # only underline the whole question, so nothing showed which word was meant. Fix: a sentence's `mark_word` makes
    # its `mark` ring that word alone; a word the sentence does not hold leaves the whole sentence marked.
    def _mark_and_sentence(mark_word: str) -> tuple[list, list]:
        spec = {"template": "chalkboard", "header": "du", "web_data": {
                    "underline": "yellow", "cells": [{"id": "du", "text": "du", "note": "you", "frame": "box", "stage": 1}],
                    "sentences": [{"id": "q", "text": "Kommst du mit?", "underline": "white", "mark_word": mark_word}]},
                "animations": [{"animation": 1, "events": [{"action": "write", "targets": ["du"]}]},
                          {"animation": 2, "events": [{"action": "write", "targets": ["q"]}]},
                          {"animation": 3, "events": [{"action": "mark", "targets": ["q"]}]}]}
        layout, _ = _render(spec, "tall")
        boxes = _owner_boxes(layout["penStrokes"])
        return boxes["mark:q"], boxes["sentence:q"]

    mark, sentence = _mark_and_sentence("du")
    width = sentence[2] - sentence[0]
    harness.check("the mark rings the second word only: right of the sentence's first word, and short",
                  mark[0] > sentence[0] + 0.3 * width and mark[2] < sentence[2] - 0.2 * width and mark[2] - mark[0] < 0.3 * width,
                  f"mark {mark}, sentence {sentence}")
    mark, sentence = _mark_and_sentence("ihr")
    harness.check("a word the sentence does not hold marks the whole sentence",
                  mark[0] < sentence[0] + 0.05 * width and mark[2] > sentence[2] - 0.05 * width, f"mark {mark}, sentence {sentence}")


PRESENTER_FACE = {"left": 800, "top": 150, "right": 1020, "bottom": 370, "contentTop": 400, "titleRight": 760}
SPEAKER_FACE = {"faces": [{"id": "finn", "face": "young-man-finn", "left": 350, "top": 410, "right": 730, "bottom": 790}], "contentTop": 820}


def test_a_taught_word_with_six_examples_under_two_faces_is_clearly_the_biggest_writing_defect():
    # Defect: a taught word ("sie") with three German examples and their English lines, under the presenter's and the
    # speaker's faces, was written 84 px high, no bigger than the examples (64 and 58 px): the word fell to its smallest
    # size while the six sentences kept theirs, and its meaning ("she") was 46 px, hard to read on a phone and
    # touching the word's box. Fix: the sentences (the English lines first) and their gaps shrink before the word does,
    # a sentence is at most 62 percent of the word, the word is written at 85 percent of its size at least, and the
    # meaning stands clear of the box.
    scene = _build_pronoun_scene("sie", "sie", "she")
    spec = {"template": "chalkboard", "header": "sie: she", "web_data": scene["web_data"], "animations": scene["animations"]}
    layout, _ = _render(spec, "tall", extra={"characterFaces": SPEAKER_FACE, "presenterFace": PRESENTER_FACE, "fps": 4})
    texts = {text["id"]: text for text in layout["snapshots"][-1]["texts"]}
    em = {name: text["screenLineHeightPx"] / 1.2 for name, text in texts.items()}
    word, note = em["cell:sie_word"], em["note:sie_word"]
    german = max(size for name, size in em.items() if name.startswith("sentence:") and "_de" in name)
    english = max(size for name, size in em.items() if name.startswith("sentence:") and "_en" in name)
    # measured in the 680 px between the faces and the band a phone's player covers: word 82, German 48, English 43, meaning 45
    # (the defect's word was 1.3 times its examples, so the share below is what tells it apart)
    harness.check("the taught word is written at 80 px or more", word >= 80, f"{word:.0f} px")
    harness.check("the taught word is at least 1.7 times the German examples and larger than the English lines",
                  word >= 1.7 * german and english < german, f"word {word:.0f}, German {german:.0f}, English {english:.0f}")
    harness.check("the meaning under the word is 44 px or more", note >= 44, f"{note:.0f} px")
    boxes = _owner_boxes(layout["penStrokes"])
    gap = boxes["note:sie_word"][1] - boxes["frame:sie_word"][3]
    harness.check("the meaning stands clear of the word's box by a fifth of its size", gap >= 0.2 * note, f"{gap:.0f} px under {note:.0f} px")
    crossed = [(first, second) for first, a in texts.items() for second, b in texts.items() if first < second
               and min(a["box"][2], b["box"][2]) - max(a["box"][0], b["box"][0]) > 4
               and min(a["box"][3], b["box"][3]) - max(a["box"][1], b["box"][1]) > 4]
    harness.check("no two writings overlap and the last line ends above the captions' band",
                  not crossed and max(text["box"][3] for text in texts.values()) <= 1920 - 270 + 10, str(crossed))


def test_capitals_the_font_draws_like_lowercase_letters_are_written_taller_defect():
    # Defect: the pen font draws its capital S as a larger s and its Z as a z, so "Sie heißt Zoe." read "sie heißt
    # zoe." and a German lesson, which teaches capitals, showed none. Fix: a capital the font draws low is lifted to the
    # height of the capitals it draws well, and an umlaut's dots rise with it.
    pairs = [("S", "s"), ("Z", "z"), ("C", "c"), ("V", "v")]          # a board holds 8 words
    cells = [{"id": f"{kind}{index}", "text": letter, "stage": 1 + index // 4} for index, pair in enumerate(pairs)
             for kind, letter in zip(("up", "low"), pair)]
    events = [{"animation": 1, "action": "write", "targets": [cell["id"] for cell in cells]}]
    layout, _ = _render(_build_spec({"title_written": False, "cells": cells}, events), "tall", extra={"fps": 4})
    boxes = _owner_boxes(layout["penStrokes"])
    for index, (upper, lower) in enumerate(pairs):
        up, low = boxes[f"cell:up{index}"], boxes[f"cell:low{index}"]
        ratio = (up[3] - up[1]) / (low[3] - low[1])
        harness.check(f"the capital {upper} is at least 1.35 times as high as the lowercase {lower}", ratio >= 1.35, f"{ratio:.2f}")


def test_a_mark_on_a_word_with_a_box_goes_over_the_box_and_is_not_a_second_frame_defect():
    # Defect: "rings the word again" on a word in a chalk box drew an oval over the box, so the word looked framed twice.
    # Fix: the mark goes over the box itself, thicker and in the mark's colour; a word with no frame is still ringed.
    data = {"title_written": False, "cells": [{"id": "w", "text": "wir", "frame": "box", "stage": 1},
                                              {"id": "plain", "text": "du", "stage": 2}]}
    events = [{"animation": 1, "action": "write", "targets": ["w", "plain"]}, {"animation": 2, "action": "mark", "targets": ["w", "plain"]}]
    layout, _ = _render(_build_spec(data, events), "tall", extra={"fps": 4})
    boxes = _owner_boxes(layout["penStrokes"])
    frame, mark = boxes["frame:w"], boxes["mark:w"]
    harness.check("the mark on a boxed word covers the box and no more", all(abs(a - b) <= 6 for a, b in zip(frame, mark)),
                  f"frame {frame}, mark {mark}")
    plain, ring = boxes["cell:plain"], boxes["mark:plain"]
    harness.check("a word with no frame is still ringed, the ring wider and higher than the word",
                  ring[0] < plain[0] and ring[2] > plain[2] and ring[1] < plain[1] and ring[3] > plain[3], f"word {plain}, ring {ring}")


def test_a_word_or_sentence_the_teacher_moved_stands_where_it_was_dragged_and_the_rest_stay():
    # The studio lets a person drag a word or a sentence on the board; the scene keeps the drag as `move`, a fraction
    # of the frame's width and height. The moved word's frame and meaning go with it, and nothing else moves.
    width, height = FORMATS["tall"]
    still = {"title_written": False,
             "cells": [{"id": "w", "text": "wir", "note": "we", "frame": "box", "stage": 1}, {"id": "du", "text": "du", "stage": 2}],
             "sentences": [{"id": "s", "text": "ich + du = wir"}]}
    moved = json.loads(json.dumps(still))
    moved["cells"][0]["move"] = [0.1, -0.05]
    moved["sentences"][0]["move"] = [-0.05, 0.02]
    events = [{"animation": 1, "action": "write", "targets": ["w", "du", "s"]}]
    harness.check("the contract takes a move on a word and a sentence", _check(moved, events).ok, _check(moved, events).render_summary())
    three = json.loads(json.dumps(moved))
    three["cells"][0]["move"] = [0.1, 0.1, 0.1]
    harness.check("the contract refuses a move that is not two numbers", not _check(three, events).ok, "")
    before = _owner_boxes(_render(_build_spec(still, events), "tall", extra={"fps": 4})[0]["penStrokes"])
    after = _owner_boxes(_render(_build_spec(moved, events), "tall", extra={"fps": 4})[0]["penStrokes"])
    for owner, (dx, dy) in {"cell:w": (0.1, -0.05), "frame:w": (0.1, -0.05), "note:w": (0.1, -0.05),
                            "sentence:s": (-0.05, 0.02), "cell:du": (0, 0)}.items():
        shift = (after[owner][0] - before[owner][0], after[owner][1] - before[owner][1])
        harness.check(f"{owner} moved by its move, within 3 px", abs(shift[0] - dx * width) <= 3 and abs(shift[1] - dy * height) <= 3,
                      f"moved {shift}, expected {(dx * width, dy * height)}")


def test_a_word_put_in_its_own_place_stands_there_and_another_word_added_never_pushes_it_defect():
    # Defect: a drag was kept only as a distance from the place the board gives, so a word added to the board moved the
    # rows and the dragged word slid away from where the person put it.
    # Fix: a word or sentence with `at` (its middle, as fractions of the frame) stands there and takes no room in the rows.
    width, height = FORMATS["tall"]
    board = {"title_written": False,
             "cells": [{"id": "w", "text": "wir", "note": "we", "frame": "box", "stage": 1, "at": [0.3, 0.25]},
                       {"id": "du", "text": "du", "stage": 2}],
             "sentences": [{"id": "s", "text": "ich + du = wir", "at": [0.5, 0.7]}]}
    events = [{"animation": 1, "action": "write", "targets": ["w", "du", "s"]}]
    harness.check("the contract takes an `at` on a word and a sentence", _check(board, events).ok, _check(board, events).render_summary())
    outside = json.loads(json.dumps(board))
    outside["cells"][0]["at"] = [1.2, 0.5]
    harness.check("the contract refuses a place off the frame", not _check(outside, events).ok, "")
    more = json.loads(json.dumps(board))
    more["cells"].append({"id": "er", "text": "er", "stage": 1})
    more_events = [{"animation": 1, "action": "write", "targets": ["w", "du", "er", "s"]}]
    before = _owner_boxes(_render(_build_spec(board, events), "tall", extra={"fps": 4})[0]["penStrokes"])
    after = _owner_boxes(_render(_build_spec(more, more_events), "tall", extra={"fps": 4})[0]["penStrokes"])
    frame_box = before["frame:w"]
    middle = ((frame_box[0] + frame_box[2]) / 2, (frame_box[1] + frame_box[3]) / 2)
    harness.check("the placed word's frame stands across at its place, within 3 px", abs(middle[0] - 0.3 * width) <= 3, f"{middle}")
    sentence = before["sentence:s"]
    harness.check("the placed sentence stands at its place, within a line's height",
                  abs((sentence[0] + sentence[2]) / 2 - 0.5 * width) <= 3 and abs((sentence[1] + sentence[3]) / 2 - 0.7 * height) <= 0.05 * height,
                  f"{sentence}")
    for owner in ["cell:w", "frame:w", "note:w", "sentence:s"]:
        shift = max(abs(a - b) for a, b in zip(before[owner], after[owner]))
        harness.check(f"{owner} stays put when a word is added, within 1 px", shift <= 1, f"{before[owner]} then {after[owner]}")


def test_a_line_a_person_drew_on_the_board_is_chalked_where_they_drew_it_and_a_word_can_be_underlined_defect():
    # Defect: nothing a person drew with a finger or a mouse could be kept, and a word had no line under it.
    # Fix: `drawings` holds each drawn line as points (fractions of the frame), written by a `write` naming its id;
    # a cell's `underline` draws a chalk line under its word, written with it.
    width, height = FORMATS["tall"]
    board = {"title_written": False,
             "cells": [{"id": "w", "text": "wir", "stage": 1, "underline": "pink"}],
             "drawings": [{"id": "drawing", "points": [[0.2, 0.8], [0.7, 0.85]]},
                          {"id": "drawing2", "points": [[0.2, 0.6], [0.3, 0.65], [0.4, 0.6]], "arrow": True, "colour": "yellow"}]}
    events = [{"animation": 1, "action": "write", "targets": ["w", "drawing", "drawing2"]}]
    harness.check("the contract takes drawings and a word's underline", _check(board, events).ok, _check(board, events).render_summary())
    outside = json.loads(json.dumps(board))
    outside["drawings"][0]["points"][0] = [1.4, 0.5]
    harness.check("the contract refuses a drawn point off the frame", not _check(outside, events).ok, "")
    boxes = _owner_boxes(_render(_build_spec(board, events), "tall", extra={"fps": 4})[0]["penStrokes"])
    line = boxes.get("drawing:drawing")
    harness.check("the drawn line is written", line is not None, f"{sorted(boxes)}")
    if line:
        harness.check("the drawn line runs where it was drawn, within 12 px",
                      abs(line[0] - 0.2 * width) <= 12 and abs(line[2] - 0.7 * width) <= 12 and abs(line[1] - 0.8 * height) <= 12,
                      f"{line}")
    harness.check("the pen stroke with its head is written", "drawing:drawing2" in boxes, f"{sorted(boxes)}")
    under, word = boxes.get("line:w"), boxes.get("cell:w")
    harness.check("the word's underline is written under the word", under is not None and word is not None and under[1] >= word[1]
                  and abs((under[0] + under[2]) / 2 - (word[0] + word[2]) / 2) <= 0.1 * width, f"{under} under {word}")


def test_an_arrow_between_two_words_bends_round_a_word_standing_between_them_defect():
    # Defect: an arrow drawn from one word to another ran straight through a third word standing between them.
    # Fix: the board bends the arrow round the word in its way, out of the row.
    board = {"title_written": False,
             "cells": [{"id": "a", "text": "ich", "stage": 1}, {"id": "c", "text": "und", "stage": 1}, {"id": "b", "text": "du", "stage": 1}],
             "arrows": [{"from": "a", "to": "b"}]}
    events = [{"animation": 1, "action": "write", "targets": ["a", "c", "b"]}, {"animation": 1, "action": "arrow", "targets": ["a->b"]}]
    harness.check("the scene passes the contract", _check(board, events).ok, _check(board, events).render_summary())
    boxes = _owner_boxes(_render(_build_spec(board, events), "wide", extra={"fps": 4})[0]["penStrokes"])
    arrow, middle = boxes.get("arrow:a->b"), boxes.get("cell:c")
    harness.check("the arrow and the middle word are written", arrow is not None and middle is not None, f"{sorted(boxes)}")
    if arrow and middle:
        harness.check("the arrow leaves the row above or below the middle word", arrow[1] < middle[1] or arrow[3] > middle[3],
                      f"arrow {arrow}, middle word {middle}")


def test_a_typed_one_slash_two_is_drawn_as_a_fraction_defect():
    # Defect: a teacher who typed `1/2 + 1/4 = 3/4` saw the slashes written in one line; only LaTeX's `\frac{1}{2}` drew a
    # fraction. Fix: a slash between two whole numbers is drawn as a fraction, its top over its bar over its bottom; a
    # slash between letters (`km/h`) stays a slash.
    board = {"title_written": False,
             "cells": [{"id": "typed", "math": "1/2 + 1/4 = 3/4", "stage": 1}, {"id": "flat", "math": "12 + 14 = 34", "stage": 2},
                       {"id": "unit", "math": "km/h", "stage": 3}, {"id": "unit_flat", "math": "kmh", "stage": 4}]}
    events = [{"animation": 1, "action": "write", "targets": ["typed", "flat", "unit", "unit_flat"]}]
    harness.check("the scene passes the contract", _check(board, events).ok, _check(board, events).render_summary())
    boxes = _owner_boxes(_render(_build_spec(board, events), "wide", extra={"fps": 4})[0]["penStrokes"])
    typed, flat, unit, unit_flat = (boxes.get(f"cell:{name}") for name in ("typed", "flat", "unit", "unit_flat"))
    harness.check("the four formulas are written", None not in (typed, flat, unit, unit_flat), f"{sorted(boxes)}")
    if None not in (typed, flat, unit, unit_flat):
        height = lambda box: box[3] - box[1]
        harness.check("1/2 + 1/4 = 3/4 stands two numbers tall, as fractions do", height(typed) > 1.6 * height(flat),
                      f"typed {height(typed):.0f} px, one line {height(flat):.0f} px")
        harness.check("km/h stays one line, a slash between letters", height(unit) < 1.4 * height(unit_flat),
                      f"km/h {height(unit):.0f} px, kmh {height(unit_flat):.0f} px")


def test_an_arrow_over_a_row_of_three_arches_clear_of_the_middle_word_and_its_meaning_defect():
    # Defect: in a row of three words with their meanings, the arrow from the first word to the last started and ended
    # right beside the middle word, so its bend had no room and dipped in a deep U through the middle word's meaning.
    # Fix: the arrow leaves the first word from its top and enters the last word from its top, arching over the row.
    board = {"title_written": False,
             "cells": [{"id": "ich", "text": "ich", "note": "I", "stage": 1}, {"id": "du", "text": "du", "note": "you", "stage": 1},
                       {"id": "wir", "text": "wir", "note": "we", "stage": 1}],
             "arrows": [{"from": "ich", "to": "wir"}]}
    events = [{"animation": 1, "action": "write", "targets": ["ich", "du", "wir"]}, {"animation": 1, "action": "arrow", "targets": ["ich->wir"]}]
    harness.check("the scene passes the contract", _check(board, events).ok, _check(board, events).render_summary())
    for format_name in ("tall", "wide"):
        boxes = _owner_boxes(_render(_build_spec(board, events), format_name, extra={"fps": 4})[0]["penStrokes"])
        arrow, word, meaning = boxes.get("arrow:ich->wir"), boxes.get("cell:du"), boxes.get("note:du")
        harness.check(f"{format_name}: the arrow, the middle word and its meaning are written",
                      arrow is not None and word is not None and meaning is not None, f"{sorted(boxes)}")
        if arrow and word and meaning:
            above = arrow[3] <= word[1] + 4
            below = arrow[1] >= meaning[3] - 4
            harness.check(f"{format_name}: the whole arrow stays above the middle word or below its meaning", above or below,
                          f"arrow {arrow}, word {word}, meaning {meaning}")
