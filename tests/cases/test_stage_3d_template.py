"""The 3D stage (`stage_3d`), read off the drawn page: a model file stands on the stage at the size it is given, the viewer goes close to the part it is
told, a cut opens the thing it names alone, and a name stands beside its part inside what a phone shows."""

import struct
import subprocess
import tempfile
from pathlib import Path

from support import harness
from support import page_probe

import config
from models.validation_report import ValidationReport
from schemas.visual_spec import SpecEvent
from services import web_template_contract_service

TOOL = "stage_3d"
DATA = {"objects": [{"id": "shell", "shape": "ball", "size": 100, "material": "stone", "colour": "#2040ff"}, {"id": "core", "shape": "ball", "size": 40, "material": "glow", "colour": "#ff2020"}],
        "parts": [{"id": "top", "of": "shell", "text": "The shell", "at": [0, 1, 0]}, {"id": "side", "of": "shell", "text": "Its side", "at": [1, 0, 0]}], "stands": False}
READ_STAGE = "return window.stageState;"
# the red and the blue of the picture's middle
READ_MIDDLE = """const canvas = document.getElementById("picture"), copy = new OffscreenCanvas(canvas.width, canvas.height), pen = copy.getContext("2d");
                 pen.drawImage(canvas, 0, 0); const [red, green, blue] = pen.getImageData(canvas.width / 2, Math.round(canvas.height * 0.455), 1, 1).data; return {red, green, blue};"""
READ_NAME = """const box = document.querySelector(".name").getBoundingClientRect(); return {left: box.left, right: box.right, top: box.top, bottom: box.bottom, seen: getComputedStyle(document.querySelector(".name")).visibility};"""
PHONE_SIDE = 120


def _event(animation: int, action: str, *target_list: str, **field_dict: object) -> tuple[int, dict]:
    return animation, {"action": action, "targets": list(target_list), **field_dict}


def _read(event_list: list[tuple[int, dict]], *time_list: float, script: str = READ_STAGE, data: dict | None = None, resolution: tuple[int, int] = page_probe.TALL) -> list[dict]:
    """Give me what the page says at each second. A scene whose first sentence shows nothing is refused, so the shell turns a little there."""

    shown_list = event_list if any(animation == 1 for animation, _ in event_list) else [_event(1, "turn", "shell", degrees=1), *event_list]
    case_list = [page_probe.make_case(TOOL, data or DATA, shown_list, script, time=time, resolution=resolution) for time in time_list]

    return page_probe.probe(case_list)


def _find_box(state: dict, thing_id: str) -> dict:
    return next(box for box in state["thingBoxList"] if box["id"] == thing_id)


def _write_wedge(folder: str) -> Path:
    """A model file of four triangles, three times as wide as it is high."""

    corner_list = [(0, 0, 0), (30, 0, 0), (0, 10, 0), (0, 0, 10)]
    face_list = [(0, 2, 1), (0, 1, 3), (0, 3, 2), (1, 2, 3)]
    body = b"".join(struct.pack("<12fH", 0, 0, 0, *(number for corner in face for number in corner_list[corner]), 0) for face in face_list)
    path = Path(folder) / "wedge.stl"
    path.write_bytes(b"\0" * 80 + struct.pack("<I", len(face_list)) + body)

    return path


def test_the_contract_holds_and_the_program_knows_the_tool():
    contract = web_template_contract_service.load_web_template_contracts()[TOOL]
    report = ValidationReport(subject=TOOL)
    web_template_contract_service.check_scene(template=TOOL, scene_data=contract.example["data"], events=contract.example["events"], report=report)
    harness.check("the example passes its own contract", report.ok, str(report.as_dict()))
    render = config.settings.render
    harness.check("it is offered in a tall and in a wide video, with no headline",
                  TOOL in render.tall_templates and TOOL not in render.tall_only_templates and TOOL in render.no_headline_templates)
    for action, spec in contract.actions.items():
        missing_list = [name for name in spec.get("event_fields", {}) if name not in SpecEvent.model_fields]
        harness.check(f"{action}: the program keeps every field of the action", not missing_list, str(missing_list))


def test_the_whole_stage_fills_the_width_of_a_phones_picture():
    [state] = _read([], page_probe.LATE)
    box = _find_box(state, "shell")
    harness.check("the largest thing takes most of the width and is not cut", 850 < box["right"] - box["left"] < 1400, str(box))


def test_the_viewer_goes_close_to_the_part_it_is_told():
    before, after = _read([_event(2, "look", "side", near=4), _event(3, "name", "side")], 2.5, page_probe.LATE)
    grown = (_find_box(after, "shell")["right"] - _find_box(after, "shell")["left"]) / (_find_box(before, "shell")["right"] - _find_box(before, "shell")["left"])
    [name] = after["nameList"]
    harness.check("the thing is about four times as large", 3 < grown < 6, f"{grown:.2f}")
    harness.check("the part stands in the middle of the picture", abs(name["x"] - 540) < 5 and abs(name["y"] - 1920 * 0.455) < 5, str(name))


