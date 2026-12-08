"""The `brush_photo` web template: its contract and example hold together, every tool list knows it, a scene compiles with the photo as a
file, and a box past the photo's edge, a box too small to mark, a note with no word, a mark naming two spots and a `paint_in` that is not
the first event are each refused by name. On the page, a circle goes round its box and never into it, an underline stands under its
box, a hand-written word stands beside its box and is small, a mark is drawn progressively and not at once, at most 2 marks stand at
once (a third and a new word take the oldest away), every mark stays inside the photo, a stroke has the gaps of a dry brush, and
`paint_in` brings the photo in by strokes: none of it at the start, part of it in the middle, all of it at the end."""

import json
import tempfile
from functools import lru_cache
from pathlib import Path

from PIL import Image

from support import harness
from support import page_probe

import config
from models.scene_plan_request import ScenePlanRequest
from models.validation_report import ValidationReport
from schemas.visual_spec import VisualSpec
from services import timeline_compile_service
from services import tool_index_service
from services import web_template_contract_service

PAGE = config.PLAYBOOK_ROOT / "renderer_web" / "templates" / "brush_photo.html"
PHOTO_SIZE = (1200, 800)                                       # drawn at 0.7 in the tall frame's content area: 840 x 560 pixels
SPOT_LIST = [{"id": "face", "x": 0.08, "y": 0.1, "w": 0.15, "h": 0.25, "note": "age 38"},
             {"id": "sign", "x": 0.4, "y": 0.72, "w": 0.4, "h": 0.12, "note": "1971"},
             {"id": "car", "x": 0.7, "y": 0.12, "w": 0.22, "h": 0.25}]
SECONDS_PER_EVENT = 3.0
EDGE_PX = 3                                                    # a mark may stand this far outside a box or the photo (anti-aliasing)
NEAR_PX = 120                                                  # the part of the photo round a box where its circle's pixels are counted
MARK_MIN_SECONDS = 0.6                                         # a hand takes 0.6 to 1.2 s for a stroke
MARK_MAX_SECONDS = 1.2
NOTE_MIN_PX = 40                                               # a hand-written word is 40 to 56 px high
NOTE_MAX_PX = 56
READ_SCRIPT = """
const state = window.brushState;
const spotList = %(spots)s;
const canvas = document.getElementById("markCanvas");
const data = canvas.getContext("2d").getImageData(0, 0, canvas.width, canvas.height).data;
const width = canvas.width;
const isAccent = (index) => data[index] > 200 && data[index + 1] > 150 && data[index + 2] < 110 && data[index + 3] > 200;
const countIn = (box) => {
  let count = 0;
  for (let y = Math.max(0, Math.floor(box.top)); y < Math.min(canvas.height, Math.ceil(box.bottom)); y += 1) {
    for (let x = Math.max(0, Math.floor(box.left)); x < Math.min(width, Math.ceil(box.right)); x += 1) {
      count += isAccent((y * width + x) * 4) ? 1 : 0;
    }
  }
  return count;
};
const bounds = {left: 1e9, top: 1e9, right: -1, bottom: -1, count: 0};
for (let y = 0; y < canvas.height; y += 1) {
  for (let x = 0; x < width; x += 1) {
    if (isAccent((y * width + x) * 4)) {
      bounds.left = Math.min(bounds.left, x); bounds.right = Math.max(bounds.right, x);
      bounds.top = Math.min(bounds.top, y); bounds.bottom = Math.max(bounds.bottom, y); bounds.count += 1;
    }
  }
}
const photo = state.photoRect;
const boxOf = (spot) => ({left: photo.left + spot.x * photo.width, top: photo.top + spot.y * photo.height,
                          right: photo.left + (spot.x + spot.w) * photo.width, bottom: photo.top + (spot.y + spot.h) * photo.height});
const grow = (box, pad) => ({left: box.left - pad, top: box.top - pad, right: box.right + pad, bottom: box.bottom + pad});
const photoData = document.getElementById("photoCanvas").getContext("2d").getImageData(0, 0, canvas.width, canvas.height).data;
let covered = 0, sampled = 0;
for (let y = Math.ceil(photo.top) + 2; y < photo.top + photo.height - 2; y += 4) {
  for (let x = Math.ceil(photo.left) + 2; x < photo.left + photo.width - 2; x += 4) {
    sampled += 1;
    covered += photoData[(y * width + x) * 4 + 3] > 250 ? 1 : 0;
  }
}
const noteList = state.markList.filter((mark) => mark.note).map((mark) => ({spot: mark.spot, box: {left: mark.note.left - 4, top: mark.note.top - 4,
  right: mark.note.left + mark.note.width + 4, bottom: mark.note.top + mark.note.height + 4}, fontPx: mark.note.fontPx,
  count: countIn({left: mark.note.left - 4, top: mark.note.top - 4, right: mark.note.left + mark.note.width + 4, bottom: mark.note.top + mark.note.height + 4})}));
// a column of the underline that holds a gap between two coloured pixels is a column a dry brush left a streak in
const columnGaps = (box) => {
  let gapColumns = 0, inkColumns = 0;
  for (let x = Math.floor(box.left); x < Math.ceil(box.right); x += 1) {
    let seen = false, gap = false, hasGap = false;
    for (let y = Math.floor(box.top); y < Math.ceil(box.bottom); y += 1) {
      if (isAccent((y * width + x) * 4)) {
        if (gap) { hasGap = true; }
        seen = true; gap = false;
      } else if (seen) { gap = true; }
    }
    inkColumns += seen ? 1 : 0; gapColumns += hasGap ? 1 : 0;
  }
  return {inkColumns, gapColumns};
};
return {state, photo, total: bounds.count, bounds, coverage: covered / sampled,
        spots: spotList.map((spot) => { const box = boxOf(spot);
          const width = box.right - box.left, height = box.bottom - box.top;
          return {id: spot.id, box, inside: countIn(box), near: countIn(grow(box, %(near)d)),
                  core: countIn({left: box.left + 0.15 * width, top: box.top + 0.15 * height, right: box.right - 0.15 * width, bottom: box.bottom - 0.15 * height}),
                  below: countIn({left: box.left, top: box.bottom, right: box.right, bottom: box.bottom + 90}),
                  gaps: columnGaps({left: box.left, top: box.bottom, right: box.right, bottom: box.bottom + 90})}; }),
        notes: noteList, shownFull: state.shown.filter((mark) => mark.fade === 1 && mark.progress > 0).length};
"""


