"""The `face_tour` web template: its contract and example hold together, every tool list knows it, a scene compiles with the photo as a
file, and a face box past the photo's edge, two boxes on one face and a visit of two faces are each refused by name. On the page, the
camera never draws the photo over 1.25 screen pixels per photo pixel: a large photo zooms to that limit and no further, a medium photo
zooms less, a photo too small to zoom keeps the camera on the whole photo. The page draws no arrow and no ring; one small name card
shows at a time, fades in once the camera rests on the face and fades out before the camera moves on; the overview shows no card; a card
stands inside the content area and covers no face."""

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
HEAD_GROW_DOWN = 0.35                                         # a head reaches this share of the face box's height below the box (the chin and the neck)
HEAD_GROW_SIDE = 0.15                                         # and this share of its width to each side (the hair and the ears)
HEAD_GAP_PX = 32                                              # a card keeps at least this far from every whole head
VISIBLE = 0.02                                               # a card whose opacity is above this can be seen
NAME_PX_RANGE = (40, 48)                                      # the name on a card, in a tall frame
ROLE_PX_MAX = 36                                             # the role under the name is smaller than the name
FACE_LIST = [{"id": "left", "name": "Anna Mayer", "role": "Alfred", "x": 0.15, "y": 0.2, "w": 0.1, "h": 0.2},
             {"id": "middle", "name": "Ben Okafor", "x": 0.45, "y": 0.25, "w": 0.1, "h": 0.2},
             {"id": "right", "name": "Cora Lindqvist", "x": 0.75, "y": 0.2, "w": 0.1, "h": 0.2}]
SMALL_FACE_LIST = [{**face, "w": 0.03, "h": 0.06} for face in FACE_LIST]    # 90 pixels wide on a 3000 pixel photo: the cap, not the face, ends the zoom
READ_SCRIPT = """
const world = document.getElementById("world");
const rect = (element) => { const box = element.getBoundingClientRect(); return {left: box.left, top: box.top, right: box.right, bottom: box.bottom}; };
const shown = (element) => { let value = 1; for (let node = element; node && node !== document.body; node = node.parentElement) { value *= parseFloat(getComputedStyle(node).opacity); } return value; };
const cardList = [...document.querySelectorAll(".ft-card")].map((element) => {
  const role = element.querySelector(".ft-role");
  return {face: element.dataset.face, name: element.querySelector(".ft-name").textContent.trim(), role: role ? role.textContent.trim() : null,
          nameSize: parseFloat(getComputedStyle(element.querySelector(".ft-name")).fontSize), roleSize: role ? parseFloat(getComputedStyle(role).fontSize) : null,
          shown: shown(element), box: rect(element)};
});
const matrix = new DOMMatrix(getComputedStyle(world).transform);
const backdrop = document.getElementById("backdrop");
const hasPhotoCopy = Boolean(backdrop) && getComputedStyle(backdrop).display !== "none" && Boolean(backdrop.getAttribute("src"));
return {hasPhotoCopy, baseScale: parseFloat(world.dataset.baseScale), zoomCap: parseFloat(world.dataset.zoomCap), isZoomOn: world.dataset.isZoomOn === "true",
        drawnScale: matrix.a, x: matrix.e, y: matrix.f, cards: cardList, markCount: document.querySelectorAll("svg, .ft-mark, .ft-ring, .ft-tag").length,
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


def _read_pages(photo_size: tuple[int, int],
                event_list: list[dict],
                time_list: list[float],
                face_list: list[dict] | None = None,
                resolution: tuple[int, int] = page_probe.TALL) -> list[dict | None]:
    """Open the page on a scene over a photo of `photo_size`, seek to each of `time_list` and give me what it drew at each."""

    timeline, report = _compile(photo_size=photo_size, face_list=face_list or FACE_LIST, event_list=event_list,
                                resolution=resolution)
    harness.check(f"the face tour over a {photo_size[0]} x {photo_size[1]} photo compiles", report.ok, str([finding.as_dict() for finding in report.findings]))
    placed = page_probe.event_timing.place_event_starts(timeline=timeline)
    page_probe.theme.apply_style(page_probe.STYLE_NAME)
    look = dict(page_probe.theme.STYLES[page_probe.STYLE_NAME])
    look["NAME"] = page_probe.STYLE_NAME
    look["HEADER"] = page_probe.theme.find_header_colour()

    return page_probe.probe([{"templatesDir": str(page_probe.PAGES), "timeline": placed, "style": look, "seek": time,
                              "expression": f"async () => {{{READ_SCRIPT}}}"} for time in time_list])


def _read_page(photo_size: tuple[int, int],
               event_list: list[dict],
               time: float,
               face_list: list[dict] | None = None) -> dict | None:
    """Open the page on a scene over a photo of `photo_size`, seek to `time` and give me what it drew."""

    return _read_pages(photo_size=photo_size, event_list=event_list, time_list=[time], face_list=face_list)[0]


def _visit(face_id: str) -> dict:

    return {"action": "visit", "targets": [face_id]}


def _seen_cards(result: dict) -> list[dict]:
    """Give me the cards of `result` that can be seen."""

    return [card for card in result["cards"] if card["shown"] > VISIBLE]


def _screen_face_box(face: dict,
                     photo_size: tuple[int, int],
                     result: dict) -> dict:
    """Give me where `face`'s box stands on the screen, from the camera `result` read back."""

    scale = result["drawnScale"]

    return {"left": result["x"] + scale * face["x"] * photo_size[0], "top": result["y"] + scale * face["y"] * photo_size[1],
            "right": result["x"] + scale * (face["x"] + face["w"]) * photo_size[0], "bottom": result["y"] + scale * (face["y"] + face["h"]) * photo_size[1]}


