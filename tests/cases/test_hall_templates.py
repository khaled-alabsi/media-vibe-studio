"""The open hall look's web templates (`hall_doors`, `hall_quote`, `hall_farewell`), read off the drawn pages: no word stands before its event, the words
stand clear of the face and inside the band a phone leaves, the camera starts on the face and keeps the head whole, and a print keeps the photo's own
tones. The contract case needs no page."""

import tempfile
from functools import lru_cache
from pathlib import Path

from PIL import Image

from support import harness
from support import page_probe

from models.validation_report import ValidationReport
from services import photo_face_service
from services import web_template_contract_service

HALL_TOOL_LIST = ["hall_doors", "hall_quote", "hall_farewell"]
LOW_FACE = {"x": 0.3, "y": 0.45, "w": 0.35, "h": 0.4}
HIGH_FACE = {"x": 0.4, "y": 0.12, "w": 0.2, "h": 0.2}
PHOTO_COLOUR = (90, 90, 90)
WORD_COUNT_DICT = {"hall_doors": 1, "hall_quote": 4, "hall_farewell": 2}
READ_STATE = "return {state: window.hallState ?? null, shown: D2V.listShownTexts().map((one) => one.id)};"
# where the shown words stand
READ_SIDES = (
    "const boxList = [...document.querySelectorAll('.hall-words')].filter((one) => one.style.visibility === 'visible').map((one) => one.getBoundingClientRect());"
    "return {count: boxList.length, left: Math.min(...boxList.map((box) => box.left)), right: Math.max(...boxList.map((box) => box.right)),"
    " top: Math.min(...boxList.map((box) => box.top)), bottom: Math.max(...boxList.map((box) => box.bottom))};"
)
# the mean tone of the photo at the middle of the found face, from 0 to 255
READ_FACE_TONE = (
    "const [face] = window.hallState.faceBoxes, sheet = Object.assign(document.createElement('canvas'), {width: 1080, height: 1920}), pen = sheet.getContext('2d');"
    "pen.drawImage(document.getElementById('picture'), 0, 0);"
    "const {data} = pen.getImageData(Math.round((face.left + face.right) / 2) - 4, Math.round((face.top + face.bottom) / 2) - 4, 8, 8);"
    "return data.filter((_, place) => place % 4 !== 3).reduce((sum, one) => sum + one, 0) / (64 * 3);"
)


@lru_cache(maxsize=None)
def _write_photo() -> str:
    """Give me the path of a plain dark grey portrait."""

    path = Path(tempfile.mkdtemp()) / "photo.png"
    Image.new(mode="RGB", size=(1200, 1500), color=PHOTO_COLOUR).save(path)

    return str(path)


def _event(action: str, at: float = 0.0) -> dict:
    return {"action": action, "targets": [], "at": at}


def _make_case(tool: str,
               script: str,
               time: float,
               face: dict = LOW_FACE) -> dict:
    """Give me a probe case of the tall frame for one tool, its photo with `face` found on it."""

    photo = _write_photo()
    data, event_list = {
        "hall_doors": ({"src": photo, "name": "Ada Example"}, [(1, _event("name", at=0.1)), (1, _event("open", at=0.4)), (2, _event("doors", at=0.6))]),
        "hall_quote": ({"src": photo, "lines": ["If I had", "anything to", "offer, I would", "have to do so"]}, [(1, _event("open", at=0.2)), (2, _event("write"))]),
        "hall_farewell": ({"src": photo, "name": "Ada Example", "born": 1931, "died": 2019}, [(1, _event("remember", at=0.2))]),
    }[tool]
    case = page_probe.make_case(tool, data, event_list, script, time=time, resolution=page_probe.TALL)
    case["timeline"]["data"]["photo_faces"] = [{"src": photo, "faces": [face]}]

    return case


def test_each_hall_contract_and_its_example_hold_together():
    contract_dict = web_template_contract_service.load_web_template_contracts()
    for tool in HALL_TOOL_LIST:
        contract = contract_dict[tool]
        report = ValidationReport(subject=tool)
        web_template_contract_service.check_scene(template=tool, scene_data=contract.example["data"], events=contract.example["events"], report=report)
        harness.check(f"{tool}: the example passes its own contract", report.ok, str(report.as_dict()))
        harness.check(f"{tool}: its photos come with the faces found on them", tool in photo_face_service.FACE_READING_TOOLS)


def test_no_word_stands_in_the_hall_before_its_event_and_all_stand_after_it():
    found_list = page_probe.probe([_make_case(tool, READ_STATE, time) for tool in HALL_TOOL_LIST for time in (0.1, page_probe.LATE)])
    for number, tool in enumerate(HALL_TOOL_LIST):
        start, end = found_list[2 * number], found_list[2 * number + 1]
        harness.check(f"{tool}: no word stands at the start", start["shown"] == [], str(start["shown"]))
        harness.check(f"{tool}: its words stand at the end", len(end["shown"]) == WORD_COUNT_DICT[tool], str(end["shown"]))


def test_the_hall_words_stand_clear_of_the_face_and_inside_the_phone_band():
    found_list = page_probe.probe([_make_case(tool, script, page_probe.LATE) for tool in HALL_TOOL_LIST for script in (READ_STATE, READ_SIDES)])
    for number, tool in enumerate(HALL_TOOL_LIST):
        [face], sides = found_list[2 * number]["state"]["faceBoxes"], found_list[2 * number + 1]
        harness.check(f"{tool}: the words stand over or under the face", sides["bottom"] <= face["top"] or sides["top"] >= face["bottom"], f"{face} {sides}")
        harness.check(f"{tool}: the words stand 120 px in from both sides", sides["count"] > 0 and sides["left"] >= 120 and sides["right"] <= 960, str(sides))
        harness.check(f"{tool}: the words stand under the player's top bar and over its buttons", sides["top"] >= 240 and sides["bottom"] <= 1505, str(sides))


def test_the_head_stays_in_the_frame_while_the_camera_goes_back_from_it():
    time_list = [round(0.25 * step, 2) for step in range(20)]
    found_list = page_probe.probe([_make_case(tool, READ_STATE, time, face=HIGH_FACE) for tool in HALL_TOOL_LIST for time in time_list])
    for number, tool in enumerate(HALL_TOOL_LIST):
        state_list = [found["state"] for found in found_list[number * len(time_list):(number + 1) * len(time_list)]]
        harness.check(f"{tool}: the first picture is close on the face", state_list[0]["near"] == 1, str(state_list[0]))
        harness.check(f"{tool}: the camera is seen on its way", len([state for state in state_list if 0 < state["near"] < 1]) >= 3, str([state["near"] for state in state_list]))
        # hair stands above the found face by about a quarter of its height
        top_list = [round(state["faceBoxes"][0]["top"] - 0.25 * (state["faceBoxes"][0]["bottom"] - state["faceBoxes"][0]["top"])) for state in state_list]
        harness.check(f"{tool}: the whole head stays in the frame", min(top_list) >= 0, str(top_list))


def test_a_print_keeps_the_tone_of_the_photo_defect():
    # Defect: the sun and the hall's lamp shone on the print, so a dark face came out far lighter than on the photo, in the farewell nearly white.
    # Fix: no light of the scene falls on the print; it shows the photo's own tones.
    tone_list = page_probe.probe([_make_case(tool, READ_FACE_TONE, page_probe.LATE) for tool in HALL_TOOL_LIST])
    for tool, tone in zip(HALL_TOOL_LIST, tone_list):
        harness.check(f"{tool}: the face is as dark as on the photo", abs(tone - PHOTO_COLOUR[0]) <= 14, str(tone))
