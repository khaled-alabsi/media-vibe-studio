"""The `brush_photo` web template: its contract and example hold together, every tool list knows it, a scene compiles with the photo as a
file, and a box past the photo's edge, a box too small to mark, a note with no word, a mark naming two spots and a `paint_in` that is not
the first event are each refused by name. On the page, a circle goes round its box and never into it, an underline stands under its
box, a hand-written word stands beside its box and its letters are at least 64 px high, a mark is drawn progressively and not at once, at most 2 marks stand at
once (a third and a new word take the oldest away), every mark stays inside the photo, a stroke has the gaps of a dry brush, and
`paint_in` brings the photo in by strokes: none of it at the start, part of it in the middle, all of it at the end. A scene may give several `photos`,
each starting at an animation: the photo on screen changes with the voice (cut in, or painted in over the one before), each fills the tall frame and
pushes in from its own start, each mark belongs to the photo on screen at its animation, and the brush's strokes follow every change."""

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
from services import photo_face_service
from services import timeline_compile_service
from services import tool_index_service
from services import web_template_contract_service

PAGE = config.PLAYBOOK_ROOT / "renderer_web" / "templates" / "brush_photo.html"
PHOTO_SIZE = (1400, 2000)                                      # a tall photo that covers the tall frame (constitution rule 4) with room to push in
SPOT_LIST = [{"id": "face", "x": 0.4, "y": 0.12, "w": 0.12, "h": 0.22, "person": True, "note": "age 38"},
             {"id": "sign", "x": 0.3, "y": 0.66, "w": 0.28, "h": 0.09, "note": "1971"},
             {"id": "car", "x": 0.58, "y": 0.4, "w": 0.14, "h": 0.16}]
KEEP_BOX = {"x": 0.25, "y": 0.7, "w": 0.5, "h": 0.06}       # a line of text burned into the photo, high and narrow enough that a covering photo can hold it inside the caption-free window and the phone's side bands
GROW_SIDE = 0.15                                              # a head is a face's box grown 15% to each side, 12% up and 35% down
GROW_UP = 0.12
GROW_DOWN = 0.35
FRAME_HEIGHT = 1920
LEAST_PHOTO_SHARE = 0.6                                        # the photo is at least this share of the tall frame's height when the source allows
MAX_PIXEL_SIZE = 1.25                                          # screen pixels per photo pixel, never more unless covering the frame needs more
PUSH_IN_SHARE = 0.06                                           # the photo is this much larger at the end of its time than at its start
SECONDS_PER_EVENT = 3.0
EDGE_PX = 3                                                    # a mark may stand this far outside a box or the photo (anti-aliasing)
NEAR_PX = 120                                                  # the part of the photo round a box where its circle's pixels are counted
MARK_MIN_SECONDS = 0.6                                         # a hand takes 0.6 to 1.2 s for a stroke
MARK_MAX_SECONDS = 1.2
NOTE_NEAR_PX = 48                                              # a word stands within 40 px of its spot's grown box (its box is read 4 px wider on each side)
NOTE_LETTER_MIN_PX = 64                                       # a hand-written word's letters stand at least 64 px high in the tall frame, so a phone reads them
NOTE_FONT_MAX_PX = 140                                        # and the word is still a quiet one beside its box, not a headline
SCENE_PHOTO_SIZE_DICT = {"photo.png": (1400, 2000, (120, 90, 160)), "second.png": (1300, 1900, (60, 160, 90)), "third.png": (1100, 1500, (200, 120, 40))}
PHOTO_LIST = [{"src": "resource:photo.png", "from_animation": 1}, {"src": "resource:second.png", "from_animation": 3}, {"src": "resource:third.png", "from_animation": 4}]
SECOND_SPOT_LIST = [{"id": "name", "x": 0.35, "y": 0.3, "w": 0.2, "h": 0.15, "person": True, "note": "1964"},
                    {"id": "wall", "x": 0.3, "y": 0.4, "w": 0.4, "h": 0.1, "note": "1966"}]