def _screen_head_box(face: dict,
                     photo_size: tuple[int, int],
                     result: dict) -> dict:
    """Give me where `face`'s whole head stands on the screen: its box grown down by the chin and neck and to each side by the least a head needs."""

    box = _screen_face_box(face=face, photo_size=photo_size, result=result)
    width = box["right"] - box["left"]
    height = box["bottom"] - box["top"]

    return {"left": box["left"] - HEAD_GROW_SIDE * width, "top": box["top"], "right": box["right"] + HEAD_GROW_SIDE * width, "bottom": box["bottom"] + HEAD_GROW_DOWN * height}


def _gap_between(first: dict,
                 second: dict) -> float:
    """Give me the distance in pixels between two boxes, 0 when they touch or overlap."""

    across = max(second["left"] - first["right"], first["left"] - second["right"], 0)
    down = max(second["top"] - first["bottom"], first["top"] - second["bottom"], 0)

    return (across ** 2 + down ** 2) ** 0.5


def _is_apart(first: dict,
              second: dict) -> bool:
    """Say whether two boxes share no area."""

    return (first["right"] <= second["left"] + EDGE_PX or second["right"] <= first["left"] + EDGE_PX
            or first["bottom"] <= second["top"] + EDGE_PX or second["bottom"] <= first["top"] + EDGE_PX)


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
    face_property_list = contract.data_schema["properties"]["faces"]["items"]["properties"]
    harness.check("a face may carry a role, and the example gives one", "role" in face_property_list
                  and any("role" in face for face in contract.example["data"]["faces"]), str(sorted(face_property_list)))
    contract_text = (config.PLAYBOOK_ROOT / "renderer_web" / "templates" / "face_tour.contract.json").read_text(encoding="utf-8").lower()
    harness.check("the contract talks of no arrow and no ring", "arrow" not in contract_text and " ring" not in contract_text, "arrow or ring in the contract")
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
    result = _read_page(photo_size=(4000, 2000), event_list=[_visit("left"), _visit("right")], time=2.9, face_list=SMALL_FACE_LIST)
    harness.check("the page draws the whole view as tall as the frame", result is not None and abs(result["baseScale"] - 1920 / 2000) < 0.0005, str(result))
    harness.check("the zoom cap is 1.25 over the scale of the whole view",
                  abs(result["zoomCap"] - MAX_PIXEL_SIZE / result["baseScale"]) < 0.01 and result["isZoomOn"], str(result))
    harness.check("on a face the camera draws the photo at exactly 1.25 screen pixels per photo pixel, where a 90 pixel face would otherwise be drawn larger",
                  abs(result["drawnScale"] - MAX_PIXEL_SIZE) < SCALE_TOLERANCE, str(result["drawnScale"]))
    harness.check("the card says the visited person's name", [card["name"] for card in _seen_cards(result)] == ["Anna Mayer"], str(result["cards"]))


