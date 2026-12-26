"""The prison cell look's web templates (`cell_wall`, `cell_quote`, `cell_farewell`, `cell_night`), read off the drawn pages: no word stands on the wall
before its event, every word stands clear of a face and inside the band a phone leaves, and the camera leaves the cell only at its event. The contract
case and the pill case need no page."""

import subprocess
import tempfile
from functools import lru_cache
from pathlib import Path

from PIL import Image

from support import harness
from support import page_probe

import config
from models.validation_report import ValidationReport
from services import photo_face_service
from services import web_template_contract_service

CELL_TOOL_LIST = ["cell_wall", "cell_quote", "cell_farewell", "cell_night"]
WORD_TOOL_LIST = ["cell_wall", "cell_quote", "cell_farewell"]
LOW_FACE = {"x": 0.3, "y": 0.45, "w": 0.35, "h": 0.4}
HIGH_FACE = {"x": 0.4, "y": 0.12, "w": 0.2, "h": 0.2}
READ_WORDS = "return {state: window.cellState ?? null, shown: D2V.listShownTexts().map((one) => one.id)};"
# where the shown words stand, from side to side
READ_SIDES = (
    "const boxList = [...document.querySelectorAll('.wall-words')].filter((one) => one.style.visibility === 'visible').map((one) => one.getBoundingClientRect());"
    "return {count: boxList.length, left: Math.min(...boxList.map((box) => box.left)), right: Math.max(...boxList.map((box) => box.right)), bottom: Math.max(...boxList.map((box) => box.bottom))};"
)
# how light the whole picture is, from 0 to 255
READ_LIGHT = (
    "const sheet = Object.assign(document.createElement('canvas'), {width: 1080, height: 1920});"
    "const pen = sheet.getContext('2d');"
    "pen.drawImage(document.getElementById('picture'), 0, 0);"
    "const {data} = pen.getImageData(0, 0, 1080, 1920);"
    "let sum = 0;"
    "for (let place = 0; place < data.length; place += 4) { sum += data[place] + data[place + 1] + data[place + 2]; }"
    "return sum / (data.length / 4) / 3;"
)
# how close the two nearest pills lie, in metres; a capsule is 0.05 long
MEASURE_PILLS = (
    "import {layPills} from './renderer_web/kit/cell_kit.mjs';"
    "const list = layPills(11);"
    "console.log(list.length, Math.min(...list.flatMap((a, i) => list.slice(i + 1).map((b) => Math.hypot(a.x - b.x, a.z - b.z)))));"
)


@lru_cache(maxsize=None)
def _write_photo(width: int, height: int) -> str:
    """Give me the path of a plain dark orange picture of this size."""

    path = Path(tempfile.mkdtemp()) / f"photo-{width}x{height}.png"
    Image.new(mode="RGB", size=(width, height), color=(120, 70, 40)).save(path)

    return str(path)


def _event(action: str, *target_list: str, at: float = 0.0) -> dict:
    return {"action": action, "targets": list(target_list), "at": at}


def _make_case(tool: str,
               script: str,
               time: float,
               change: dict | None = None,
               face: dict = LOW_FACE) -> dict:
    """Give me a probe case of the tall frame for one tool, its photo with `face` found on it. The wall's camera leaves at the last animation."""

    photo = _write_photo(1200, 1500)
    data, event_list = {
        "cell_wall": ({"src": photo, "name": "Ada Example", "title": "Home Again", "others": [{"src": photo}]},
                      [(1, _event("open")), (2, _event("name")), (2, _event("title", at=0.4)), (3, _event("leave", at=0.3))]),
        "cell_quote": ({"src": photo, "lines": ["The men in", "prison have", "to be treated", "as human", "beings"], "who": "Ada Example"},
                       [(1, _event("open")), (2, _event("write", "words")), (3, _event("write", "who"))]),
        "cell_farewell": ({"src": photo, "name": "Ada Example", "born": 1931, "died": 2019}, [(1, _event("remember", at=0.3))]),
        "cell_night": ({"days": 3}, [(1, _event("count", at=0.3)), (2, _event("pills"))]),
    }[tool]
    case = page_probe.make_case(tool, {**data, **(change or {})}, event_list, script, time=time, resolution=page_probe.TALL)
    if "src" in data:
        case["timeline"]["data"]["photo_faces"] = [{"src": photo, "faces": [face]}]

    return case


# the last moment at which each tool's words all stand: the wall's before its camera leaves
SPOKEN_AT = {"cell_wall": 6.6, "cell_quote": page_probe.LATE, "cell_farewell": page_probe.LATE}


def test_each_cell_contract_and_its_example_hold_together():
    contract_dict = web_template_contract_service.load_web_template_contracts()
    for tool in CELL_TOOL_LIST:
        contract = contract_dict[tool]
        report = ValidationReport(subject=tool)
        web_template_contract_service.check_scene(template=tool, scene_data=contract.example["data"], events=contract.example["events"], report=report)
        harness.check(f"{tool}: the example passes its own contract", report.ok, str(report.as_dict()))
    for tool in WORD_TOOL_LIST:
        harness.check(f"{tool}: its photos come with the faces found on them", tool in photo_face_service.FACE_READING_TOOLS)


