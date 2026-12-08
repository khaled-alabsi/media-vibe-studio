"""The `face_tour` web template: its contract and example hold together, every tool list knows it, a scene compiles with the photo as a
file, and a face box past the photo's edge, two boxes on one face and a visit of two faces are each refused by name. On the page, the
camera never draws the photo over 1.25 screen pixels per photo pixel: a large photo zooms to that limit and no further, a medium photo
zooms less, a photo too small to zoom keeps the camera on the whole photo with the tags gathering there; every name tag stands inside the
content area on no other tag, and its arrow ends at its face's ring."""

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

PAGE = config.PLAYBOOK_ROOT / "renderer_web" / "templates" / "face_tour.html"
MAX_PIXEL_SIZE = 1.25                                         # the most screen pixels one photo pixel may be drawn over
SCALE_TOLERANCE = 0.002                                       # a drawn scale is read back from a matrix to this much
EDGE_PX = 2                                                   # a box may stand this far outside the area (anti-aliasing)
OVERLAP_PX = 2                                                # two tags may share this much of a side (anti-aliasing)
FACE_LIST = [{"id": "left", "name": "Anna Mayer", "x": 0.15, "y": 0.2, "w": 0.1, "h": 0.2},
             {"id": "middle", "name": "Ben Okafor", "x": 0.45, "y": 0.25, "w": 0.1, "h": 0.2},
             {"id": "right", "name": "Cora Lindqvist", "x": 0.75, "y": 0.2, "w": 0.1, "h": 0.2}]
SMALL_FACE_LIST = [{**face, "w": 0.03, "h": 0.06} for face in FACE_LIST]    # 90 pixels wide on a 3000 pixel photo: the cap, not the face, ends the zoom
READ_SCRIPT = """
const world = document.getElementById("world");
const rect = (element) => { const box = element.getBoundingClientRect(); return {left: box.left, top: box.top, right: box.right, bottom: box.bottom}; };
const shown = (element) => { let value = 1; for (let node = element; node && node !== document.body; node = node.parentElement) { value *= parseFloat(getComputedStyle(node).opacity); } return value; };
const tagList = [...document.querySelectorAll(".ft-tag")].map((element) => ({face: element.dataset.face, text: element.textContent.trim(), shown: shown(element),
                                                                             scale: parseFloat(element.dataset.scale), box: rect(element)}));
const markList = [...document.querySelectorAll(".ft-mark")].map((element) => {
  const ring = element.querySelector(".ft-ring");
  const head = element.querySelector(".ft-head").getAttribute("points").split(" ").map((pair) => pair.split(",").map(Number));
  return {shown: shown(element), ring: {left: parseFloat(ring.getAttribute("x")), top: parseFloat(ring.getAttribute("y")),
                                        right: parseFloat(ring.getAttribute("x")) + parseFloat(ring.getAttribute("width")),
                                        bottom: parseFloat(ring.getAttribute("y")) + parseFloat(ring.getAttribute("height"))}, tip: head[0]};
});
return {baseScale: parseFloat(world.dataset.baseScale), zoomCap: parseFloat(world.dataset.zoomCap), isZoomOn: world.dataset.isZoomOn === "true",
        drawnScale: new DOMMatrix(getComputedStyle(world).transform).a, tags: tagList, marks: markList,
        area: {left: 120, top: 340, right: 960, bottom: 1500}, width: innerWidth, height: innerHeight};
"""


@lru_cache(maxsize=None)
def _write_photo(width: int,
                 height: int) -> Path:
    """Give me a folder that holds `photo.png`, a picture of `width` by `height` pixels."""

    folder = Path(tempfile.mkdtemp())
    Image.new(mode="RGB", size=(width, height), color=(120, 90, 160)).save(folder / "photo.png")

    return folder