def test_a_medium_photo_zooms_less_and_a_face_that_fills_little_of_it_gets_no_more_than_the_cap():
    result = _read_page(photo_size=(1200, 800), event_list=[_visit("left"), _visit("right")], time=2.9)
    harness.check("a 1200 pixel photo is drawn at 0.7 on the whole and may zoom 1.79 times", abs(result["baseScale"] - 0.7) < 0.001
                  and abs(result["zoomCap"] - MAX_PIXEL_SIZE / 0.7) < 0.01, str(result))
    harness.check("the camera stands at no more than 1.25 on a face", result["drawnScale"] <= MAX_PIXEL_SIZE + SCALE_TOLERANCE, str(result["drawnScale"]))
    wide_face_list = [{**FACE_LIST[0], "w": 0.3, "h": 0.4}, FACE_LIST[1]]
    wide_result = _read_page(photo_size=(1200, 800), event_list=[_visit("left")], time=2.9, face_list=wide_face_list)
    harness.check("a face that is 360 pixels wide is drawn at 40% of the area's width, a scale of 0.4 * 840 / 360 = 0.93, below the cap",
                  abs(wide_result["drawnScale"] - 0.4 * 840 / 360) < SCALE_TOLERANCE, str(wide_result))


def test_a_photo_too_small_to_zoom_keeps_the_camera_on_the_whole_photo_and_shows_one_card_at_a_time():
    result = _read_page(photo_size=(600, 400), event_list=[_visit("left"), _visit("middle"), {"action": "overview", "targets": []}], time=8.9)
    harness.check("a 600 pixel photo is already drawn at 1.25, so the zoom is off", result["baseScale"] == MAX_PIXEL_SIZE and not result["isZoomOn"]
                  and abs(result["zoomCap"] - 1) < 0.001, str(result))
    harness.check("the camera draws the photo at 1.25 and never larger", abs(result["drawnScale"] - MAX_PIXEL_SIZE) < SCALE_TOLERANCE, str(result["drawnScale"]))
    after_two = _read_page(photo_size=(600, 400), event_list=[_visit("left"), _visit("middle")], time=5.9)
    harness.check("with no zoom the first person's card is gone when the second is visited, and only the second shows",
                  [card["name"] for card in _seen_cards(after_two)] == ["Ben Okafor"], str(after_two["cards"]))
    harness.check("the overview shows no card", _seen_cards(result) == [], str(result["cards"]))


def test_a_tall_overview_fills_the_frame_height_and_pans_across_the_group_with_no_copy_of_the_photo_behind_it_defect():
    # Defect: in a tall video the overview drew a wide group photo small in the middle of the frame over a blurred, darker copy
    # of itself, which constitution rule 4 forbids ("Never a picture on top of a picture"). Fix: no copy of the photo stands
    # behind it, and the overview of a photo large enough draws it as tall as the frame and pans from one side of the group
    # to the other, so every face is seen.
    photo_size = (4000, 2000)                                 # 1920 px tall at 0.96 screen px per photo px, under the cap
    event_list = [_visit("left"), _visit("right"), {"action": "overview", "targets": []}]
    start, end = _read_pages(photo_size=photo_size, event_list=event_list, time_list=[7.4, 8.9], face_list=SMALL_FACE_LIST)
    harness.check("no copy of the photo stands behind it", not start["hasPhotoCopy"] and not end["hasPhotoCopy"], str(start["hasPhotoCopy"]))
    drawn_height = end["drawnScale"] * photo_size[1]
    harness.check("the overview draws the photo as tall as the frame", drawn_height >= end["height"] - EDGE_PX, f"{drawn_height:.0f} of {end['height']}")
    harness.check("never over the pixel cap", end["drawnScale"] <= MAX_PIXEL_SIZE + SCALE_TOLERANCE, str(end["drawnScale"]))
    harness.check("the overview pans across the group", abs(end["x"] - start["x"]) >= 100, f"x {start['x']:.0f} then {end['x']:.0f}")