@lru_cache(maxsize=None)
def _write_photo(width: int,
                 height: int) -> Path:
    """Give me a folder that holds `photo.png`, a picture of `width` by `height` pixels."""

    folder = Path(tempfile.mkdtemp())
    Image.new(mode="RGB", size=(width, height), color=(120, 90, 160)).save(folder / "photo.png")

    return folder


def _compile(event_list: list[dict],
             spot_list: list[dict] = SPOT_LIST) -> tuple[dict | None, ValidationReport]:
    """Compile a `brush_photo` scene over a photo of `PHOTO_SIZE`; each event of `event_list` is one animation, in order."""

    animation_list = [{"index": number, "start": SECONDS_PER_EVENT * (number - 1), "end": SECONDS_PER_EVENT * number} for number in range(1, len(event_list) + 1)]
    spec_animation_list = [{"animation": number, "events": [event]} for number, event in enumerate(event_list, start=1)]
    spec = {"template": "brush_photo", "header": "Michael Caine", "web_data": {"src": "resource:photo.png", "spots": spot_list}, "animations": spec_animation_list}
    plan = ScenePlanRequest(template="brush_photo", cast_dict={}, on_screen_dict={}, resource_dir=_write_photo(*PHOTO_SIZE))

    return timeline_compile_service.compile_timeline(VisualSpec.model_validate(spec),
                                                     {"slug": "s01-cast", "duration": SECONDS_PER_EVENT * len(event_list) + 0.6, "animations": animation_list},
                                                     page_probe.TALL, 15, plan)


def _read_page(event_list: list[dict],
               time_list: list[float]) -> list[dict]:
    """Open the page on a scene of `event_list` and give me what it drew at each second of `time_list`, in order."""

    timeline, report = _compile(event_list=event_list)
    harness.check("the brush photo scene compiles", report.ok, str([finding.as_dict() for finding in report.findings]))
    placed = page_probe.event_timing.place_event_starts(timeline=timeline)
    page_probe.theme.apply_style(page_probe.STYLE_NAME)
    look = dict(page_probe.theme.STYLES[page_probe.STYLE_NAME])
    look["NAME"] = page_probe.STYLE_NAME
    look["HEADER"] = page_probe.theme.find_header_colour()
    script = READ_SCRIPT % {"spots": json.dumps(SPOT_LIST), "near": NEAR_PX}
    case_list = [{"templatesDir": str(page_probe.PAGES), "timeline": placed, "style": look, "seek": time, "expression": f"async () => {{{script}}}"} for time in time_list]
    answer_list = page_probe.probe(case_list)
    harness.check("the page answered every moment", all(answer is not None for answer in answer_list), str(answer_list))

    return answer_list