def test_no_word_stands_on_the_wall_before_its_event_and_all_stand_after_it():
    count_dict = {"cell_wall": 2, "cell_quote": 6, "cell_farewell": 2}
    found_list = page_probe.probe([_make_case(tool, READ_WORDS, time) for tool in WORD_TOOL_LIST for time in (0.1, SPOKEN_AT[tool])])
    for number, tool in enumerate(WORD_TOOL_LIST):
        start, end = found_list[2 * number], found_list[2 * number + 1]
        harness.check(f"{tool}: no word stands at the start", start["shown"] == [], str(start["shown"]))
        harness.check(f"{tool}: {count_dict[tool]} words stand at the end", len(end["shown"]) == count_dict[tool], str(end["shown"]))


def test_the_words_stand_under_the_face_and_inside_the_phone_band_defect():
    # Defect: the build refused a quotation of thirteen letters a line, since it stood three pixels inside the band a phone cuts off each side.
    # Fix: a line of words may take a little less of the wall, so it stays clear of the band also when the camera has come closest.
    found_list = page_probe.probe([_make_case(tool, script, SPOKEN_AT[tool]) for tool in WORD_TOOL_LIST for script in (READ_WORDS, READ_SIDES)])
    for number, tool in enumerate(WORD_TOOL_LIST):
        cell, sides = found_list[2 * number]["state"], found_list[2 * number + 1]
        harness.check(f"{tool}: a face that stands low ends above the words", cell["faceBoxes"] and all(face["bottom"] <= cell["wordTop"] for face in cell["faceBoxes"]), str(cell))
        harness.check(f"{tool}: the words stand 120 px in from both sides", sides["count"] > 0 and sides["left"] >= 120 and sides["right"] <= 960, str(sides))
        harness.check(f"{tool}: the words end above the player's buttons", sides["bottom"] <= 1505, str(sides))


def test_the_camera_starts_on_the_face_and_leaves_the_cell_only_at_its_event():
    [first, before, after] = page_probe.probe([_make_case("cell_wall", READ_WORDS, time) for time in (0.0, 6.6, page_probe.SCENE_SECONDS)])
    harness.check("the first picture is close on the face", first["state"]["near"] == 1, str(first["state"]))
    harness.check("the camera is still in the cell before `leave`", before["state"]["away"] == 0, str(before["state"]))
    harness.check("the camera is on its way out after it", after["state"]["away"] > 0.5, str(after["state"]))
    harness.check("no word is left to be read from outside", after["shown"] == [], str(after["shown"]))


def test_the_head_stays_in_the_frame_while_the_camera_goes_back_defect():
    # Defect: on the way from the face to the wall the camera went down faster than the picture grew small, so the frame cut the top of the head for a second.
    # Fix: the face goes in a straight line from its first place in the frame to its last one.
    time_list = [round(0.2 * step, 1) for step in range(16)]
    found_list = page_probe.probe([_make_case(tool, READ_WORDS, time, face=HIGH_FACE) for tool in WORD_TOOL_LIST for time in time_list])
    for number, tool in enumerate(WORD_TOOL_LIST):
        state_list = [found["state"] for found in found_list[number * len(time_list):(number + 1) * len(time_list)]]
        moving_list = [state for state in state_list if 0 < state["near"] < 1]
        # hair stands above the found face by about a quarter of its height
        top_list = [round(state["faceBoxes"][0]["top"] - 0.25 * (state["faceBoxes"][0]["bottom"] - state["faceBoxes"][0]["top"])) for state in state_list]
        harness.check(f"{tool}: the camera is seen on its way", len(moving_list) >= 3, str([state["near"] for state in state_list]))
        harness.check(f"{tool}: the whole head stays in the frame", min(top_list) >= 0, str(top_list))


def test_the_sun_comes_into_the_cell_at_the_morning_event():
    night_case_list = [page_probe.make_case("cell_night", {"days": 3}, [(1, _event("count", at=0.3)), (3, _event("morning"))], script, time=time, resolution=page_probe.TALL)
                       for script, time in ((READ_WORDS, 5.9), (READ_LIGHT, 5.9), (READ_WORDS, page_probe.LATE), (READ_LIGHT, page_probe.LATE))]
    [before, dim, after, bright] = page_probe.probe(night_case_list)
    harness.check("no sun is in the cell before the morning", before["state"]["light"] == 0, str(before["state"]))
    harness.check("the full sun is in the cell after it", after["state"]["light"] == 1 and after["state"]["sky"] == 1, str(after["state"]))
    harness.check("the drawn picture is plainly lighter then", bright > dim + 25, f"{dim} {bright}")


def test_the_pills_come_at_their_event_and_lie_apart_defect():
    # Defect: pills were thrown on the blanket without a look at each other, so some lay inside one another.
    # Fix: a pill takes a place only where every other one is further away than a pill is long.
    [before, after] = page_probe.probe([_make_case("cell_night", READ_WORDS, time) for time in (2.9, page_probe.LATE)])
    harness.check("no pill lies there before its word", before["state"]["pills"] == 0, str(before["state"]))
    harness.check("they lie there after it", after["state"]["pills"] == 1, str(after["state"]))
    run = subprocess.run(["node", "--input-type=module", "-e", MEASURE_PILLS], capture_output=True, text=True, timeout=60, cwd=str(config.PLAYBOOK_ROOT), check=False)
    harness.check("the pills can be measured", run.returncode == 0, run.stderr[-400:])
    count, nearest = run.stdout.split()
    harness.check("eleven pills are laid", int(count) == 11, count)
    harness.check("the two nearest lie further apart than a pill is long", float(nearest) > 0.055, nearest)