def test_a_wide_frame_is_covered_by_the_photo_with_no_dark_band_beside_it_defect():
    # Defect: in a wide video the whole photo was fitted into the content area, so a 1600 x 1200 photo stood at about 57% of
    # the frame's width between two dark bands (constitution rule 4).
    # Fix: when the photo's pixels allow it, the photo covers the wide frame edge to edge, on the whole view and on a face.
    photo_size = (1600, 1200)
    frame_width, frame_height = page_probe.WIDE
    event_list = [_visit("left"), {"action": "overview", "targets": []}]
    at_start, on_face = _read_pages(photo_size=photo_size, event_list=event_list, time_list=[0.1, 2.9], resolution=page_probe.WIDE)
    for moment, result in (("at the start", at_start), ("on a face", on_face)):
        right = result["x"] + result["drawnScale"] * photo_size[0]
        bottom = result["y"] + result["drawnScale"] * photo_size[1]
        harness.check(f"{moment} the photo reaches the frame's left and right edges",
                      result["x"] <= EDGE_PX and right >= frame_width - EDGE_PX, f"{result['x']:.0f} to {right:.0f}")
        harness.check(f"{moment} it reaches the frame's top and bottom edges",
                      result["y"] <= EDGE_PX and bottom >= frame_height - EDGE_PX, f"{result['y']:.0f} to {bottom:.0f}")
        harness.check(f"{moment} it is never over the pixel cap", result["drawnScale"] <= MAX_PIXEL_SIZE + SCALE_TOLERANCE,
                      str(result["drawnScale"]))
    small = _read_pages(photo_size=(800, 600), event_list=event_list, time_list=[0.1], resolution=page_probe.WIDE)[0]
    harness.check("a photo too small to cover the wide frame stays whole at the pixel cap",
                  abs(small["drawnScale"] - MAX_PIXEL_SIZE) < SCALE_TOLERANCE and small["x"] > EDGE_PX, str(small))


def test_a_tall_frame_is_covered_on_every_face_of_the_tour_and_the_visited_face_is_whole_defect():
    # Defect: in a tall video a visited face stood on a strip of the photo, a quarter of the frame high, between two dark bands.
    # Fix: the photo covers the frame on every view, and the camera moves along it to the visited face.
    photo_size = (1600, 1200)
    frame_width, frame_height = page_probe.TALL
    event_list = [_visit("left"), _visit("middle"), _visit("right")]
    for face, result in zip(FACE_LIST, _read_pages(photo_size=photo_size, event_list=event_list, time_list=[2.9, 5.9, 8.9])):
        right = result["x"] + result["drawnScale"] * photo_size[0]
        bottom = result["y"] + result["drawnScale"] * photo_size[1]
        harness.check(f"on {face['name']} the photo covers the frame",
                      result["x"] <= EDGE_PX and result["y"] <= EDGE_PX and right >= frame_width - EDGE_PX and bottom >= frame_height - EDGE_PX, str(result))
        box = _screen_face_box(face=face, photo_size=photo_size, result=result)
        harness.check(f"{face['name']}'s face is whole", box["left"] >= 0 and box["right"] <= frame_width, str(box))


def test_a_tall_tour_travels_one_way_from_its_first_picture_to_its_last_defect():
    # Defect: a tall scene opened on the middle of the group, so a tour from the right man to the left one went right first and
    # then all the way back, and the closing walk always began at the left edge, wherever the camera stood.
    # Fix: the scene opens on the side its visits start from, and the closing walk begins on the side the camera stands on.
    photo_size = (4000, 2000)
    time_list = [round(0.25 * step, 2) for step in range(1, 24)]
    for label, event_list in (("right to left", [_visit("right"), _visit("left")]), ("left to right", [_visit("left"), _visit("right")]),
                              ("the right face, then the group", [_visit("right"), {"action": "overview", "targets": []}]),
                              ("the left face, then the group", [_visit("left"), {"action": "overview", "targets": []}])):
        result_list = _read_pages(photo_size=photo_size, event_list=event_list, time_list=time_list, face_list=SMALL_FACE_LIST)
        # the photo's middle under the frame's middle, as a share of the photo's width: it says where the camera looks, whatever the zoom
        look_list = [(result["width"] / 2 - result["x"]) / (result["drawnScale"] * photo_size[0]) for result in result_list]
        step_list = [after - before for before, after in zip(look_list, look_list[1:])]
        way = 1 if look_list[-1] > look_list[0] else -1
        back = max(-way * step for step in step_list)
        harness.check(f"{label}: the camera crosses the photo", abs(look_list[-1] - look_list[0]) > 0.3, str([round(look, 2) for look in look_list]))
        harness.check(f"{label}: the camera never turns back by more than a small settling move", back < 0.05, str([round(look, 2) for look in look_list]))