def _compile(photo_size: tuple[int, int],
             face_list: list[dict],
             event_list: list[dict],
             resolution: tuple[int, int] = page_probe.TALL) -> tuple[dict | None, ValidationReport]:
    """Compile a `face_tour` scene whose photo is a picture of `photo_size`; each event of `event_list` is one animation, in order."""

    animation_list = [{"index": number, "start": 3.0 * (number - 1), "end": 3.0 * number} for number in range(1, len(event_list) + 1)]
    spec_animation_list = [{"animation": number, "events": [event]} for number, event in enumerate(event_list, start=1)]
    spec = {"template": "face_tour", "header": "Cast", "web_data": {"src": "resource:photo.png", "faces": face_list}, "animations": spec_animation_list}
    plan = ScenePlanRequest(template="face_tour", cast_dict={}, on_screen_dict={}, resource_dir=_write_photo(*photo_size))

    return timeline_compile_service.compile_timeline(VisualSpec.model_validate(spec),
                                                     {"slug": "s01-cast", "duration": 3.0 * len(event_list) + 0.6, "animations": animation_list},
                                                     resolution, 15, plan)


def _read_page(photo_size: tuple[int, int],
               event_list: list[dict],
               time: float,
               face_list: list[dict] | None = None) -> dict | None:
    """Open the page on a scene over a photo of `photo_size`, seek to `time` and give me what it drew."""

    timeline, report = _compile(photo_size=photo_size, face_list=face_list or FACE_LIST, event_list=event_list)
    harness.check(f"the face tour over a {photo_size[0]} x {photo_size[1]} photo compiles", report.ok, str([finding.as_dict() for finding in report.findings]))
    placed = page_probe.event_timing.place_event_starts(timeline=timeline)
    page_probe.theme.apply_style(page_probe.STYLE_NAME)
    look = dict(page_probe.theme.STYLES[page_probe.STYLE_NAME])
    look["NAME"] = page_probe.STYLE_NAME
    look["HEADER"] = page_probe.theme.find_header_colour()
    case = {"templatesDir": str(page_probe.PAGES), "timeline": placed, "style": look, "seek": time, "expression": f"async () => {{{READ_SCRIPT}}}"}

    return page_probe.probe([case])[0]


def _visit(face_id: str) -> dict:

    return {"action": "visit", "targets": [face_id]}


def test_the_face_tour_contract_and_example_hold_together_and_every_tool_list_knows_it():
    contract = web_template_contract_service.load_web_template_contracts()["face_tour"]
    report = ValidationReport(subject="face_tour")
    web_template_contract_service.check_scene(template="face_tour", scene_data=contract.example["data"], events=contract.example["events"], report=report)
    harness.check("the example passes the contract", report.ok, str([finding.as_dict() for finding in report.findings]))
    harness.check("the contract's actions are visit and overview", sorted(contract.actions) == ["overview", "visit"], str(sorted(contract.actions)))
    page_text = PAGE.read_text(encoding="utf-8")
    harness.check("the page has a branch for each action of the contract", all(f'"{action}"' in page_text for action in contract.actions), str(contract.actions))
    harness.check("the example visits every face and ends on the whole photo",
                  [event["action"] for event in contract.example["events"]] == ["visit", "visit", "visit", "overview"]
                  and sorted(event["targets"][0] for event in contract.example["events"] if event["action"] == "visit")
                  == sorted(face["id"] for face in contract.example["data"]["faces"]), str(contract.example["events"]))
    harness.check("the contract tells the scene designer how to read a face box off the photo", bool(contract.design_notes) and "photo" in contract.design_notes[0],
                  str(contract.design_notes))
    use_case_list = tool_index_service.load_use_cases()
    harness.check("face_tour is the home of one use case", tool_index_service.find_tools_with_two_homes(use_case_list) == []
                  and "face_tour" not in tool_index_service.find_tools_without_home(use_case_list))
    harness.check("face_tour is offered in a tall video", "face_tour" in config.settings.render.tall_templates)
    harness.check("the tool index names face_tour with its link", "- `face_tour`:" in tool_index_service.TOOL_INDEX_FILE.read_text(encoding="utf-8"))


def test_a_scene_compiles_with_the_photo_as_its_file_and_keeps_its_visits():
    timeline, report = _compile(photo_size=(1200, 800), face_list=FACE_LIST, event_list=[_visit("left"), _visit("right"), {"action": "overview", "targets": []}])
    harness.check("the scene compiles", report.ok and timeline is not None, str([finding.as_dict() for finding in report.findings]))
    photo_path = _write_photo(1200, 800) / "photo.png"
    harness.check("the photo is the run's file", timeline["data"]["src"] == str(photo_path), str(timeline["data"]["src"]))
    harness.check("the events keep their order and their faces",
                  [(event["action"], event["targets"]) for event in timeline["events"]] == [("visit", ["left"]), ("visit", ["right"]), ("overview", [])],
                  str(timeline["events"]))