def _mark(action: str,
          spot_id: str) -> dict:

    return {"action": action, "targets": [spot_id]}


PAINT_EVENT = {"action": "paint_in", "targets": []}
SCENE_EVENT_LIST = [PAINT_EVENT, _mark("circle", "face"), _mark("underline", "sign"), _mark("scribble_note", "face"), _mark("circle", "car")]


def _spot(answer: dict,
          spot_id: str) -> dict:

    return next(spot for spot in answer["spots"] if spot["id"] == spot_id)


def test_the_brush_photo_contract_and_example_hold_together_and_every_tool_list_knows_it():
    contract = web_template_contract_service.load_web_template_contracts()["brush_photo"]
    report = ValidationReport(subject="brush_photo")
    web_template_contract_service.check_scene(template="brush_photo", scene_data=contract.example["data"], events=contract.example["events"], report=report)
    harness.check("the example passes the contract", report.ok, str([finding.as_dict() for finding in report.findings]))
    harness.check("the contract's actions are circle, underline, scribble_note and paint_in, and no arrow",
                  sorted(contract.actions) == ["circle", "paint_in", "scribble_note", "underline"], str(sorted(contract.actions)))
    page_text = PAGE.read_text(encoding="utf-8")
    harness.check("the page has a branch for each action of the contract", all(f"{action}:" in page_text for action in contract.actions), str(contract.actions))
    harness.check("the example opens with paint_in, marks things and writes a note", [event["action"] for event in contract.example["events"]]
                  == ["paint_in", "circle", "underline", "scribble_note"], str(contract.example["events"]))
    harness.check("the contract tells the scene designer how to read a box off the photo and what a note may say",
                  "photo" in contract.design_notes[1] and any("does NOT say" in note for note in contract.design_notes), str(contract.design_notes))
    use_case_list = tool_index_service.load_use_cases()
    harness.check("brush_photo is the home of one use case", tool_index_service.find_tools_with_two_homes(use_case_list) == []
                  and "brush_photo" not in tool_index_service.find_tools_without_home(use_case_list))
    harness.check("brush_photo is offered in a tall video", "brush_photo" in config.settings.render.tall_templates)
    harness.check("the tool index names brush_photo with its link", "- `brush_photo`:" in tool_index_service.TOOL_INDEX_FILE.read_text(encoding="utf-8"))


def test_a_scene_compiles_with_the_photo_as_its_file_and_keeps_its_marks_in_order():
    timeline, report = _compile(event_list=SCENE_EVENT_LIST)
    harness.check("the scene compiles", report.ok and timeline is not None, str([finding.as_dict() for finding in report.findings]))
    harness.check("the photo is the run's file", timeline["data"]["src"] == str(_write_photo(*PHOTO_SIZE) / "photo.png"), str(timeline["data"]["src"]))
    harness.check("the events keep their order and their spots",
                  [(event["action"], event["targets"]) for event in timeline["events"]]
                  == [("paint_in", []), ("circle", ["face"]), ("underline", ["sign"]), ("scribble_note", ["face"]), ("circle", ["car"])], str(timeline["events"]))
    _, bare_report = _compile(event_list=[PAINT_EVENT], spot_list=[])
    harness.check("a scene that only paints the photo in needs no spot", bare_report.ok, str(bare_report.findings))