def test_the_page_draws_no_arrow_and_no_ring_and_the_overview_shows_no_card():
    result_list = _read_pages(photo_size=(3000, 1500), event_list=[_visit("left"), _visit("middle"), {"action": "overview", "targets": []}],
                              time_list=[0.1, 2.9, 8.9], face_list=SMALL_FACE_LIST)
    harness.check("the page holds no arrow, ring or tag element", all(result["markCount"] == 0 for result in result_list), str([result["markCount"] for result in result_list]))
    harness.check("the scene opens on the whole photo with no card", _seen_cards(result_list[0]) == [], str(result_list[0]["cards"]))
    harness.check("the overview shows no card", _seen_cards(result_list[2]) == [], str(result_list[2]["cards"]))
    harness.check("the overview is the whole photo again", abs(result_list[2]["drawnScale"] - result_list[2]["baseScale"]) < SCALE_TOLERANCE, str(result_list[2]))


def test_one_card_shows_at_a_time_it_fades_in_on_a_resting_camera_and_fades_out_before_the_camera_moves():
    event_list = [_visit("left"), _visit("middle"), _visit("right"), {"action": "overview", "targets": []}]
    time_list = [round(0.25 * step, 2) for step in range(0, 46)]
    result_list = _read_pages(photo_size=(3000, 1500), event_list=event_list, time_list=time_list, face_list=SMALL_FACE_LIST)
    harness.check("the page was read at every moment", all(result is not None for result in result_list), str(len(result_list)))
    most = max(len(_seen_cards(result)) for result in result_list)
    harness.check("never more than one card can be seen, over 11.5 seconds of the scene", most <= 1, f"{most} cards at once")
    # a camera is moving at a moment when its drawn place differs from the one a quarter second before
    moving_list = [(time, result) for time, result, earlier in zip(time_list[1:], result_list[1:], result_list)
                   if abs(result["x"] - earlier["x"]) > 0.5 or abs(result["y"] - earlier["y"]) > 0.5 or abs(result["drawnScale"] - earlier["drawnScale"]) > 0.0005]
    harness.check("the camera moves at some moments", len(moving_list) > 0, "no move read")
    harness.check("no card is seen on a moment the camera has moved since the moment before (it fades in after arriving and out before leaving)",
                  all(not _seen_cards(result) for time, result in moving_list),
                  str([(time, [card["name"] for card in _seen_cards(result)]) for time, result in moving_list if _seen_cards(result)]))
    harness.check("each of the three people has its card on a resting camera", sorted({card["name"] for result in result_list for card in _seen_cards(result)})
                  == ["Anna Mayer", "Ben Okafor", "Cora Lindqvist"], str(sorted({card["name"] for result in result_list for card in _seen_cards(result)})))


def test_on_a_row_of_four_people_no_card_touches_a_chin_a_neck_or_a_neighbours_head():
    row_list = [{"id": "caine", "name": "Michael Caine", "role": "Alfred", "x": 0.115, "y": 0.065, "w": 0.09, "h": 0.15},
                {"id": "eckhart", "name": "Aaron Eckhart", "x": 0.365, "y": 0.105, "w": 0.082, "h": 0.19},
                {"id": "gyllenhaal", "name": "Maggie Gyllenhaal", "x": 0.556, "y": 0.11, "w": 0.112, "h": 0.18},
                {"id": "bale", "name": "Christian Bale", "x": 0.7925, "y": 0.097, "w": 0.08, "h": 0.19}]
    photo_size = (1600, 950)
    time_list = [2.9, 5.9, 8.9, 11.9]
    result_list = _read_pages(photo_size=photo_size, event_list=[_visit(face["id"]) for face in row_list] + [{"action": "overview", "targets": []}],
                              time_list=time_list, face_list=row_list)
    for face, time, result in zip(row_list, time_list, result_list):
        card_list = _seen_cards(result)
        harness.check(f"{face['name']} at {time} s: one card shows, with this person's name", [card["name"] for card in card_list] == [face["name"]], str(result["cards"]))
        for card in card_list:
            for other in row_list:
                head_box = _screen_head_box(other, photo_size, result)
                gap = _gap_between(card["box"], head_box)
                harness.check(f"{face['name']}'s card stays {HEAD_GAP_PX} px off the whole head of {other['name']}", gap >= HEAD_GAP_PX - EDGE_PX,
                              f"gap {gap:.1f} px, card {card['box']}, head {head_box}")


