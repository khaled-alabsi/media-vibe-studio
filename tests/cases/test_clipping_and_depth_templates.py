"""The `clipping_photo` and `depth_photo` web templates, two techniques for one photo held while the voice keeps talking: each contract
and example hold together, every tool list knows them, and a scene of each compiles with its photos as files. On the page the clipping
lies clear of the face and above the subtitles while the photo dims, and slides off afterwards; the depth photo pushes its background back
and brings the person forward, never drawing the person over 1.25 screen pixels per photo pixel."""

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
from services import photo_cutout_service
from services import timeline_compile_service
from services import tool_index_service
from services import web_template_contract_service

TEMPLATE_LIST = ["clipping_photo", "depth_photo"]
MAX_PIXEL_SIZE = 1.25                                         # the most screen pixels one photo pixel is drawn over in these scenes
SCALE_TOLERANCE = 0.002                                      # a drawn scale may pass the limit by this much (rounding)
SUBTITLE_TOP_SHARE = 0.885                                    # the burned-in subtitles start this far down the tall frame
EDGE_PX = 2                                                   # two boxes may touch by this much (anti-aliasing)
FACE = {"x": 0.3, "y": 0.1, "w": 0.4, "h": 0.35}
DATA_BY_TEMPLATE = {
    "clipping_photo": {"src": "resource:photo.png", "face": FACE, "paper": "The Daily Example", "year": 1971, "quote": "a newcomer nobody had heard of"},
    "depth_photo": {"src": "resource:photo.png", "cutout": {"src": "resource:cutout.png"}, "face": FACE},
}
EVENTS_BY_TEMPLATE = {"clipping_photo": ["clip_in", "clip_out"], "depth_photo": ["pop", "settle"]}
ACTIONS_BY_TEMPLATE = {"clipping_photo": ["clip_in", "clip_out"], "depth_photo": ["continued", "pop", "settle"]}
CONTINUED_WORDS = "To be continued in part 2"
READ_SCRIPT_BY_TEMPLATE = {"clipping_photo": "return window.clippingState;", "depth_photo": "return window.depthState;"}


@lru_cache(maxsize=None)
def _write_pictures(width: int,
                    height: int) -> Path:
    """Give me a folder that holds `photo.png`, a picture of `width` by `height` pixels, and `cutout.png`, its see-through cut-out."""

    folder = Path(tempfile.mkdtemp())
    Image.new(mode="RGB", size=(width, height), color=(120, 90, 160)).save(folder / "photo.png")
    Image.new(mode="RGBA", size=(width, height), color=(200, 150, 120, 255)).save(folder / "cutout.png")

    return folder


def _read_pages(template: str,
                photo_size: tuple[int, int],
                time_list: list[float],
                face: dict | None = None,
                resolution: tuple[int, int] = page_probe.TALL) -> list[dict | None]:
    """Compile a scene of `template` over a photo of `photo_size`, its two actions on two 4 second animations, open the page, seek to each
    of `time_list` and give me the page's state at each; `face` replaces the data's face box."""

    animation_list = [{"index": 1, "start": 0.0, "end": 4.0}, {"index": 2, "start": 4.0, "end": 8.0}]
    data = {**DATA_BY_TEMPLATE[template], **({"face": face} if face else {})}
    spec = {"template": template, "header": "Photo", "web_data": data,
            "animations": [{"animation": number, "events": [{"action": action, "targets": []}]}
                           for number, action in enumerate(EVENTS_BY_TEMPLATE[template], start=1)]}
    plan = ScenePlanRequest(template=template, cast_dict={}, on_screen_dict={}, resource_dir=_write_pictures(*photo_size))
    timeline, report = timeline_compile_service.compile_timeline(VisualSpec.model_validate(spec),
                                                                 {"slug": "s01-photo", "duration": 8.6, "animations": animation_list},
                                                                 resolution, 15, plan)
    harness.check(f"the {template} scene over a {photo_size[0]} x {photo_size[1]} photo compiles", report.ok,
                  str([finding.as_dict() for finding in report.findings]))
    placed = page_probe.event_timing.place_event_starts(timeline=timeline)
    page_probe.theme.apply_style(page_probe.STYLE_NAME)
    look = dict(page_probe.theme.STYLES[page_probe.STYLE_NAME])
    look["NAME"] = page_probe.STYLE_NAME
    look["HEADER"] = page_probe.theme.find_header_colour()

    return page_probe.probe([{"templatesDir": str(page_probe.PAGES), "timeline": placed, "style": look, "seek": time,
                              "expression": f"async () => {{{READ_SCRIPT_BY_TEMPLATE[template]}}}"} for time in time_list])