def test_a_box_past_the_edge_a_tiny_box_a_note_with_no_word_a_mark_of_two_spots_and_a_late_paint_in_are_refused_by_name():
    _, outside_report = _compile(event_list=[_mark("circle", "face")], spot_list=[{**SPOT_LIST[0], "x": 0.95, "w": 0.2}])
    harness.check("a box that reaches past the photo's right edge is refused", harness.codes(outside_report) == {"BRUSH_BOX_OUTSIDE"}, str(outside_report.findings))
    _, tiny_report = _compile(event_list=[_mark("circle", "face")], spot_list=[{**SPOT_LIST[0], "w": 0.02, "h": 0.02}])
    harness.check("a box under 3% of the photo is refused for a circle", harness.codes(tiny_report) == {"BRUSH_BOX_TINY"}, str(tiny_report.findings))
    _, no_note_report = _compile(event_list=[_mark("scribble_note", "car")])
    harness.check("a note on a spot that has no word is refused", harness.codes(no_note_report) == {"BRUSH_NOTE_MISSING"}, str(no_note_report.findings))
    _, two_report = _compile(event_list=[{"action": "circle", "targets": ["face", "car"]}])
    harness.check("a circle of two spots is refused", harness.codes(two_report) == {"EVENT_TARGET_UNKNOWN"}, str(two_report.findings))
    unknown_report = ValidationReport(subject="brush_photo")
    web_template_contract_service.check_scene(template="brush_photo", scene_data={"src": "resource:photo.png", "spots": SPOT_LIST},
                                              events=[{"animation": 1, **_mark("underline", "nobody")}], report=unknown_report)
    harness.check("an underline of a spot the scene lacks is refused", harness.codes(unknown_report) == {"EVENT_TARGET_UNKNOWN"}, str(unknown_report.findings))
    _, late_report = _compile(event_list=[_mark("circle", "face"), PAINT_EVENT])
    harness.check("a paint_in after another event is refused", harness.codes(late_report) == {"BRUSH_PAINT_NOT_FIRST"}, str(late_report.findings))
    _, first_report = _compile(event_list=[PAINT_EVENT, _mark("circle", "face")])
    harness.check("a paint_in as the first event passes", first_report.ok, str(first_report.findings))


def test_a_circle_is_drawn_stroke_by_stroke_round_its_box_and_never_into_it():
    start = SECONDS_PER_EVENT
    before, middle, after = _read_page(event_list=SCENE_EVENT_LIST, time_list=[start, start + 0.4, 5.9])
    harness.check("at the word the brush has drawn nothing", _spot(before, "face")["near"] == 0, str(_spot(before, "face")))
    mid_count = _spot(middle, "face")["near"]
    end_count = _spot(after, "face")["near"]
    harness.check("in the middle of its stroke part of the circle is there and not all of it", 200 < mid_count < 0.75 * end_count, f"{mid_count} of {end_count}")
    harness.check("the finished circle is thick: more than 2500 coloured pixels", end_count > 2500, str(end_count))
    face = _spot(after, "face")
    harness.check("not one pixel of the circle is in the middle 70% of the face's box, and under 6% of it touches the box's corners",
                  face["core"] == 0 and face["inside"] < 0.06 * face["near"], str(face))
    box = _spot(after, "face")["box"]
    bounds = after["bounds"]
    harness.check("the circle goes round the box on every side",
                  bounds["left"] < box["left"] - 8 and bounds["right"] > box["right"] + 8 and bounds["top"] < box["top"] - 8 and bounds["bottom"] > box["bottom"] + 8,
                  f"{bounds} round {box}")
    photo = after["photo"]
    harness.check("every mark stays inside the photo", bounds["left"] >= photo["left"] - EDGE_PX and bounds["right"] <= photo["left"] + photo["width"] + EDGE_PX
                  and bounds["top"] >= photo["top"] - EDGE_PX and bounds["bottom"] <= photo["top"] + photo["height"] + EDGE_PX, f"{bounds} in {photo}")


def test_an_underline_stands_under_its_box_a_note_beside_it_and_the_note_is_small_and_has_the_words_given():
    underline_time, note_time = 8.9, 11.9
    after_underline, after_note = _read_page(event_list=SCENE_EVENT_LIST, time_list=[underline_time, note_time])
    sign = _spot(after_underline, "sign")
    harness.check("the underline is under the sign's box and drawn in it nowhere", sign["below"] > 1500 and sign["inside"] == 0, str(sign))
    harness.check("the underline is as long as the box", sign["gaps"]["inkColumns"] > 0.9 * (sign["box"]["right"] - sign["box"]["left"]), str(sign["gaps"]))
    harness.check("a dry brush leaves gaps in the stroke: at least 8% of the underline's columns hold a streak", sign["gaps"]["gapColumns"] > 0.08 * sign["gaps"]["inkColumns"], str(sign["gaps"]))
    note = next(note for note in after_note["notes"] if note["spot"] == "face")
    harness.check("the written word has pixels", note["count"] > 150, str(note))
    harness.check("the word is small: 40 to 56 px", NOTE_MIN_PX <= note["fontPx"] <= NOTE_MAX_PX, str(note["fontPx"]))
    face = _spot(after_note, "face")["box"]
    is_beside = note["box"]["left"] >= face["right"] or note["box"]["right"] <= face["left"] or note["box"]["top"] >= face["bottom"] or note["box"]["bottom"] <= face["top"]
    harness.check("the word stands beside the face's box, not on it", is_beside, f"{note['box']} {face}")
    photo = after_note["photo"]
    harness.check("the word stays inside the photo", note["box"]["left"] >= photo["left"] and note["box"]["right"] <= photo["left"] + photo["width"]
                  and note["box"]["top"] >= photo["top"] and note["box"]["bottom"] <= photo["top"] + photo["height"], f"{note['box']} in {photo}")