COLOUR_PURPLE, COLOUR_GREEN, COLOUR_ORANGE = (120, 90, 160), (60, 160, 90), (200, 120, 40)
COLOUR_TOLERANCE = 6
READ_SCRIPT = """
const state = window.brushState;
const spotList = %(spots)s.filter((spot) => spot.id in state.spotBoxList);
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
// the colour of the photo canvas in the middle of the photo's box: which of the scene's photos is on the screen
const centreX = Math.min(canvas.width - 1, Math.max(0, Math.round(photo.left + photo.width / 2)));
const centreY = Math.min(canvas.height - 1, Math.max(0, Math.round(photo.top + photo.height / 2)));
const centre = Array.from(photoData.slice((centreY * width + centreX) * 4, (centreY * width + centreX) * 4 + 4));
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
return {state, strokes: window.D2V.listBrushStrokes(), photo, centre, total: bounds.count, bounds, coverage: covered / sampled,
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


@lru_cache(maxsize=None)
def _write_scene_photos() -> Path:
    """Give me a folder that holds the pictures of a scene with several photos (`photo.png`, `second.png`, `third.png`), each a plain colour of its own."""

    folder = Path(tempfile.mkdtemp())
    for name, (width, height, colour) in SCENE_PHOTO_SIZE_DICT.items():
        Image.new(mode="RGB", size=(width, height), color=colour).save(folder / name)

    return folder


def _compile_data(web_data: dict,
                  event_list: list[dict],
                  resource_dir: Path,
                  animation_seconds: float = SECONDS_PER_EVENT) -> tuple[dict | None, ValidationReport]:
    """Compile a `brush_photo` scene of `web_data`, one animation of `animation_seconds` for each event of `event_list`, in order."""

    animation_list = [{"index": number, "start": animation_seconds * (number - 1), "end": animation_seconds * number} for number in range(1, len(event_list) + 1)]
    spec_animation_list = [{"animation": number, "events": [event]} for number, event in enumerate(event_list, start=1)]
    spec = {"template": "brush_photo", "header": "Michael Caine", "web_data": web_data, "animations": spec_animation_list}
    plan = ScenePlanRequest(template="brush_photo", cast_dict={}, on_screen_dict={}, resource_dir=resource_dir)

    return timeline_compile_service.compile_timeline(VisualSpec.model_validate(spec),
                                                     {"slug": "s01-cast", "duration": animation_seconds * len(event_list) + 0.6, "animations": animation_list},
                                                     page_probe.TALL, 15, plan)


def _compile(event_list: list[dict],
             spot_list: list[dict] = SPOT_LIST,
             photo_size: tuple[int, int] = PHOTO_SIZE,
             keep_list: list[dict] | None = None,
             photo_list: list[dict] | None = None,
             animation_seconds: float = SECONDS_PER_EVENT) -> tuple[dict | None, ValidationReport]:
    """Compile a `brush_photo` scene over a photo of `photo_size`; each event of `event_list` is one animation, in order. `keep_list` is the boxes of text the camera must keep whole. `photo_list` gives the scene several photos (the files of `_write_scene_photos`) in place of the one."""

    if photo_list is not None:
        return _compile_data(web_data={"photos": photo_list, "spots": spot_list}, event_list=event_list, resource_dir=_write_scene_photos(), animation_seconds=animation_seconds)
    web_data = {"src": "resource:photo.png", "spots": spot_list, **({"keep": keep_list} if keep_list else {})}

    return _compile_data(web_data=web_data, event_list=event_list, resource_dir=_write_photo(*photo_size), animation_seconds=animation_seconds)


def _read_page(event_list: list[dict],
               time_list: list[float],
               spot_list: list[dict] = SPOT_LIST,
               photo_size: tuple[int, int] = PHOTO_SIZE,
               keep_list: list[dict] | None = None,
               photo_list: list[dict] | None = None,
               animation_seconds: float = SECONDS_PER_EVENT,
               face_list: list[dict] | None = None) -> list[dict]:
    """Open the page on a scene of `event_list` over a photo of `photo_size` (or the scene's `photo_list`) and give me what it drew at each second of `time_list`, in order. `face_list` is the faces the program would find on the single photo."""

    timeline, report = _compile(event_list=event_list, spot_list=spot_list, photo_size=photo_size, keep_list=keep_list, photo_list=photo_list, animation_seconds=animation_seconds)
    harness.check("the brush photo scene compiles", report.ok, str([finding.as_dict() for finding in report.findings]))
    if face_list is not None:
        timeline["data"][photo_face_service.FACES_FIELD] = [{"src": timeline["data"]["src"], "faces": face_list}]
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
    # the photo must cover the frame (constitution rule 4), so it cannot move down to make room above a face at its very top edge:
    # that ring would be cut by the frame's edge, and the page refuses it by name instead of drawing it cut
    top_edge_list = [{**SPOT_LIST[0], "y": 0.02}] + SPOT_LIST[1:]
    timeline, _ = _compile(event_list=SCENE_EVENT_LIST, spot_list=top_edge_list)
    look = dict(page_probe.theme.STYLES[page_probe.STYLE_NAME])
    look["NAME"] = page_probe.STYLE_NAME
    look["HEADER"] = page_probe.theme.find_header_colour()
    case = {"templatesDir": str(page_probe.PAGES), "timeline": page_probe.event_timing.place_event_starts(timeline=timeline),
            "style": look, "seek": 1.0, "expression": "async () => 1"}
    result = page_probe.probe_results([case])[0]
    harness.check("a ring round a face at the photo's top edge, which the frame would cut, is refused, naming why",
                  "value" not in result and "cut by the frame's edge" in str(result.get("error", "")), str(result)[:300])
    scene_list = {"a face in the middle of the photo": SPOT_LIST}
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
        harness.check(f"{name}: the ring is whole, not cut by the frame's edge",
                      bounds["left"] > 0 and bounds["right"] < 1080 and bounds["top"] > 0 and bounds["bottom"] < FRAME_HEIGHT, str(bounds))
        harness.check(f"{name}: the ring is as thick as a finished ring is", face["near"] > 2500, str(face["near"]))


PHONE_SIDE_PX = 120                                            # a phone's player cuts about this much off each side of a Short (constitution rule 8)


def test_a_circle_in_a_tall_frame_stays_inside_the_sides_a_phone_cuts_off_defect():
    # Defect: a place Short's one brush circle, round a wide stretch of land, ran from 51 px to 1028 px across the tall frame, so a
    # phone's player cut off both its ends. Fix: in a tall frame every mark stays 120 px in from each side, as the other tools' words do,
    # and a circle too wide for that, even with the photo as small as covering the frame allows, is refused by name.
    event_list = [PAINT_EVENT, _mark("circle", "land")]
    fitting_list = [{"id": "land", "x": 0.325, "y": 0.45, "w": 0.35, "h": 0.12}]
    answer = _read_page(event_list=event_list, time_list=[5.9], spot_list=fitting_list)[0]
    bounds = answer["bounds"]
    harness.check("the finished circle is drawn", bounds["count"] > 2500, str(bounds))
    harness.check("the circle stands 120 px in from each side of the tall frame",
                  bounds["left"] >= PHONE_SIDE_PX - EDGE_PX and bounds["right"] <= 1080 - PHONE_SIDE_PX + EDGE_PX, str(bounds))
    timeline, _ = _compile(event_list=event_list, spot_list=[{"id": "land", "x": 0.225, "y": 0.45, "w": 0.55, "h": 0.12}])
    look = dict(page_probe.theme.STYLES[page_probe.STYLE_NAME])
    look["NAME"] = page_probe.STYLE_NAME
    look["HEADER"] = page_probe.theme.find_header_colour()
    case = {"templatesDir": str(page_probe.PAGES), "timeline": page_probe.event_timing.place_event_starts(timeline=timeline),
            "style": look, "seek": 5.9, "expression": "async () => 1"}
    result = page_probe.probe_results([case])[0]
    harness.check("a circle wider than the frame less the two phone bands is refused, naming why",
                  "value" not in result and "120 px a phone cuts off" in str(result.get("error", "")), str(result)[:300])


def test_the_photo_covers_the_whole_tall_frame_at_every_moment_and_never_stands_still_defect():
    # Defect: a photo smaller than the frame, or shrunk so its marks fit, left bands that a blurred copy of the photo
    # filled, a picture on top of a picture (constitution rule 4). Fix: the photo always covers the whole frame, and
    # a photo that would need more than double enlargement is refused.
    time_list = [0.0, 3.0, 6.0, 9.0, 12.0, 15.0]
    answer_list = _read_page(event_list=SCENE_EVENT_LIST, time_list=time_list)
    for answer in answer_list:
        photo = answer["photo"]
        harness.check(f"at {answer['state']['time']:.1f} s the photo covers the whole frame",
                      photo["left"] <= EDGE_PX and photo["top"] <= EDGE_PX and photo["left"] + photo["width"] >= 1080 - EDGE_PX
                      and photo["top"] + photo["height"] >= FRAME_HEIGHT - EDGE_PX, str(photo))
    height_list = [answer["photo"]["height"] for answer in answer_list]
    harness.check("the photo pushes in all the way: every moment it is larger than the one before", all(later > earlier for earlier, later in zip(height_list, height_list[1:])), str(height_list))
    harness.check("the push-in is slow: under 10% from the first moment to the last", height_list[-1] < 1.1 * height_list[0], str(height_list))
    timeline, _ = _compile(event_list=[_mark("circle", "face")], spot_list=[{**SPOT_LIST[0], "person": False}], photo_size=(600, 400))
    look = dict(page_probe.theme.STYLES[page_probe.STYLE_NAME])
    look["NAME"] = page_probe.STYLE_NAME
    look["HEADER"] = page_probe.theme.find_header_colour()
    case = {"templatesDir": str(page_probe.PAGES), "timeline": page_probe.event_timing.place_event_starts(timeline=timeline),
            "style": look, "seek": 1.0, "expression": "async () => 1"}
    result = page_probe.probe_results([case])[0]
    harness.check("a photo that would need more than double enlargement to cover the frame is refused, naming why",
                  "value" not in result and "it would be enlarged" in str(result.get("error", "")), str(result)[:300])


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
    harness.check("the photo covers the frame while it keeps the text", all(answer["photo"]["top"] <= EDGE_PX and answer["photo"]["top"] + answer["photo"]["height"] >= FRAME_HEIGHT - EDGE_PX
                                                                       for answer in answer_list), str([answer["photo"] for answer in answer_list]))
    harness.check("the photo still pushes in: it is larger at the end than at the start", answer_list[-1]["photo"]["width"] > answer_list[0]["photo"]["width"],
                  f"{answer_list[0]['photo']} {answer_list[-1]['photo']}")
    # without `keep` the same scene is framed otherwise: the list is what moves the photo to hold the text
    free_end = _read_page(event_list=SCENE_EVENT_LIST, time_list=[15.0], keep_list=None)[0]["state"]["photoRect"]
    kept_end = answer_list[-1]["state"]["photoRect"]
    harness.check("without a `keep` list the same scene is framed otherwise", any(abs(free_end[key] - kept_end[key]) > 1 for key in ("left", "top", "width")), f"{free_end} {kept_end}")
    _, outside_report = _compile(event_list=[_mark("circle", "face")], keep_list=[{**KEEP_BOX, "x": 0.5, "w": 0.6}])
    harness.check("a keep box that reaches past the photo's edge is refused", harness.codes(outside_report) == {"BRUSH_BOX_OUTSIDE"}, str(outside_report.findings))


def test_a_mark_stays_whole_beside_a_text_to_keep_that_is_wider_than_the_frame_defect():
    # Defect: a wide photo whose text to keep is wider than the tall frame was centred on that text, so a mark that fits was refused as cut.
    # Fix: where the marks and the text cannot both stay whole, the photo is placed for the marks.
    wide_keep = {"x": 0.16, "y": 0.54, "w": 0.68, "h": 0.09}
    answer = _read_page(event_list=[_mark("circle", "face")], time_list=[2.5], photo_size=(1600, 1000), keep_list=[wide_keep],
                        spot_list=[{"id": "face", "x": 0.395, "y": 0.16, "w": 0.115, "h": 0.21, "person": True, "note": "age 38"}])[0]
    harness.check("the ring round the face is drawn", answer is not None and answer["total"] > 0, str(answer)[:300])


def test_a_scene_with_no_paint_in_shows_the_whole_photo_from_the_first_moment():
    answer = _read_page(event_list=[_mark("circle", "face")], time_list=[0.0])[0]
    harness.check("the photo is whole at the start", answer["coverage"] > 0.995, str(answer["coverage"]))


# --- several photos in one scene: `photos`, each starting at an animation ---

SPOT_PHOTO_LIST = SPOT_LIST + SECOND_SPOT_LIST
# animation 1 and 2 mark the first photo; animation 3 cuts the second photo in at 6.0 s; animation 4 paints the third photo in at 9.0 s; animation 5 marks it
SWITCH_EVENT_LIST = [_mark("circle", "face"), _mark("underline", "sign"), _mark("circle", "name"), PAINT_EVENT, _mark("underline", "wall")]


def _is_colour(pixel: list[int],
               colour: tuple[int, int, int]) -> bool:

    return pixel[3] > 250 and all(abs(pixel[channel] - colour[channel]) <= COLOUR_TOLERANCE for channel in range(3))


def _read_switch(time_list: list[float]) -> list[dict]:

    return _read_page(event_list=SWITCH_EVENT_LIST, time_list=time_list, spot_list=SPOT_PHOTO_LIST, photo_list=PHOTO_LIST)


def test_the_contract_offers_several_photos_each_with_the_animation_it_starts_at_and_keeps_the_single_photo_form_defect():
    # Defect: a scene could hold only one photo, so the voice moving from one film to the next left the first photo on the screen.
    # Fix: the contract gains `photos` (each with its `src`, `from_animation`, its own `keep` and a `focus`), and `src` is no longer always required.
    contract = web_template_contract_service.load_web_template_contracts()["brush_photo"]
    schema = contract.data_schema
    harness.check("the contract still has the single photo's `src` and `keep` and the scene's `spots`", {"src", "keep", "spots"} <= set(schema["properties"]), str(sorted(schema["properties"])))
    harness.check("the contract has a `photos` list", "photos" in schema["properties"], str(sorted(schema["properties"])))
    photo_item = schema["properties"]["photos"]["items"]
    harness.check("each photo has its file, the animation it starts at, its own text to keep and a focus point",
                  {"src", "from_animation", "keep", "focus"} <= set(photo_item["properties"]) and photo_item["required"] == ["src", "from_animation"], str(photo_item))
    harness.check("the animation a photo starts at is a number of an animation of the scene", photo_item["properties"]["from_animation"].get("animation_number") is True, str(photo_item["properties"]["from_animation"]))
    harness.check("the example is still the single photo form", "photos" not in contract.example["data"] and "src" in contract.example["data"])
    harness.check("the single photo form is not forced: `src` is no longer required, a refusal names a scene with neither", "src" not in schema.get("required", []), str(schema.get("required")))


def test_a_scene_of_several_photos_compiles_with_every_photo_as_a_file_and_a_wrong_one_is_refused_by_name_defect():
    # Defect: no scene could name a second photo. Fix: `photos` compiles, each `src` becomes the run's file, and a scene that names the photos wrongly is refused.
    timeline, report = _compile(event_list=SWITCH_EVENT_LIST, spot_list=SPOT_PHOTO_LIST, photo_list=PHOTO_LIST)
    harness.check("a scene of three photos compiles", report.ok and timeline is not None, str([finding.as_dict() for finding in report.findings]))
    folder = _write_scene_photos()
    harness.check("each photo is the run's file, in order", [photo["src"] for photo in timeline["data"]["photos"]] == [str(folder / name) for name in SCENE_PHOTO_SIZE_DICT],
                  str(timeline["data"]["photos"]))
    harness.check("each photo keeps the animation it starts at", [photo["from_animation"] for photo in timeline["data"]["photos"]] == [1, 3, 4])
    both_report = _compile_data(web_data={"src": "resource:photo.png", "photos": PHOTO_LIST, "spots": SPOT_PHOTO_LIST}, event_list=SWITCH_EVENT_LIST, resource_dir=_write_scene_photos())[1]
    harness.check("a scene with `src` and `photos` is refused", harness.codes(both_report) == {"BRUSH_PHOTOS_MIXED"}, str(both_report.findings))
    none_report = _compile_data(web_data={"spots": SPOT_PHOTO_LIST}, event_list=[_mark("circle", "face")], resource_dir=_write_scene_photos())[1]
    harness.check("a scene with neither `src` nor `photos` is refused", harness.codes(none_report) == {"BRUSH_PHOTO_MISSING"}, str(none_report.findings))
    late_report = _compile(event_list=SWITCH_EVENT_LIST, spot_list=SPOT_PHOTO_LIST, photo_list=[{**PHOTO_LIST[0], "from_animation": 2}, *PHOTO_LIST[1:]])[1]
    harness.check("a first photo that starts after the first animation is refused", harness.codes(late_report) == {"BRUSH_PHOTO_START"}, str(late_report.findings))
    mark_event_list = [_mark("circle", "face"), _mark("underline", "sign"), _mark("circle", "name")]
    twice_report = _compile(event_list=mark_event_list, spot_list=SPOT_PHOTO_LIST, photo_list=[PHOTO_LIST[0], {**PHOTO_LIST[1], "from_animation": 1}])[1]
    harness.check("two photos that start at the same animation are refused", harness.codes(twice_report) == {"BRUSH_PHOTO_START"}, str(twice_report.findings))
    past_report = _compile(event_list=mark_event_list, spot_list=SPOT_PHOTO_LIST, photo_list=[PHOTO_LIST[0], {**PHOTO_LIST[1], "from_animation": 9}])[1]
    harness.check("a photo that starts at an animation the scene lacks is refused", harness.codes(past_report) == {"BRUSH_PHOTO_START"}, str(past_report.findings))
    shared_report = _compile(event_list=[_mark("circle", "face"), _mark("underline", "sign"), _mark("circle", "face")], spot_list=SPOT_PHOTO_LIST, photo_list=PHOTO_LIST[:2])[1]
    harness.check("a spot marked on two photos is refused: its box is read off one photo", harness.codes(shared_report) == {"BRUSH_SPOT_TWO_PHOTOS"}, str(shared_report.findings))
    stray_report = _compile(event_list=[_mark("circle", "face"), PAINT_EVENT, _mark("circle", "name")], spot_list=SPOT_PHOTO_LIST, photo_list=PHOTO_LIST[:2])[1]
    harness.check("a paint_in in an animation that starts no photo is refused", harness.codes(stray_report) == {"BRUSH_PAINT_NOT_FIRST"}, str(stray_report.findings))
    keep_report = _compile(event_list=SWITCH_EVENT_LIST, spot_list=SPOT_PHOTO_LIST, photo_list=[PHOTO_LIST[0], {**PHOTO_LIST[1], "keep": [{**KEEP_BOX, "x": 0.5, "w": 0.6}]}, PHOTO_LIST[2]])[1]
    harness.check("a text box of the second photo past its edge is refused", harness.codes(keep_report) == {"BRUSH_BOX_OUTSIDE"}, str(keep_report.findings))
    painted_report = _compile(event_list=SWITCH_EVENT_LIST, spot_list=SPOT_PHOTO_LIST, photo_list=PHOTO_LIST)[1]
    harness.check("a paint_in in the animation where the third photo starts passes", painted_report.ok, str(painted_report.findings))


def test_the_photo_on_screen_changes_at_the_animation_it_starts_at_and_a_painted_in_photo_comes_in_over_the_one_before_defect():
    # Defect: the first photo stayed on the screen for the whole scene. Fix: at each photo's animation the picture changes: cut in, or painted in by the brush over the photo before.
    time_list = [0.0, 5.9, 6.0, 8.9, 9.0, 9.85, 10.8, 14.9]
    answer_list = dict(zip(time_list, _read_switch(time_list)))
    # at 9.0 s the third photo's painting begins: it is the photo on screen, and the second still stands under the brush
    harness.check("the photo on screen is the first, the first, the second, the second, the third, the third, the third, the third",
                  [answer_list[time]["state"]["photoIndex"] for time in time_list] == [0, 0, 1, 1, 2, 2, 2, 2], str([answer_list[time]["state"]["photoIndex"] for time in time_list]))
    harness.check("the scene says it holds 3 photos", all(answer["state"]["photoCount"] == 3 for answer in answer_list.values()))
    harness.check("the first photo is on screen until the second animation's end, whole from the first moment", _is_colour(answer_list[0.0]["centre"], COLOUR_PURPLE) and _is_colour(answer_list[5.9]["centre"], COLOUR_PURPLE),
                  f"{answer_list[0.0]['centre']} {answer_list[5.9]['centre']}")
    harness.check("the second photo is cut in the moment its animation starts, with no painting", _is_colour(answer_list[6.0]["centre"], COLOUR_GREEN) and answer_list[6.0]["state"]["paint"] == 1,
                  f"{answer_list[6.0]['centre']} {answer_list[6.0]['state']['paint']}")
    harness.check("the second photo stays whole until the third is painted in", _is_colour(answer_list[8.9]["centre"], COLOUR_GREEN) and _is_colour(answer_list[9.0]["centre"], COLOUR_GREEN),
                  f"{answer_list[8.9]['centre']} {answer_list[9.0]['centre']}")
    middle = answer_list[9.85]
    harness.check("in the middle of the third photo's painting the painting is part way, and the second photo is still under the strokes", 0.2 < middle["state"]["paint"] < 0.8 and middle["coverage"] > 0.8,
                  f"{middle['state']['paint']} {middle['coverage']}")
    harness.check("the painting starts at the animation's start and takes the brush's time", abs(middle["state"]["paintIn"]["start"] - 9.0) < 1e-6 and 1.0 <= middle["state"]["paintIn"]["duration"] <= 3.0, str(middle["state"]["paintIn"]))
    harness.check("when the painting is done the third photo is whole", _is_colour(answer_list[10.8]["centre"], COLOUR_ORANGE) and _is_colour(answer_list[14.9]["centre"], COLOUR_ORANGE),
                  f"{answer_list[10.8]['centre']} {answer_list[14.9]['centre']}")


def test_every_photo_fills_the_tall_frame_and_pushes_in_from_its_own_start_defect():
    # Defect: with one photo for the scene a later photo could not be shown at all. Fix: each photo is placed like the single photo is: large in the tall frame, never over 1.25 pixels per pixel, pushing in.
    start_list = [0.0, 6.0, 10.8]
    end_list = [5.9, 8.9, 14.9]
    start_answer_list = _read_switch(start_list)
    end_answer_list = _read_switch(end_list)
    for number, (start, end) in enumerate(zip(start_answer_list, end_answer_list), start=1):
        photo = start["photo"]
        harness.check(f"photo {number} is at least 60% of the frame's height and covers the frame's width at its first moment",
                      photo["height"] >= LEAST_PHOTO_SHARE * FRAME_HEIGHT and photo["width"] >= start["state"]["frame"]["width"] - 1e-6, str(photo))
        # covering the frame comes first (constitution rule 4): a photo that needs more than 1.25 to cover is drawn at its cover size through the push-in
        width, height, _ = list(SCENE_PHOTO_SIZE_DICT.values())[number - 1]
        cover_end = max(1080 / width, FRAME_HEIGHT / height) * (1 + PUSH_IN_SHARE)
        harness.check(f"photo {number} is never drawn over 1.25 screen pixels per photo pixel, or over its cover size when covering needs more",
                      max(start["state"]["scaleNow"], end["state"]["scaleNow"]) <= max(MAX_PIXEL_SIZE, cover_end) + 1e-6,
                      f"{start['state']['scaleNow']} {end['state']['scaleNow']} {cover_end}")
        harness.check(f"photo {number} pushes in: it is larger at the end of its time than at its start, by under 10%",
                      start["photo"]["height"] < end["photo"]["height"] < 1.1 * start["photo"]["height"], f"{start['photo']} {end['photo']}")


def test_each_mark_belongs_to_the_photo_on_screen_at_its_animation_and_leaves_with_it_defect():
    # Defect: a ring drawn on the first photo's face stayed over the second photo after the cut. Fix: every mark is drawn on its own photo and goes when the photo changes.
    time_list = [5.0, 6.0, 8.6, 9.85, 10.8, 13.5]
    answer_list = dict(zip(time_list, _read_switch(time_list)))
    harness.check("on the first photo its two marks stand", sorted(mark["spot"] for mark in answer_list[5.0]["state"]["markList"]) == ["face", "sign"], str(answer_list[5.0]["state"]["markList"]))
    harness.check("the moment the second photo is cut in the first photo's marks are gone: not one accent pixel", answer_list[6.0]["total"] == 0 and answer_list[6.0]["state"]["markList"][0]["spot"] == "name",
                  f"{answer_list[6.0]['total']} {answer_list[6.0]['state']['markList']}")
    harness.check("the second photo's mark is drawn round its own spot", _spot(answer_list[8.6], "name")["near"] > 2500 and _spot(answer_list[8.6], "name")["inside"] == 0, str(answer_list[8.6]["spots"]))
    harness.check("the spots the page reports are the second photo's alone", [spot["id"] for spot in answer_list[8.6]["spots"]] == ["name"], str(answer_list[8.6]["spots"]))
    harness.check("while the third photo is painted over the second no mark of the second stands", answer_list[9.85]["total"] == 0 and answer_list[10.8]["total"] == 0,
                  f"{answer_list[9.85]['total']} {answer_list[10.8]['total']}")
    wall = _spot(answer_list[13.5], "wall")
    harness.check("the third photo's underline stands under its own box", wall["below"] > 1500 and wall["inside"] == 0 and [spot["id"] for spot in answer_list[13.5]["spots"]] == ["wall"], str(wall))
    wall_head = wall["head"]
    photo = answer_list[13.5]["photo"]
    harness.check("the underline is on the third photo", photo["left"] <= wall_head["left"] and wall_head["right"] <= photo["left"] + photo["width"], f"{wall_head} {photo}")


def test_the_brush_strokes_of_every_painted_photo_and_every_mark_are_reported_for_the_sound_and_end_where_the_photo_changes_defect():
    # Defect: the brush's sound is laid from the strokes the page reports; a scene of several photos reported the first photo's strokes only, and a stroke begun late played on over the next photo.
    # Fix: every photo's painting and every mark is reported, and a stroke still being drawn when the photo changes is reported only up to the change.
    answer = _read_switch([0.0])[0]
    stroke_list = answer["strokes"]
    harness.check("the page reports the 4 marks and the 5 strokes of the third photo's painting",
                  sorted(stroke["kind"] for stroke in stroke_list) == sorted(["paint"] * 5 + ["circle", "underline", "circle", "underline"]), str([stroke["kind"] for stroke in stroke_list]))
    paint_list = [stroke for stroke in stroke_list if stroke["kind"] == "paint"]
    painting_seconds = max(stroke["end"] for stroke in paint_list) - 9.0
    harness.check("the painting's strokes start at the third photo's animation (9.0 s) and the painting takes the brush's 1 to 3 s",
                  abs(min(stroke["begin"] for stroke in paint_list) - 9.0) < 1e-6 and 1.0 <= painting_seconds <= 3.0, str(paint_list))
    harness.check("each mark's stroke starts at the second its mark starts, in the order of the words", [round(stroke["begin"], 3) for stroke in stroke_list if stroke["kind"] != "paint"] == [0.0, 3.0, 6.0, 12.0],
                  str([stroke["begin"] for stroke in stroke_list]))
    two_painted_event_list = [PAINT_EVENT, _mark("circle", "face"), PAINT_EVENT, _mark("circle", "name")]
    two_painted = _read_page(event_list=two_painted_event_list, time_list=[0.0], spot_list=SPOT_PHOTO_LIST, photo_list=PHOTO_LIST[:2])[0]
    two_paint_list = [stroke for stroke in two_painted["strokes"] if stroke["kind"] == "paint"]
    harness.check("two painted photos report 10 painting strokes: 5 from the scene's start and 5 from the second photo's animation",
                  len(two_paint_list) == 10 and sum(1 for stroke in two_paint_list if stroke["begin"] < 3.0) == 5 and sum(1 for stroke in two_paint_list if stroke["begin"] >= 6.0 - 1e-6) == 5,
                  str([round(stroke["begin"], 2) for stroke in two_paint_list]))
    # the first circle takes 1.2 s but the second photo is cut in 0.8 s into the scene
    long_event = {"action": "circle", "targets": ["face"], "seconds": 1.2}
    short = _read_page(event_list=[long_event, _mark("circle", "name")], time_list=[0.0], spot_list=SPOT_PHOTO_LIST, photo_list=[PHOTO_LIST[0], {**PHOTO_LIST[1], "from_animation": 2}],
                       animation_seconds=0.8)[0]
    circle_list = [stroke for stroke in short["strokes"] if stroke["kind"] == "circle"]
    harness.check("the circle still being drawn when the second photo is cut in is reported only up to the cut, at 0.8 s", abs(circle_list[0]["end"] - 0.8) < 1e-6 and abs(circle_list[0]["begin"]) < 1e-6,
                  str(circle_list))
    harness.check("the second photo's circle is reported whole, from the cut", abs(circle_list[1]["begin"] - 0.8) < 1e-6 and circle_list[1]["end"] - circle_list[1]["begin"] > 0.6, str(circle_list))


def test_a_photo_with_no_mark_is_placed_on_its_focus_and_the_single_photo_form_reports_one_photo_defect():
    # Defect: a photo with no mark was always centred on its own middle, so a face off to the side could sit at the frame's edge. Fix: `focus` says which point of the photo the push-in centres on when the photo has no mark.
    focus_list = [PHOTO_LIST[0], {"src": "resource:second.png", "from_animation": 2, "focus": {"x": 0.7, "y": 0.5}}]
    answer = _read_page(event_list=[_mark("circle", "face"), PAINT_EVENT], time_list=[6.5], spot_list=SPOT_PHOTO_LIST, photo_list=focus_list)[0]
    photo = answer["photo"]
    window = answer["state"]["markWindow"]
    focus_x = photo["left"] + 0.7 * photo["width"]
    # the focus goes to the window's middle as far as the photo still covers the frame: here its right edge stops it
    window_middle = (window["left"] + window["right"]) / 2
    centred_focus_x = (1080 - photo["width"]) / 2 + 0.7 * photo["width"]
    harness.check("the second photo has no mark and moves its focus point toward the middle of the marks' window, as far as covering the frame lets it",
                  abs(focus_x - window_middle) < abs(centred_focus_x - window_middle) - 50, f"{focus_x} {centred_focus_x} {photo} {window}")
    harness.check("the photo's own middle is not there: the focus moved the photo", abs(photo["left"] + photo["width"] / 2 - (window["left"] + window["right"]) / 2) > 100, str(photo))
    single = _read_page(event_list=SCENE_EVENT_LIST, time_list=[0.0])[0]["state"]
    harness.check("a scene of the single photo form reports one photo, the first", single["photoCount"] == 1 and single["photoIndex"] == 0, f"{single['photoCount']} {single['photoIndex']}")


def test_a_photo_with_no_mark_keeps_a_face_near_its_side_whole_from_its_first_to_its_last_moment_defect():
    # Defect: a photo with no mark showed its middle, so the frame cut through a head standing near the photo's side.
    # Fix: the photo moves as little as needed for the faces the program found on it to stand whole in the frame.
    face = {"x": 0.03, "y": 0.2, "w": 0.18, "h": 0.16}
    first, last = _read_page(event_list=[PAINT_EVENT], time_list=[0.0, 2.9], spot_list=[], face_list=[face])
    for moment, photo in (("first", first["photo"]), ("last", last["photo"])):
        face_left = photo["left"] + face["x"] * photo["width"]
        face_right = photo["left"] + (face["x"] + face["w"]) * photo["width"]
        harness.check(f"the face is whole at the {moment} moment", face_left >= 0 and face_right <= 1080, f"{face_left} {face_right} {photo}")
    middle_left = (1080 - last["photo"]["width"]) / 2 + face["x"] * last["photo"]["width"]
    harness.check("in the photo's middle the face would be cut", middle_left < 0, str(middle_left))