def _check_no_edge_shows(name: str,
                         part: dict,
                         photo: dict) -> None:
    """Check that the photo covers its part of the frame, so none of the photo's edges shows inside it."""

    is_covered = (photo["left"] <= part["left"] + EDGE_PX and photo["top"] <= part["top"] + EDGE_PX
                  and photo["left"] + photo["width"] >= part["left"] + part["width"] - EDGE_PX
                  and photo["top"] + photo["height"] >= part["top"] + part["height"] - EDGE_PX)
    harness.check(f"{name}: the photo covers its part of the frame", is_covered, f"part {part}, photo {photo}")


def test_each_contract_and_example_hold_together_and_every_tool_list_knows_them():
    contract_by_template = web_template_contract_service.load_web_template_contracts()
    use_case_list = tool_index_service.load_use_cases()
    index_text = tool_index_service.TOOL_INDEX_FILE.read_text(encoding="utf-8")
    for template in TEMPLATE_LIST:
        contract = contract_by_template[template]
        report = ValidationReport(subject=template)
        web_template_contract_service.check_scene(template=template, scene_data=contract.example["data"], events=contract.example["events"], report=report)
        harness.check(f"{template}: the example passes the contract", report.ok, str([finding.as_dict() for finding in report.findings]))
        harness.check(f"{template}: the actions are {ACTIONS_BY_TEMPLATE[template]}", sorted(contract.actions) == ACTIONS_BY_TEMPLATE[template],
                      str(sorted(contract.actions)))
        page_text = (config.PLAYBOOK_ROOT / "renderer_web" / "templates" / f"{template}.html").read_text(encoding="utf-8")
        harness.check(f"{template}: the page has a branch for each action", all(f'"{action}"' in page_text for action in contract.actions))
        harness.check(f"{template}: it is the home of one use case", template not in tool_index_service.find_tools_without_home(use_case_list))
        harness.check(f"{template}: it is offered in a tall video", template in config.settings.render.tall_templates)
        harness.check(f"{template}: the tool index names it", f"- `{template}`:" in index_text)
    harness.check("no tool has two homes", tool_index_service.find_tools_with_two_homes(use_case_list) == [])


def test_the_clipping_lies_clear_of_the_face_and_the_subtitles_then_slides_away():
    # the second face fills the frame from top to bottom: the photo must glide up and grow smaller to leave the clipping room
    for face in (FACE, {"x": 0.15, "y": 0.04, "w": 0.7, "h": 0.74}):
        lying, gone = _read_pages(template="clipping_photo", photo_size=(1300, 1700), time_list=[3.0, 7.5], face=face)
        harness.check(f"face {face}: the clipping lies on the dimmed photo", lying["lying"] == 1, str(lying))
        clipping = lying["clippingBox"]
        face_box = lying["faceBox"]
        is_apart = (clipping["top"] + clipping["height"] <= face_box["top"] + EDGE_PX or face_box["top"] + face_box["height"] <= clipping["top"] + EDGE_PX)
        harness.check(f"face {face}: the clipping covers no part of the face", is_apart, f"clipping {clipping}, face {face_box}")
        harness.check(f"face {face}: the face stays inside the frame", face_box["top"] >= 0, str(face_box))
        harness.check(f"face {face}: the clipping ends above the subtitles",
                      clipping["top"] + clipping["height"] <= SUBTITLE_TOP_SHARE * lying["frame"]["height"], str(clipping))
        harness.check(f"face {face}: after clip_out the clipping is gone and the photo is back in full light", gone["lying"] == 0, str(gone))
        for name, state in (("lying", lying), ("gone", gone)):
            harness.check(f"face {face}: {name}, the photo is drawn at most 1.25 screen pixels per photo pixel",
                          state["scaleNow"] <= state["maxPixelSize"] + SCALE_TOLERANCE, str(state["scaleNow"]))


