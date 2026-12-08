"""The `brush_photo` web template: its contract and example hold together, every tool list knows it, a scene compiles with the photo as a
file, and a box past the photo's edge, a box too small to mark, a note with no word, a mark naming two spots and a `paint_in` that is not
the first event are each refused by name. On the page, a circle goes round its box and never into it, an underline stands under its
box, a hand-written word stands beside its box and its letters are at least 64 px high, a mark is drawn progressively and not at once, at most 2 marks stand at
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
PHOTO_SIZE = (2000, 1400)                                      # large enough to fill 60% of the tall frame's 1920 px height at the 1.25 cap
SPOT_LIST = [{"id": "face", "x": 0.4, "y": 0.12, "w": 0.12, "h": 0.22, "person": True, "note": "age 38"},
             {"id": "sign", "x": 0.3, "y": 0.66, "w": 0.28, "h": 0.09, "note": "1971"},
             {"id": "car", "x": 0.58, "y": 0.4, "w": 0.14, "h": 0.16}]
KEEP_BOX = {"x": 0.12, "y": 0.8, "w": 0.76, "h": 0.06}      # a line of text burned into the photo, three quarters of its width
GROW_SIDE = 0.15                                              # a head is a face's box grown 15% to each side, 12% up and 35% down
GROW_UP = 0.12
GROW_DOWN = 0.35
FRAME_HEIGHT = 1920
LEAST_PHOTO_SHARE = 0.6                                        # the photo is at least this share of the tall frame's height when the source allows
MAX_PIXEL_SIZE = 1.25                                          # screen pixels per photo pixel, never more
SECONDS_PER_EVENT = 3.0
EDGE_PX = 3                                                    # a mark may stand this far outside a box or the photo (anti-aliasing)
NEAR_PX = 120                                                  # the part of the photo round a box where its circle's pixels are counted
MARK_MIN_SECONDS = 0.6                                         # a hand takes 0.6 to 1.2 s for a stroke
MARK_MAX_SECONDS = 1.2
NOTE_NEAR_PX = 48                                              # a word stands within 40 px of its spot's grown box (its box is read 4 px wider on each side)
NOTE_LETTER_MIN_PX = 64                                       # a hand-written word's letters stand at least 64 px high in the tall frame, so a phone reads them
NOTE_FONT_MAX_PX = 140                                        # and the word is still a quiet one beside its box, not a headline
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
// where the camera has put each spot's box on the screen now, and the box of a head grown from a face's box by the test's own numbers
const boxOf = (spot) => { const box = state.spotBoxList[spot.id];
  return {left: box.left, top: box.top, right: box.left + box.width, bottom: box.top + box.height}; };
const headOf = (spot) => { const box = boxOf(spot);
  if (!spot.person) { return box; }
  const width = box.right - box.left, height = box.bottom - box.top;
  return {left: box.left - %(grow_side)s * width, right: box.right + %(grow_side)s * width, top: box.top - %(grow_up)s * height, bottom: box.bottom + %(grow_down)s * height}; };
const grow = (box, pad) => ({left: box.left - pad, top: box.top - pad, right: box.right + pad, bottom: box.bottom + pad});
// the pixels of the accent colour inside the ellipse that fills a head's box (a head is an ellipse inside its box)
const countInEllipse = (box) => {
  const centreX = (box.left + box.right) / 2, centreY = (box.top + box.bottom) / 2;
  const radiusX = (box.right - box.left) / 2, radiusY = (box.bottom - box.top) / 2;
  let count = 0;
  for (let y = Math.max(0, Math.floor(box.top)); y < Math.min(canvas.height, Math.ceil(box.bottom)); y += 1) {
    for (let x = Math.max(0, Math.floor(box.left)); x < Math.min(width, Math.ceil(box.right)); x += 1) {
      if (((x - centreX) / radiusX) ** 2 + ((y - centreY) / radiusY) ** 2 < 1 && isAccent((y * width + x) * 4)) { count += 1; }
    }
  }
  return count;
};
const photoData = document.getElementById("photoCanvas").getContext("2d").getImageData(0, 0, canvas.width, canvas.height).data;
let covered = 0, sampled = 0;
for (let y = Math.max(0, Math.ceil(photo.top) + 2); y < Math.min(canvas.height, photo.top + photo.height - 2); y += 4) {
  for (let x = Math.max(0, Math.ceil(photo.left) + 2); x < Math.min(width, photo.left + photo.width - 2); x += 4) {
    sampled += 1;
    covered += photoData[(y * width + x) * 4 + 3] > 250 ? 1 : 0;
  }
}
// the height of a capital letter in the note's font, as a share of its font size, measured on the page
const fontProbe = document.createElement("canvas").getContext("2d");
fontProbe.font = '100px "Caveat Brush"';
const capShare = fontProbe.measureText("H").actualBoundingBoxAscent / 100;
// the rows between the highest and the lowest accent pixel inside a box: how tall the ink stands
const inkHeight = (box) => {
  let top = 1e9, bottom = -1;
  for (let y = Math.max(0, Math.floor(box.top)); y < Math.min(canvas.height, Math.ceil(box.bottom)); y += 1) {
    for (let x = Math.max(0, Math.floor(box.left)); x < Math.min(width, Math.ceil(box.right)); x += 1) {
      if (isAccent((y * width + x) * 4)) { top = Math.min(top, y); bottom = Math.max(bottom, y); }
    }
  }
  return bottom < 0 ? 0 : bottom - top + 1;
};
const noteList = state.markList.filter((mark) => mark.note).map((mark) => ({spot: mark.spot, box: {left: mark.note.left - 4, top: mark.note.top - 4,
  right: mark.note.left + mark.note.width + 4, bottom: mark.note.top + mark.note.height + 4}, fontPx: mark.note.fontPx, letterPx: capShare * mark.note.fontPx,
  count: countIn({left: mark.note.left - 4, top: mark.note.top - 4, right: mark.note.left + mark.note.width + 4, bottom: mark.note.top + mark.note.height + 4}),
  inkPx: inkHeight({left: mark.note.left - 4, top: mark.note.top - 4, right: mark.note.left + mark.note.width + 4, bottom: mark.note.top + mark.note.height + 4})}));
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
return {state, strokes: window.D2V.listBrushStrokes(), photo, total: bounds.count, bounds, coverage: covered / sampled,
        spots: spotList.map((spot) => { const box = boxOf(spot), head = headOf(spot);
          const width = box.right - box.left, height = box.bottom - box.top;
          return {id: spot.id, box, head, inside: countIn(box), near: countIn(grow(head, %(near)d)), headInside: countInEllipse(head),
                  above: countIn({left: head.left, top: head.top - %(near)d, right: head.right, bottom: head.top}),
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
             spot_list: list[dict] = SPOT_LIST,
             photo_size: tuple[int, int] = PHOTO_SIZE,
             keep_list: list[dict] | None = None) -> tuple[dict | None, ValidationReport]:
    """Compile a `brush_photo` scene over a photo of `photo_size`; each event of `event_list` is one animation, in order. `keep_list` is the boxes of text the camera must keep whole."""

    animation_list = [{"index": number, "start": SECONDS_PER_EVENT * (number - 1), "end": SECONDS_PER_EVENT * number} for number in range(1, len(event_list) + 1)]
    spec_animation_list = [{"animation": number, "events": [event]} for number, event in enumerate(event_list, start=1)]
    web_data = {"src": "resource:photo.png", "spots": spot_list, **({"keep": keep_list} if keep_list else {})}
    spec = {"template": "brush_photo", "header": "Michael Caine", "web_data": web_data, "animations": spec_animation_list}
    plan = ScenePlanRequest(template="brush_photo", cast_dict={}, on_screen_dict={}, resource_dir=_write_photo(*photo_size))

    return timeline_compile_service.compile_timeline(VisualSpec.model_validate(spec),
                                                     {"slug": "s01-cast", "duration": SECONDS_PER_EVENT * len(event_list) + 0.6, "animations": animation_list},
                                                     page_probe.TALL, 15, plan)


def _read_page(event_list: list[dict],
               time_list: list[float],
               spot_list: list[dict] = SPOT_LIST,
               photo_size: tuple[int, int] = PHOTO_SIZE,
               keep_list: list[dict] | None = None) -> list[dict]:
    """Open the page on a scene of `event_list` over a photo of `photo_size` and give me what it drew at each second of `time_list`, in order."""

    timeline, report = _compile(event_list=event_list, spot_list=spot_list, photo_size=photo_size, keep_list=keep_list)
    harness.check("the brush photo scene compiles", report.ok, str([finding.as_dict() for finding in report.findings]))
    placed = page_probe.event_timing.place_event_starts(timeline=timeline)
    page_probe.theme.apply_style(page_probe.STYLE_NAME)
    look = dict(page_probe.theme.STYLES[page_probe.STYLE_NAME])
    look["NAME"] = page_probe.STYLE_NAME
    look["HEADER"] = page_probe.theme.find_header_colour()
    script = READ_SCRIPT % {"spots": json.dumps(spot_list), "near": NEAR_PX, "grow_side": GROW_SIDE, "grow_up": GROW_UP, "grow_down": GROW_DOWN}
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
    harness.check("not one pixel of the circle is in the face's box", face["inside"] == 0, str(face))
    car = _spot(after, "car")
    harness.check("a circle round a thing that is not a person touches under 6% of its box's corners and none of its middle",
                  car["core"] == 0 and car["inside"] < 0.06 * car["near"], str(car))
    box = _spot(after, "face")["head"]
    bounds = after["bounds"]
    harness.check("the circle goes round the whole head on every side",
                  bounds["left"] < box["left"] and bounds["right"] > box["right"] and bounds["top"] < box["top"] and bounds["bottom"] > box["bottom"],
                  f"{bounds} round {box}")


def test_a_ring_round_a_person_goes_round_the_whole_head_and_never_crosses_a_face_or_is_cut_off():
    scene_list = {"a face in the middle of the photo": SPOT_LIST,
                  "a face at the photo's top edge": [{**SPOT_LIST[0], "y": 0.02}] + SPOT_LIST[1:]}
    for name, spot_list in scene_list.items():
        answer = _read_page(event_list=SCENE_EVENT_LIST, time_list=[5.9], spot_list=spot_list)[0]
        face = _spot(answer, "face")
        harness.check(f"{name}: not one pixel of the ring is inside the ellipse of the head grown from the face's box", face["headInside"] == 0, str(face))
        harness.check(f"{name}: not one pixel of the ring is inside the face's box", face["inside"] == 0, str(face))
        bounds = answer["bounds"]
        head = face["head"]
        harness.check(f"{name}: the ring goes round the head's box on every side, so the chin, the hair and both ears are inside it",
                      bounds["left"] < head["left"] and bounds["right"] > head["right"] and bounds["top"] < head["top"] and bounds["bottom"] > head["bottom"],
                      f"{bounds} round {head}")
        window = answer["state"]["markWindow"]
        harness.check(f"{name}: the ring is whole, inside the window kept clear of the frame's edges and the captions",
                      bounds["left"] >= window["left"] - EDGE_PX and bounds["right"] <= window["right"] + EDGE_PX
                      and bounds["top"] >= window["top"] - EDGE_PX and bounds["bottom"] <= window["bottom"] + EDGE_PX, f"{bounds} in {window}")
        harness.check(f"{name}: the ring is as thick as a finished ring is", face["near"] > 2500, str(face["near"]))
    top_answer = _read_page(event_list=SCENE_EVENT_LIST, time_list=[5.9], spot_list=scene_list["a face at the photo's top edge"])[0]
    harness.check("a ring round a head at the photo's top edge is drawn over the part above the photo, not cut by its edge",
                  top_answer["bounds"]["top"] < top_answer["photo"]["top"], f"{top_answer['bounds']} {top_answer['photo']}")


def test_the_photo_fills_at_least_60_percent_of_the_tall_frame_when_the_source_allows_never_passes_1_25_pixels_per_pixel_and_never_stands_still():
    time_list = [0.0, 3.0, 6.0, 9.0, 12.0, 15.0]
    answer_list = _read_page(event_list=SCENE_EVENT_LIST, time_list=time_list)
    height_list = [answer["photo"]["height"] for answer in answer_list]
    harness.check("the source allows it: 1.25 pixels per pixel of a photo 1400 px tall is more than 60% of 1920", PHOTO_SIZE[1] * MAX_PIXEL_SIZE >= LEAST_PHOTO_SHARE * FRAME_HEIGHT)
    harness.check("the photo is at least 60% of the frame's height at every moment, from the first", min(height_list) >= LEAST_PHOTO_SHARE * FRAME_HEIGHT, str(height_list))
    scale_list = [answer["state"]["scaleNow"] for answer in answer_list]
    harness.check("the photo is never drawn over 1.25 screen pixels per photo pixel", max(scale_list) <= MAX_PIXEL_SIZE + 1e-6, str(scale_list))
    harness.check("the photo pushes in all the way: every moment it is larger than the one before", all(later > earlier for earlier, later in zip(height_list, height_list[1:])), str(height_list))
    harness.check("the push-in is slow: under 10% from the first moment to the last", height_list[-1] < 1.1 * height_list[0], str(height_list))
    small = _read_page(event_list=[_mark("circle", "face")], time_list=[3.0], spot_list=[{**SPOT_LIST[0], "person": False}], photo_size=(600, 400))[0]
    harness.check("a photo too small to fill the frame is drawn at the 1.25 cap and no more, never blown up past it",
                  abs(small["state"]["scaleEnd"] - MAX_PIXEL_SIZE) < 1e-6 and small["state"]["scaleNow"] <= MAX_PIXEL_SIZE + 1e-6, str(small["state"]["scaleEnd"]))


def test_an_underline_stands_under_its_box_a_note_beside_it_and_the_note_has_tall_letters_and_the_words_given():
    underline_time, note_time = 8.9, 11.9
    after_underline, after_note = _read_page(event_list=SCENE_EVENT_LIST, time_list=[underline_time, note_time])
    sign = _spot(after_underline, "sign")
    harness.check("the underline is under the sign's box and drawn in it nowhere", sign["below"] > 1500 and sign["inside"] == 0, str(sign))
    harness.check("the underline is as long as the box", sign["gaps"]["inkColumns"] > 0.9 * (sign["box"]["right"] - sign["box"]["left"]), str(sign["gaps"]))
    harness.check("a dry brush leaves gaps in the stroke: at least 8% of the underline's columns hold a streak", sign["gaps"]["gapColumns"] > 0.08 * sign["gaps"]["inkColumns"], str(sign["gaps"]))
    note = next(note for note in after_note["notes"] if note["spot"] == "face")
    harness.check("the written word has pixels", note["count"] > 150, str(note))
    harness.check("the word's letters are at least 64 px high, in the font's measure and in the ink on the screen",
                  note["letterPx"] >= NOTE_LETTER_MIN_PX and note["inkPx"] >= NOTE_LETTER_MIN_PX, f"{note['letterPx']} {note['inkPx']} {note['fontPx']}")
    harness.check("the word is no headline: its font is at most 140 px", note["fontPx"] <= NOTE_FONT_MAX_PX, str(note["fontPx"]))
    start_note = _read_page(event_list=[_mark("scribble_note", "face")], time_list=[0.05])[0]["notes"][0]
    harness.check("the letters are at least 64 px high from the first moment of the scene too, when the camera is farthest out",
                  start_note["letterPx"] >= NOTE_LETTER_MIN_PX, str(start_note))
    face = _spot(after_note, "face")["head"]
    is_beside = note["box"]["left"] >= face["right"] or note["box"]["right"] <= face["left"] or note["box"]["top"] >= face["bottom"] or note["box"]["bottom"] <= face["top"]
    harness.check("the word stands beside the face's head, not on it", is_beside, f"{note['box']} {face}")
    gap_x = max(face["left"] - note["box"]["right"], note["box"]["left"] - face["right"], 0)
    gap_y = max(face["top"] - note["box"]["bottom"], note["box"]["top"] - face["bottom"], 0)
    harness.check("the word stands within 40 px of the face's grown box, so it reads as said about the face",
                  (gap_x ** 2 + gap_y ** 2) ** 0.5 <= NOTE_NEAR_PX, f"{gap_x} {gap_y} {note['box']} {face}")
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
                  _spot(late, "face")["above"] < 100 and _spot(late, "sign")["below"] < 100 and _spot(late, "car")["near"] > 2500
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


def test_the_page_reports_every_stroke_with_the_seconds_it_is_drawn_in_for_the_brush_sound():
    answer = _read_page(event_list=SCENE_EVENT_LIST, time_list=[0.0])[0]
    stroke_list = answer["strokes"]
    mark_list = [mark for mark in answer["state"]["markList"]]
    harness.check("the page reports 4 marks and the 5 strokes of the painting", sorted(stroke["kind"] for stroke in stroke_list)
                  == sorted(["paint"] * 5 + ["circle", "underline", "note", "circle"]), str([stroke["kind"] for stroke in stroke_list]))
    for mark in mark_list:
        kind = "note" if mark["kind"] == "scribble_note" else mark["kind"]
        reported = [stroke for stroke in stroke_list if stroke["kind"] == kind and abs(stroke["begin"] - mark["start"]) < 1e-6]
        harness.check(f"the {mark['kind']} of {mark['spot']} is reported from its start for as long as it is drawn",
                      len(reported) == 1 and abs(reported[0]["end"] - reported[0]["begin"] - mark["duration"]) < 1e-6, str(reported))
    paint = answer["state"]["paintIn"]
    paint_list = [stroke for stroke in stroke_list if stroke["kind"] == "paint"]
    harness.check("the painting's strokes start with the painting and the last ends with it",
                  abs(min(stroke["begin"] for stroke in paint_list) - paint["start"]) < 1e-6
                  and abs(max(stroke["end"] for stroke in paint_list) - (paint["start"] + paint["duration"])) < 1e-6, str(paint_list))
    harness.check("each stroke carries the hand's speed: 24 values, the fastest 1", all(len(stroke["profile"]) == 24 and max(stroke["profile"]) == 1 for stroke in stroke_list))


def test_paint_in_brings_the_photo_in_by_strokes_none_at_the_start_part_in_the_middle_all_at_the_end():
    start, middle, end, later = _read_page(event_list=SCENE_EVENT_LIST, time_list=[0.0, 0.9, 2.9, 3.0])
    harness.check("at the start none of the photo is drawn", start["coverage"] == 0, str(start["coverage"]))
    harness.check("in the middle of the painting part of the photo is there", 0.1 < middle["coverage"] < 0.9, str(middle["coverage"]))
    harness.check("when the painting is done all of the photo is there", end["coverage"] > 0.995 and later["coverage"] > 0.995, f"{end['coverage']} {later['coverage']}")
    harness.check("the painting draws no mark of the accent colour", end["total"] == 0, str(end["total"]))


def test_text_listed_in_keep_stays_whole_inside_the_visible_window_at_every_moment():
    time_list = [0.0, 1.5, 3.0, 4.5, 6.0, 7.5, 9.0, 10.5, 12.0, 13.5, 15.0]
    answer_list = _read_page(event_list=SCENE_EVENT_LIST, time_list=time_list, keep_list=[KEEP_BOX])
    for time, answer in zip(time_list, answer_list):
        window = answer["state"]["keepWindow"]
        box = answer["state"]["keepBoxList"][0]
        harness.check(f"at {time} s the text to keep is whole inside the window: not cut at the frame's edge",
                      box["left"] >= window["left"] and box["left"] + box["width"] <= window["right"]
                      and box["top"] >= window["top"] and box["top"] + box["height"] <= window["bottom"], f"{box} in {window}")
    harness.check("the photo is shown no larger than 1.25 screen pixels per photo pixel while it keeps the text", all(answer["state"]["scaleNow"] <= MAX_PIXEL_SIZE + 1e-6 for answer in answer_list))
    harness.check("the photo still pushes in: it is larger at the end than at the start", answer_list[-1]["photo"]["width"] > answer_list[0]["photo"]["width"],
                  f"{answer_list[0]['photo']} {answer_list[-1]['photo']}")
    # without `keep` the same scene is drawn larger and the box is cut at the frame's edge: the list is what keeps the text whole
    free = _read_page(event_list=SCENE_EVENT_LIST, time_list=[15.0], keep_list=None)[0]["state"]
    free_end = free["photoRect"]
    box_end = {"left": free_end["left"] + KEEP_BOX["x"] * free_end["width"], "right": free_end["left"] + (KEEP_BOX["x"] + KEEP_BOX["w"]) * free_end["width"]}
    harness.check("without a `keep` list the same box would be cut by the window", box_end["left"] < free["markWindow"]["left"] or box_end["right"] > free["markWindow"]["right"], f"{box_end} {free['markWindow']}")
    _, outside_report = _compile(event_list=[_mark("circle", "face")], keep_list=[{**KEEP_BOX, "x": 0.5, "w": 0.6}])
    harness.check("a keep box that reaches past the photo's edge is refused", harness.codes(outside_report) == {"BRUSH_BOX_OUTSIDE"}, str(outside_report.findings))


def test_a_scene_with_no_paint_in_shows_the_whole_photo_from_the_first_moment():
    answer = _read_page(event_list=[_mark("circle", "face")], time_list=[0.0])[0]
    harness.check("the photo is whole at the start", answer["coverage"] > 0.995, str(answer["coverage"]))
