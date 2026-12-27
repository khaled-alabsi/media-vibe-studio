"""The front row look's web templates (`recital_opening`, `recital_seats`, `recital_quote`, `recital_farewell`), read off the drawn pages: no word stands
before its event, the words stand under the face and inside the band a phone leaves, the camera starts on the face and keeps the head whole, a print keeps
the photo's own tones, and the couple's things go to the back and come to the front again. The contract case needs no page."""

import tempfile
from functools import lru_cache
from pathlib import Path

from PIL import Image

from support import harness
from support import page_probe

from models.validation_report import ValidationReport
from services import photo_face_service
from services import web_template_contract_service

PHOTO_TOOL_LIST = ["recital_opening", "recital_quote", "recital_farewell"]
LOW_FACE = {"x": 0.3, "y": 0.45, "w": 0.35, "h": 0.4}
HIGH_FACE = {"x": 0.4, "y": 0.12, "w": 0.2, "h": 0.2}
PHOTO_COLOUR = (90, 90, 90)
WORD_COUNT_DICT = {"recital_opening": 1, "recital_quote": 3, "recital_farewell": 2}
READ_TIME_DICT = {"recital_opening": 3.4, "recital_quote": page_probe.LATE, "recital_farewell": 4.4}       # when every word is printed and the camera shows the whole sheet
READ_STATE = "return {state: window.recitalState ?? null, shown: D2V.listShownTexts().map((one) => one.id)};"
# where the shown words stand
READ_SIDES = (
    "const boxList = [...document.querySelectorAll('.hall-words')].filter((one) => one.style.visibility === 'visible').map((one) => one.getBoundingClientRect());"
    "return {count: boxList.length, left: Math.min(...boxList.map((box) => box.left)), right: Math.max(...boxList.map((box) => box.right)),"
    " top: Math.min(...boxList.map((box) => box.top)), bottom: Math.max(...boxList.map((box) => box.bottom))};"
)
# the mean tone of the photo at the middle of the found face, from 0 to 255
READ_FACE_TONE = (
    "const [face] = window.recitalState.faceBoxes, sheet = Object.assign(document.createElement('canvas'), {width: 1080, height: 1920}), pen = sheet.getContext('2d');"
    "pen.drawImage(document.getElementById('picture'), 0, 0);"
    "const {data} = pen.getImageData(Math.round((face.left + face.right) / 2) - 4, Math.round((face.top + face.bottom) / 2) - 4, 8, 8);"
    "return data.filter((_, place) => place % 4 !== 3).reduce((sum, one) => sum + one, 0) / (64 * 3);"
)
# how red the picture is around the middle of the couple's two seats: the most red pixel over its green
READ_RED = (
    "const {couple} = window.recitalState, sheet = Object.assign(document.createElement('canvas'), {width: 1080, height: 1920}), pen = sheet.getContext('2d');"
    "pen.drawImage(document.getElementById('picture'), 0, 0);"
    "const left = Math.max(0, Math.round(couple.left) - 40), top = Math.round(couple.top) - 140, wide = Math.round(couple.right) + 40 - left;"
    "const {data} = pen.getImageData(left, top, wide, 180);"
    "let most = 0; for (let k = 0; k < data.length; k += 4) { most = Math.max(most, data[k] - data[k + 1]); }"
    "return {most, wide: couple.right - couple.left, away: window.recitalState.away, stood: window.recitalState.stood};"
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
        "recital_opening": ({"src": photo, "name": "Ada Example"}, [(1, _event("name", at=0.2)), (2, _event("open", at=0.3))]),
        "recital_seats": ({}, [(1, _event("seats", at=0.1)), (2, _event("away")), (3, _event("stand", at=0.1)), (3, _event("back", at=0.75))]),
        "recital_quote": ({"src": photo, "lines": ["The door had", "been made real", "for all of us."]}, [(1, _event("open", at=0.2)), (2, _event("write"))]),
        "recital_farewell": ({"src": photo, "name": "Ada Example", "born": 1931, "died": 2019}, [(1, _event("remember", at=0.1)), (3, _event("leave", at=0.1))]),
    }[tool]
    case = page_probe.make_case(tool, data, event_list, script, time=time, resolution=page_probe.TALL)
    if tool in PHOTO_TOOL_LIST:
        case["timeline"]["data"]["photo_faces"] = [{"src": photo, "faces": [face]}]

    return case