def test_the_clipping_stands_beside_the_photo_never_on_it_defect():
    # Defect: where the face left room, the clipping was laid on the photo, a picture on a picture, which rule 4 of the constitution forbids.
    # Fix: the photo always draws back to a print with a paper edge, and the clipping stands under it, in a wide frame at its side.
    for resolution in (page_probe.TALL, page_probe.WIDE):
        for face in (FACE, {"x": 0.7, "y": 0.6, "w": 0.28, "h": 0.35}, {"x": 0.15, "y": 0.04, "w": 0.7, "h": 0.74}):
            lying = _read_pages(template="clipping_photo", photo_size=(1600, 1700), time_list=[3.0], face=face, resolution=resolution)[0]
            paper, photo = lying["clippingBox"], lying["shownPart"]
            is_apart = (paper["top"] >= photo["top"] + photo["height"] - EDGE_PX or paper["left"] >= photo["left"] + photo["width"] - EDGE_PX)
            harness.check(f"{resolution}, face at {face['x']}: the clipping lies on no part of the photo", is_apart, f"clipping {paper}, photo {photo}")
            harness.check(f"{resolution}, face at {face['x']}: the photo stays large, at least a quarter of the frame",
                          photo["width"] * photo["height"] >= 0.25 * resolution[0] * resolution[1], str(photo))


def test_the_depth_photo_brings_the_person_forward_and_pushes_the_background_back():
    for photo_size in ((2400, 3000), (500, 400)):
        flat, deep = _read_pages(template="depth_photo", photo_size=photo_size, time_list=[0.0, 3.8])
        _check_no_edge_shows(name=f"depth_photo {photo_size}", part=deep["part"], photo=deep["backLayer"])
        harness.check(f"{photo_size}: before pop the photo is flat", flat["depth"] == 0 and abs(flat["personScale"] - flat["backScale"]) < 1e-6, str(flat))
        harness.check(f"{photo_size}: after pop the person is larger than the background", deep["depth"] == 1 and deep["personScale"] > deep["backScale"],
                      str(deep))
        harness.check(f"{photo_size}: the person is drawn at most 1.25 screen pixels per photo pixel",
                      deep["personScale"] <= MAX_PIXEL_SIZE + SCALE_TOLERANCE, str(deep["personScale"]))


def test_the_words_that_the_story_goes_on_come_on_at_their_action_and_stay_clear_of_the_head_defect():
    # Defect: a part of a longer story could not show on its closing picture that it goes on. Fix: `continued` shows the words at its
    # action, until the end, at the bottom, or at the top when the head reaches down to them.
    animation_list = [{"index": 1, "start": 0.0, "end": 4.0}, {"index": 2, "start": 4.0, "end": 8.0}]
    for face in (FACE, {"x": 0.3, "y": 0.55, "w": 0.4, "h": 0.4}):
        data = {**DATA_BY_TEMPLATE["depth_photo"], "face": face, "continued": CONTINUED_WORDS}
        spec = {"template": "depth_photo", "header": "Photo", "web_data": data,
                "animations": [{"animation": 1, "events": [{"action": "pop", "targets": []}]},
                               {"animation": 2, "events": [{"action": "continued", "targets": []}]}]}
        plan = ScenePlanRequest(template="depth_photo", cast_dict={}, on_screen_dict={}, resource_dir=_write_pictures(2400, 3000))
        timeline, report = timeline_compile_service.compile_timeline(VisualSpec.model_validate(spec),
                                                                     {"slug": "s01-photo", "duration": 8.6, "animations": animation_list},
                                                                     page_probe.TALL, 15, plan)
        harness.check("the scene with the words compiles", report.ok, str([finding.as_dict() for finding in report.findings]))
        placed = page_probe.event_timing.place_event_starts(timeline=timeline)
        page_probe.theme.apply_style(page_probe.STYLE_NAME)
        look = {**page_probe.theme.STYLES[page_probe.STYLE_NAME], "NAME": page_probe.STYLE_NAME, "HEADER": page_probe.theme.find_header_colour()}
        read_script = ("async () => { const label = document.getElementById('continued'); const box = label.getBoundingClientRect();"
                       " return {shown: D2V.listShownTexts().map((one) => one.text), top: box.top, bottom: box.bottom, head: window.depthState.head}; }")
        before, after = page_probe.probe([{"templatesDir": str(page_probe.PAGES), "timeline": placed, "style": look, "seek": time,
                                           "expression": read_script} for time in (2.0, 8.3)])
        harness.check(f"face at {face['y']}: the words are not there before their action", CONTINUED_WORDS not in before["shown"], str(before))
        harness.check(f"face at {face['y']}: the words stand there at the end", CONTINUED_WORDS in after["shown"], str(after))
        harness.check(f"face at {face['y']}: they stay inside the safe frame", after["top"] >= 240 and after["bottom"] <= 1500, str(after))
        is_apart = after["bottom"] <= after["head"]["top"] + EDGE_PX or after["top"] >= after["head"]["bottom"] - EDGE_PX
        harness.check(f"face at {face['y']}: they cover no part of the head", is_apart, str(after))