def test_a_card_stands_nearer_its_own_head_than_any_other_head_defect():
    # Defect: in a wide video a face tour of three men showed Patrick Stewart's card above the head of the man beside him,
    # since no place beside Stewart's own face was free and the page slid the card along the top, over the neighbour.
    # Fix: the page takes a place nearer the visited head than any other head first, and only then any free place.
    trio_list = [{"id": "left", "name": "Ian McKellen", "x": 0.15, "y": 0.09, "w": 0.19, "h": 0.24},
                 {"id": "middle", "name": "Billy Crudup", "x": 0.43, "y": 0.16, "w": 0.18, "h": 0.19},
                 {"id": "right", "name": "Patrick Stewart", "x": 0.71, "y": 0.13, "w": 0.19, "h": 0.22}]
    photo_size = (1600, 1603)
    visited_list = [trio_list[0], trio_list[2]]                  # the man in the middle is never named, so never visited
    time_list = [2.9, 5.9]
    result_list = _read_pages(photo_size=photo_size, event_list=[_visit(face["id"]) for face in visited_list] + [{"action": "overview", "targets": []}],
                              time_list=time_list, face_list=trio_list, resolution=page_probe.WIDE)
    for face, time, result in zip(visited_list, time_list, result_list):
        card_list = _seen_cards(result)
        harness.check(f"{face['name']} at {time} s: one card shows, with this person's name", [card["name"] for card in card_list] == [face["name"]], str(result["cards"]))
        for card in card_list:
            box = card["box"]
            middle = {"left": (box["left"] + box["right"]) / 2, "top": (box["top"] + box["bottom"]) / 2}
            middle = {**middle, "right": middle["left"], "bottom": middle["top"]}
            own_gap = _gap_between(middle, _screen_head_box(face, photo_size, result))
            for other in trio_list:
                if other["id"] == face["id"]:
                    continue
                other_gap = _gap_between(middle, _screen_head_box(other, photo_size, result))
                harness.check(f"the middle of {face['name']}'s card stands nearer this person's head than {other['name']}'s", own_gap < other_gap,
                              f"own gap {own_gap:.1f} px, gap to {other['name']} {other_gap:.1f} px, card {box}")


def test_a_card_is_small_stands_inside_the_content_area_and_covers_no_face():
    for photo_size, time_list, face_list in (((3000, 1500), [2.9, 5.9], SMALL_FACE_LIST), ((600, 400), [2.9, 5.9], None), ((1200, 800), [2.9, 5.9], None)):
        used_face_list = face_list or FACE_LIST
        result_list = _read_pages(photo_size=photo_size, event_list=[_visit("left"), _visit("middle"), {"action": "overview", "targets": []}],
                                  time_list=time_list, face_list=face_list)
        for time, result in zip(time_list, result_list):
            card_list = _seen_cards(result)
            label = f"{photo_size[0]} px photo at {time} s"
            harness.check(f"{label}: one card shows", len(card_list) == 1, str(result["cards"]))
            for card in card_list:
                area = result["area"]
                box = card["box"]
                harness.check(f"{label}: the name is {NAME_PX_RANGE[0]} to {NAME_PX_RANGE[1]} px", NAME_PX_RANGE[0] <= card["nameSize"] <= NAME_PX_RANGE[1], str(card["nameSize"]))
                if card["role"]:
                    harness.check(f"{label}: the role is smaller than the name and not under 24 px", 24 <= card["roleSize"] <= ROLE_PX_MAX and card["roleSize"] < card["nameSize"],
                                  str(card))
                harness.check(f"{label}: the card is inside the content area", box["left"] >= area["left"] - EDGE_PX and box["right"] <= area["right"] + EDGE_PX
                              and box["top"] >= area["top"] - EDGE_PX and box["bottom"] <= area["bottom"] + EDGE_PX, f"{box} {area}")
                harness.check(f"{label}: the card is less than a third of the frame's height", box["bottom"] - box["top"] < result["height"] / 3, str(box))
                for face in used_face_list:
                    head_box = _screen_head_box(face, photo_size, result)
                    harness.check(f"{label}: the card of {card['name']} stays {HEAD_GAP_PX} px off the whole head of {face['id']} (chin, neck and ears)",
                                  _gap_between(box, head_box) >= HEAD_GAP_PX - EDGE_PX, f"gap {_gap_between(box, head_box):.1f} px, card {box}, head {head_box}")
        first_card = _seen_cards(result_list[0])[0]
        harness.check(f"{photo_size[0]} px photo: the first card has the role under the name", first_card["role"] == "Alfred", str(first_card))
        second_card = _seen_cards(result_list[1])[0]
        harness.check(f"{photo_size[0]} px photo: a card without a role has only the name", second_card["role"] is None, str(second_card))