def test_a_cut_opens_the_thing_it_names_alone():
    [closed] = _read([], page_probe.LATE, script=READ_MIDDLE)
    [opened] = _read([_event(2, "cut", "shell")], page_probe.LATE, script=READ_MIDDLE)
    harness.check("before the cut one sees the blue shell", closed["blue"] > closed["red"], str(closed))
    harness.check("after it the red core, which stays whole", opened["red"] > opened["blue"] + 40, str(opened))


def test_a_name_stands_inside_a_phones_picture():
    early, late = _read([_event(2, "name", "top")], 2.9, page_probe.LATE, script=READ_NAME)
    harness.check("it comes at its word", early["seen"] == "hidden" and late["seen"] == "visible", f"{early['seen']} {late['seen']}")
    harness.check("no part of it is cut off by a phone", late["left"] >= PHONE_SIDE and late["right"] <= 1080 - PHONE_SIDE and late["top"] >= 240, str(late))


def test_a_date_stands_in_the_corner_from_its_word_to_the_end():
    read_tag = """const tag = document.querySelector(".place-tag"); if (!tag) { return {shown: false, count: 0}; }
                  const box = tag.getBoundingClientRect(); return {shown: getComputedStyle(tag).display !== "none", count: document.querySelectorAll(".place-tag").length,
                  text: tag.textContent, left: box.left, top: box.top, listed: D2V.listShownTexts().length};"""
    data = {**DATA, "when": "June 2026"}
    early, late = _read([_event(2, "when")], 1.0, page_probe.LATE, script=read_tag, data=data)
    harness.check("it is not there before its word", not early["shown"], str(early))
    harness.check("then it stands in the photo tools' corner", late["shown"] and late["text"] == "June 2026" and (late["left"], late["top"]) == (120, 120), str(late))
    harness.check("the check of a scene's words reads it", late["listed"] == 1, str(late))
    [close] = _read([_event(1, "when"), _event(2, "look", "side", near=4)], page_probe.LATE, script=read_tag, data=data)
    harness.check("it stays when the viewer goes close", close["shown"], str(close))
    [without] = _read([], page_probe.LATE, script=read_tag)
    harness.check("a stage with no date has no tag", without["count"] == 0, str(without))


def test_a_machine_with_no_graphics_card_draws_fewer_pictures_a_frame_defect():
    # Defect: a frame was the mean of 14 pictures on every machine. Where the processor draws, a scene of 22 seconds ran past its limit of 20
    # minutes, and the video was refused. Fix: 6 pictures there, which look the same but for the softness of a shadow's edge.
    script = f"""import {{choosePictureCount}} from "{config.PLAYBOOK_ROOT.as_uri()}/renderer_web/kit/stage_kit.mjs";
                 const nameList = ["ANGLE (Google, Vulkan 1.3.0 (SwiftShader Device (Subzero)), SwiftShader driver)", "ANGLE (Apple, ANGLE Metal Renderer: Apple M1 Pro)"];
                 console.log(JSON.stringify([...nameList.map((drawerName) => choosePictureCount({{isQuick: false, drawerName}})), choosePictureCount({{isQuick: true, drawerName: nameList[0]}})]));"""
    answer = subprocess.run(["node", "--input-type=module", "-e", script], capture_output=True, text=True, check=False, cwd=config.PLAYBOOK_ROOT)
    harness.check("6 in software, 14 on a graphics card, 2 in a quick view", answer.stdout.strip() == "[6,14,2]", answer.stdout + answer.stderr[-400:])


def test_a_model_file_stands_there_at_its_size():
    with tempfile.TemporaryDirectory() as folder:
        data = {"objects": [{"id": "wedge", "src": str(_write_wedge(folder=folder)), "size": 60}], "parts": []}
        [state] = _read([_event(1, "look", "wedge", side=0, up=0)], page_probe.LATE, data=data)
    box = _find_box(state, "wedge")
    share = (box["right"] - box["left"]) / (box["bottom"] - box["top"])
    harness.check("it is about three times as wide as high, as in its file", 2.3 < share < 3.7, f"{share:.2f} {box}")


def test_a_thing_that_is_not_on_the_stage_is_refused_by_name():
    for data, event, wanted in ((DATA, _event(1, "turn", "moon"), "moon"), ({"objects": [{"id": "empty", "size": 10}]}, _event(1, "turn", "empty"), "empty")):
        case = page_probe.make_case(TOOL, data, [event], READ_STAGE, resolution=page_probe.TALL) if wanted == "empty" else None
        if case is None:
            report = ValidationReport(subject=TOOL)
            web_template_contract_service.check_scene(template=TOOL, scene_data=data, events=[{"animation": 1, **event[1]}], report=report)
            harness.check("an unknown thing is refused before anything is drawn", not report.ok and wanted in str(report.as_dict()), str(report.as_dict())[:300])
            continue
        [result] = page_probe.probe_results([case])
        harness.check("a thing with neither a file nor a shape is refused", wanted in result.get("error", "") and "shapes" in result.get("error", ""), str(result)[:300])