def test_a_face_box_past_the_photos_edge_two_boxes_on_one_face_and_a_visit_of_two_faces_are_refused_by_name():
    outside_list = [{**FACE_LIST[0], "x": 0.95, "w": 0.2}, FACE_LIST[1]]
    _, outside_report = _compile(photo_size=(1200, 800), face_list=outside_list, event_list=[_visit("left")])
    harness.check("a box that reaches past the photo's right edge is refused", harness.codes(outside_report) == {"FACE_BOX_OUTSIDE"}, str(outside_report.findings))
    same_list = [FACE_LIST[0], {**FACE_LIST[0], "id": "twin", "x": 0.16, "y": 0.21}]
    _, same_report = _compile(photo_size=(1200, 800), face_list=same_list, event_list=[_visit("left")])
    harness.check("two boxes on the same face are refused", harness.codes(same_report) == {"FACE_BOX_SAME_FACE"}, str(same_report.findings))
    two_event = {"action": "visit", "targets": ["left", "right"]}
    _, two_report = _compile(photo_size=(1200, 800), face_list=FACE_LIST, event_list=[two_event])
    harness.check("a visit of two faces is refused", harness.codes(two_report) == {"EVENT_TARGET_UNKNOWN"}, str(two_report.findings))
    unknown_report = ValidationReport(subject="face_tour")
    web_template_contract_service.check_scene(template="face_tour", scene_data={"src": "resource:photo.png", "faces": FACE_LIST},
                                              events=[{"animation": 1, **_visit("nobody")}], report=unknown_report)
    harness.check("a visit of a face the scene lacks is refused", harness.codes(unknown_report) == {"EVENT_TARGET_UNKNOWN"}, str(unknown_report.findings))
    touching_list = [FACE_LIST[0], {**FACE_LIST[1], "x": 0.24, "y": 0.2}]
    _, touching_report = _compile(photo_size=(1200, 800), face_list=touching_list, event_list=[_visit("left")])
    harness.check("two heads that only touch are two faces and pass", touching_report.ok, str(touching_report.findings))


def test_a_large_photo_zooms_to_one_and_a_quarter_screen_pixels_per_photo_pixel_and_no_further():
    result = _read_page(photo_size=(3000, 1500), event_list=[_visit("left"), _visit("right")], time=2.9, face_list=SMALL_FACE_LIST)
    harness.check("the page reads the photo's pixel size", result is not None and abs(result["baseScale"] - 840 / 3000) < 0.0005, str(result))
    harness.check("the zoom cap is 1.25 over the scale of the whole photo",
                  abs(result["zoomCap"] - MAX_PIXEL_SIZE / result["baseScale"]) < 0.01 and result["isZoomOn"], str(result))
    harness.check("on a face the camera draws the photo at exactly 1.25 screen pixels per photo pixel, where a 90 pixel face would otherwise be drawn larger",
                  abs(result["drawnScale"] - MAX_PIXEL_SIZE) < SCALE_TOLERANCE, str(result["drawnScale"]))
    harness.check("the tag says the visited person's name", [tag["text"] for tag in result["tags"] if tag["shown"] > 0.9] == ["Anna Mayer"], str(result["tags"]))


def test_a_medium_photo_zooms_less_and_a_face_that_fills_little_of_it_gets_no_more_than_the_cap():
    result = _read_page(photo_size=(1200, 800), event_list=[_visit("left"), _visit("right")], time=2.9)
    harness.check("a 1200 pixel photo is drawn at 0.7 on the whole and may zoom 1.79 times", abs(result["baseScale"] - 0.7) < 0.001
                  and abs(result["zoomCap"] - MAX_PIXEL_SIZE / 0.7) < 0.01, str(result))
    harness.check("the camera stands at no more than 1.25 on a face", result["drawnScale"] <= MAX_PIXEL_SIZE + SCALE_TOLERANCE, str(result["drawnScale"]))
    wide_face_list = [{**FACE_LIST[0], "w": 0.3, "h": 0.4}, FACE_LIST[1]]
    wide_result = _read_page(photo_size=(1200, 800), event_list=[_visit("left")], time=2.9, face_list=wide_face_list)
    harness.check("a face that is 360 pixels wide is drawn at 40% of the area's width, a scale of 0.4 * 840 / 360 = 0.93, below the cap",
                  abs(wide_result["drawnScale"] - 0.4 * 840 / 360) < SCALE_TOLERANCE, str(wide_result))