def test_a_photo_nobody_can_be_cut_out_of_stays_flat_with_a_line_that_says_so_defect():
    # Defect: after a new photo was chosen the example's cut-out was stretched over it, so a stranger stood in the picture.
    # Fix: a cut-out of another shape gives way to the photo's own (`test_person_cutout`); with none, the photo stays flat and a line says why.
    folder = _write_pictures(2400, 3001)
    Image.new(mode="RGBA", size=(1600, 900), color=(200, 150, 120, 255)).save(folder / "cutout.png")
    finder_before = photo_cutout_service._find_person_cutout
    photo_cutout_service._find_person_cutout = lambda photo: None
    try:
        state = _read_pages(template="depth_photo", photo_size=(2400, 3001), time_list=[3.8])[0]
    finally:
        photo_cutout_service._find_person_cutout = finder_before
    harness.check("the photo stays flat", state["depth"] == 0, str(state))
    harness.check("a line says why", len(state["noteList"]) == 1 and "could not be cut out" in state["noteList"][0], str(state["noteList"]))


def test_a_photo_covers_the_frame_and_a_small_one_stands_in_a_paper_frame_with_a_line_that_says_so_defect():
    # Defect: a photo smaller than the frame left black bands beside it (depth_photo), a face near the photo's side or a large face left up
    # to half of the frame black (clipping_photo), and nothing said why.
    # Fix: the photo covers the whole frame; one that would be enlarged more than twice stands whole in a paper frame, and a line says so.
    face_list = [FACE, {"x": 0.7, "y": 0.6, "w": 0.28, "h": 0.35}, {"x": 0.15, "y": 0.04, "w": 0.7, "h": 0.74}]
    for resolution in (page_probe.TALL, page_probe.WIDE):
        for face in face_list:
            name = f"{resolution[0]} x {resolution[1]}, face at {face['x']}, {face['y']}"
            start, lying = _read_pages(template="clipping_photo", photo_size=(1600, 1700), time_list=[0.0, 3.0], face=face, resolution=resolution)
            whole = {"left": 0, "top": 0, "width": resolution[0], "height": resolution[1]}
            _check_no_edge_shows(name=f"clipping_photo at the start, {name}", part=whole, photo=start["photo"])
            _check_no_edge_shows(name=f"clipping_photo with the clipping, {name}", part=lying["shownPart"], photo=lying["photo"])
            harness.check(f"clipping_photo, {name}: with the clipping the photo covers the frame, or all of it stands in a paper frame",
                          lying["isPrint"] or lying["shownPart"]["width"] == resolution[0], str(lying["shownPart"]))
            harness.check(f"{name}: a photo large enough is told nothing", start["noteList"] == [], str(start["noteList"]))
        for template in TEMPLATE_LIST:
            small = _read_pages(template=template, photo_size=(500, 400), time_list=[0.0], resolution=resolution)[0]
            part = small["part"] if template == "depth_photo" else small["shownPart"]
            harness.check(f"{template}, {resolution}: a small photo stands inside the frame", 0 < part["left"] and part["left"] + part["width"] < resolution[0], str(part))
            harness.check(f"{template}, {resolution}: a line says so with the photo's size and the size it takes",
                          len(small["noteList"]) == 1 and "500 x 400" in small["noteList"][0] and "at least" in small["noteList"][0], str(small["noteList"]))