def test_each_recital_contract_and_its_example_hold_together():
    contract_dict = web_template_contract_service.load_web_template_contracts()
    for tool in [*PHOTO_TOOL_LIST, "recital_seats"]:
        contract = contract_dict[tool]
        report = ValidationReport(subject=tool)
        web_template_contract_service.check_scene(template=tool, scene_data=contract.example["data"], events=contract.example["events"], report=report)
        harness.check(f"{tool}: the example passes its own contract", report.ok, str(report.as_dict()))
    for tool in PHOTO_TOOL_LIST:
        harness.check(f"{tool}: its photos come with the faces found on them", tool in photo_face_service.FACE_READING_TOOLS)


def test_no_word_stands_on_the_programme_before_its_event_and_all_stand_after_it():
    found_list = page_probe.probe([_make_case(tool, READ_STATE, time) for tool in PHOTO_TOOL_LIST for time in (0.1, READ_TIME_DICT[tool])])
    for number, tool in enumerate(PHOTO_TOOL_LIST):
        start, end = found_list[2 * number], found_list[2 * number + 1]
        harness.check(f"{tool}: no word stands at the start", start["shown"] == [], str(start["shown"]))
        harness.check(f"{tool}: its words stand once they are printed", len(end["shown"]) == WORD_COUNT_DICT[tool], str(end["shown"]))


def test_the_printed_words_stand_under_the_face_and_inside_the_phone_band():
    found_list = page_probe.probe([_make_case(tool, script, READ_TIME_DICT[tool]) for tool in PHOTO_TOOL_LIST for script in (READ_STATE, READ_SIDES)])
    for number, tool in enumerate(PHOTO_TOOL_LIST):
        [face], sides = found_list[2 * number]["state"]["faceBoxes"], found_list[2 * number + 1]
        harness.check(f"{tool}: the words stand under the face", sides["top"] >= face["bottom"], f"{face} {sides}")
        harness.check(f"{tool}: the words stand 120 px in from both sides", sides["count"] > 0 and sides["left"] >= 120 and sides["right"] <= 960, str(sides))
        harness.check(f"{tool}: the words stand over the player's buttons", sides["bottom"] <= 1505, str(sides))


def test_the_head_stays_in_the_frame_while_the_camera_draws_back_to_the_sheet():
    time_list = [round(0.3 * step, 2) for step in range(16)]
    found_list = page_probe.probe([_make_case(tool, READ_STATE, time, face=HIGH_FACE) for tool in PHOTO_TOOL_LIST for time in time_list])
    for number, tool in enumerate(PHOTO_TOOL_LIST):
        state_list = [found["state"] for found in found_list[number * len(time_list):(number + 1) * len(time_list)]]
        harness.check(f"{tool}: the first picture is close on the face", state_list[0]["way"] == ["face", "face", 0], str(state_list[0]["way"]))
        way_list = [state["way"] for state in state_list]
        harness.check(f"{tool}: the camera is seen on its way", len([way for way in way_list if 0 < way[2] < 1]) >= 3, str(way_list))
        # hair stands above the found face by about a quarter of its height
        top_list = [round(state["faceBoxes"][0]["top"] - 0.25 * (state["faceBoxes"][0]["bottom"] - state["faceBoxes"][0]["top"])) for state in state_list]
        harness.check(f"{tool}: the whole head stays in the frame", min(top_list) >= 0, str(top_list))


def test_the_programme_keeps_the_tone_of_the_photo():
    tone_list = page_probe.probe([_make_case(tool, READ_FACE_TONE, READ_TIME_DICT[tool]) for tool in PHOTO_TOOL_LIST])
    for tool, tone in zip(PHOTO_TOOL_LIST, tone_list):
        harness.check(f"{tool}: the face is as dark as on the photo", abs(tone - PHOTO_COLOUR[0]) <= 14, str(tone))


def test_the_couples_red_bag_goes_to_the_back_and_comes_to_the_front_again():
    front, back, stood, again = page_probe.probe([_make_case("recital_seats", READ_RED, time) for time in (2.9, 5.9, 7.9, 9.5)])
    harness.check("the red bag lies on the front row first", front["away"] == 0 and front["most"] > 90, str(front))
    harness.check("then it lies at the back wall", back["away"] == 1 and back["most"] > 90, str(back))
    harness.check("the stool is pushed back while the couple still sits at the back", stood["stood"] == 1 and stood["away"] == 1, str(stood))
    harness.check("then the red bag lies on the front row again", again["away"] == 0 and again["most"] > 90, str(again))