def test_a_photo_too_small_to_zoom_keeps_the_camera_on_the_whole_photo_and_the_tags_gather_on_it():
    result = _read_page(photo_size=(600, 400), event_list=[_visit("left"), _visit("middle"), {"action": "overview", "targets": []}], time=8.9)
    harness.check("a 600 pixel photo is already drawn at 1.25, so the zoom is off", result["baseScale"] == MAX_PIXEL_SIZE and not result["isZoomOn"]
                  and abs(result["zoomCap"] - 1) < 0.001, str(result))
    harness.check("the camera draws the photo at 1.25 and never larger", abs(result["drawnScale"] - MAX_PIXEL_SIZE) < SCALE_TOLERANCE, str(result["drawnScale"]))
    after_two = _read_page(photo_size=(600, 400), event_list=[_visit("left"), _visit("middle")], time=5.9)
    harness.check("with no zoom the first person's tag stays when the second is visited, and both point at their faces",
                  sorted(tag["text"] for tag in after_two["tags"] if tag["shown"] > 0.9) == ["Anna Mayer", "Ben Okafor"], str(after_two["tags"]))
    harness.check("the overview shows the three tags", sorted(tag["text"] for tag in result["tags"] if tag["shown"] > 0.9) == ["Anna Mayer", "Ben Okafor", "Cora Lindqvist"],
                  str(result["tags"]))


def test_every_tag_stands_inside_the_content_area_on_no_other_tag_and_its_arrow_ends_at_its_ring():
    for photo_size, time in (((3000, 1500), 8.9), ((600, 400), 8.9), ((1200, 800), 5.9)):
        result = _read_page(photo_size=photo_size, event_list=[_visit("left"), _visit("middle"), {"action": "overview", "targets": []}], time=time,
                            face_list=SMALL_FACE_LIST if photo_size[0] == 3000 else None)
        area = result["area"]
        shown_list = [tag for tag in result["tags"] if tag["shown"] > 0.9]
        harness.check(f"{photo_size[0]} px photo: tags are on the screen", len(shown_list) > 0, str(result["tags"]))
        for tag in shown_list:
            box = tag["box"]
            harness.check(f"{photo_size[0]} px photo: the tag {tag['text']} is inside the content area",
                          box["left"] >= area["left"] - EDGE_PX and box["right"] <= area["right"] + EDGE_PX and box["top"] >= area["top"] - EDGE_PX
                          and box["bottom"] <= area["bottom"] + EDGE_PX, str(box))
        for first_index, first in enumerate(shown_list):
            for second in shown_list[first_index + 1:]:
                is_apart = (first["box"]["right"] <= second["box"]["left"] + OVERLAP_PX or second["box"]["right"] <= first["box"]["left"] + OVERLAP_PX
                            or first["box"]["bottom"] <= second["box"]["top"] + OVERLAP_PX or second["box"]["bottom"] <= first["box"]["top"] + OVERLAP_PX)
                harness.check(f"{photo_size[0]} px photo: the tags {first['text']} and {second['text']} do not overlap", is_apart, f"{first['box']} {second['box']}")
        for mark in [mark for mark in result["marks"] if mark["shown"] > 0.9]:
            tip_x, tip_y = mark["tip"]
            ring = mark["ring"]
            is_at_ring = ring["left"] - EDGE_PX <= tip_x <= ring["right"] + EDGE_PX and (abs(tip_y - ring["top"]) < EDGE_PX or abs(tip_y - ring["bottom"]) < EDGE_PX)
            harness.check(f"{photo_size[0]} px photo: an arrow's tip lies on its face's ring", is_at_ring, f"tip {mark['tip']} ring {ring}")
