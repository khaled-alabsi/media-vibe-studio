"""The march look's web templates (`march_rise`, `march_walk`, `march_quote`, `march_farewell`), read off the drawn pages: no sign with words is up
before its event, every sign's words stand clear of a face and inside the band a phone leaves, and at the farewell the others' signs come behind the
person's own. The contract case needs no page."""

import tempfile
from functools import lru_cache
from pathlib import Path

from PIL import Image

from support import harness
from support import page_probe

from models.validation_report import ValidationReport
from services import photo_face_service
from services import web_template_contract_service

MARCH_TOOL_LIST = ["march_rise", "march_walk", "march_quote", "march_farewell"]
LOW_FACE = {"x": 0.3, "y": 0.45, "w": 0.35, "h": 0.4}
READ_WORDS = "return {state: window.marchState ?? null, shown: D2V.listShownTexts().map((one) => one.id)};"
# where the shown words stand, from side to side
READ_SIDES = (
    "const boxList = [...document.querySelectorAll('.march-words')].filter((one) => one.style.visibility === 'visible').map((one) => one.getBoundingClientRect());"
    "return {count: boxList.length, left: Math.min(...boxList.map((box) => box.left)), right: Math.max(...boxList.map((box) => box.right)), bottom: Math.max(...boxList.map((box) => box.bottom))};"
)
# how the middle of the person's photo looks at the farewell: the mean of each colour
READ_PHOTO = (
    "const sheet = Object.assign(document.createElement('canvas'), {width: 1080, height: 1920});"
    "const pen = sheet.getContext('2d');"
    "pen.drawImage(document.getElementById('picture'), 0, 0);"
    "const {data} = pen.getImageData(400, 850, 280, 280);"
    "const sum = [0, 0, 0];"
    "for (let place = 0; place < data.length; place += 4) { sum[0] += data[place]; sum[1] += data[place + 1]; sum[2] += data[place + 2]; }"
    "return sum.map((one) => one / (data.length / 4));"
)


@lru_cache(maxsize=None)
def _write_photo(width: int, height: int) -> str:
    """Give me the path of a plain orange picture of this size."""

    path = Path(tempfile.mkdtemp()) / f"photo-{width}x{height}.png"
    Image.new(mode="RGB", size=(width, height), color=(200, 120, 60)).save(path)

    return str(path)


def _event(action: str, *target_list: str, at: float = 0.0) -> dict:
    return {"action": action, "targets": list(target_list), "at": at}


def _make_case(tool: str, script: str, time: float) -> dict:
    """Give me a probe case of the tall frame for one tool, its photo with a face that stands low."""

    photo, other = _write_photo(1200, 1500), _write_photo(1200, 1501)
    data, event_list = {
        "march_rise": ({"src": photo, "song": "Home Again", "name": "Ada Example"}, [(1, _event("song", at=0.5)), (2, _event("name"))]),
        "march_walk": ({"photos": [{"id": "one", "src": photo, "place": "Rome", "year": 1931}, {"id": "two", "src": other}]},
                       [(1, _event("year", "one", at=0.5)), (2, _event("place", "one")), (3, _event("show", "two"))]),
        "march_quote": ({"src": photo, "lines": ["I would do", "it all again."], "who": "Ada Example"}, [(1, _event("open")), (2, _event("print", "words")), (3, _event("print", "who"))]),
        "march_farewell": ({"src": photo, "name": "Ada Example", "born": 1931, "died": 2019, "signs": [{"id": "song", "text": "Home Again"}, {"id": "count", "text": "An honest count"}]},
                           [(1, _event("remember", at=0.3)), (2, _event("join")), (2, _event("sign", "song", at=0.3)), (3, _event("sign", "count"))]),
    }[tool]
    case = page_probe.make_case(tool, data, event_list, script, time=time, resolution=page_probe.TALL)
    case["timeline"]["data"]["photo_faces"] = [{"src": source, "faces": [LOW_FACE]} for source in (photo, other)]

    return case


def test_each_march_contract_and_its_example_hold_together():
    contract_dict = web_template_contract_service.load_web_template_contracts()
    for tool in MARCH_TOOL_LIST:
        contract = contract_dict[tool]
        report = ValidationReport(subject=tool)
        web_template_contract_service.check_scene(template=tool, scene_data=contract.example["data"], events=contract.example["events"], report=report)
        harness.check(f"{tool}: the example passes its own contract", report.ok, str(report.as_dict()))
        harness.check(f"{tool}: its photos come with the faces found on them", tool in photo_face_service.FACE_READING_TOOLS)


def test_no_sign_with_words_is_up_before_its_event_and_all_are_up_at_the_end():
    last_dict = {"march_rise": 2, "march_walk": 0, "march_quote": 3, "march_farewell": 4}
    case_list = [_make_case(tool, READ_WORDS, time) for tool in MARCH_TOOL_LIST for time in (0.1, page_probe.LATE)]
    found_list = page_probe.probe(case_list)
    for number, tool in enumerate(MARCH_TOOL_LIST):
        start, end = found_list[2 * number], found_list[2 * number + 1]
        harness.check(f"{tool}: no word stands at the start", start["shown"] == [], str(start["shown"]))
        harness.check(f"{tool}: {last_dict[tool]} words stand at the end", len(end["shown"]) == last_dict[tool], str(end["shown"]))


def test_the_words_stand_under_every_face_and_inside_the_phone_band():
    for tool in MARCH_TOOL_LIST:
        time = 5.8 if tool == "march_walk" else page_probe.LATE
        [state, sides] = page_probe.probe([_make_case(tool, READ_WORDS, time), _make_case(tool, READ_SIDES, time)])
        march = state["state"]
        harness.check(f"{tool}: a face that stands low ends above the words", all(face["bottom"] <= march["wordTop"] for face in march["faceBoxes"]) and march["faceBoxes"], str(march))
        harness.check(f"{tool}: the words stand 120 px in from both sides", sides["count"] > 0 and sides["left"] >= 119 and sides["right"] <= 961, str(sides))
        harness.check(f"{tool}: the words end above the player's buttons", sides["bottom"] <= 1505, str(sides))


def test_the_sign_set_down_loses_its_colours_and_nothing_passes_before_it():
    [held, lowered, joined] = page_probe.probe([_make_case("march_farewell", READ_PHOTO, time) for time in (0.5, 5.0, page_probe.LATE)])
    harness.check("the photo has its colours while the sign is held up", held[0] - held[2] > 60, str(held))
    harness.check("the photo is grey once the sign is set down", abs(lowered[0] - lowered[2]) < 30, str(lowered))
    changes = [abs(one - other) for one, other in zip(lowered, joined)]
    harness.check("the photo looks the same once the others have joined", max(changes) < 4, f"{lowered} {joined}")