def test_at_most_two_marks_stand_at_once_and_a_new_mark_takes_the_oldest_away():
    time_list = [3.0 + 0.5 * step for step in range(0, 25)]
    answer_list = _read_page(event_list=SCENE_EVENT_LIST, time_list=time_list)
    harness.check("never more than 2 marks stand in full", all(answer["shownFull"] <= 2 for answer in answer_list), str([answer["shownFull"] for answer in answer_list]))
    harness.check("two marks do stand together at some moment", any(answer["shownFull"] == 2 for answer in answer_list), str([answer["shownFull"] for answer in answer_list]))
    after_two = answer_list[time_list.index(8.5)]
    harness.check("before the third mark the circle round the face and the underline both stand",
                  _spot(after_two, "face")["near"] > 2500 and _spot(after_two, "sign")["below"] > 1500, str(after_two["spots"]))
    late = answer_list[time_list.index(14.5)]
    harness.check("after the fifth mark the circle round the face and the underline are gone, the car's circle and the note stand",
                  _spot(late, "face")["near"] < 100 and _spot(late, "sign")["below"] < 100 and _spot(late, "car")["near"] > 2500
                  and late["notes"][0]["count"] > 150, str(late["spots"]))


def test_a_new_hand_written_word_takes_the_word_before_it_away():
    event_list = [_mark("scribble_note", "face"), _mark("scribble_note", "sign")]
    first, second = _read_page(event_list=event_list, time_list=[2.9, 5.9])
    harness.check("the first word shows after its event", [note["spot"] for note in first["notes"] if note["count"] > 150] == ["face"], str(first["notes"]))
    harness.check("the second word shows and the first is gone", [note["spot"] for note in second["notes"] if note["count"] > 150] == ["sign"], str(second["notes"]))


def test_every_stroke_takes_the_time_of_a_hand_and_a_painting_a_little_longer():
    answer = _read_page(event_list=SCENE_EVENT_LIST, time_list=[14.9])[0]
    stroke_list = answer["state"]["markList"]
    harness.check("the scene has its four marks", len(stroke_list) == 4, str(stroke_list))
    harness.check("each mark takes 0.6 to 1.2 s", all(MARK_MIN_SECONDS <= mark["duration"] <= MARK_MAX_SECONDS for mark in stroke_list), str(stroke_list))
    paint = answer["state"]["paintIn"]
    harness.check("the painting takes 1 to 3 s", 1.0 <= paint["duration"] <= 3.0, str(paint))


def test_paint_in_brings_the_photo_in_by_strokes_none_at_the_start_part_in_the_middle_all_at_the_end():
    start, middle, end, later = _read_page(event_list=SCENE_EVENT_LIST, time_list=[0.0, 0.9, 2.9, 3.0])
    harness.check("at the start none of the photo is drawn", start["coverage"] == 0, str(start["coverage"]))
    harness.check("in the middle of the painting part of the photo is there", 0.1 < middle["coverage"] < 0.9, str(middle["coverage"]))
    harness.check("when the painting is done all of the photo is there", end["coverage"] > 0.995 and later["coverage"] > 0.995, f"{end['coverage']} {later['coverage']}")
    harness.check("the painting draws no mark of the accent colour", end["total"] == 0, str(end["total"]))


def test_a_scene_with_no_paint_in_shows_the_whole_photo_from_the_first_moment():
    answer = _read_page(event_list=[_mark("circle", "face")], time_list=[0.0])[0]
    harness.check("the photo is whole at the start", answer["coverage"] > 0.995, str(answer["coverage"]))
