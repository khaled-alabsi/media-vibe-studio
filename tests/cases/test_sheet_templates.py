"""The sheet music look's web templates (`sheet_secret`, `sheet_quote`, `sheet_farewell`), read off the drawn pages: no word stands on the sheet before
its event, every word stands clear of a face and inside the band a phone leaves, warmth brings up brown writing, and the portrait pales at the
farewell. The contract case needs no page."""

import tempfile
from functools import lru_cache
from pathlib import Path

from PIL import Image

from support import harness
from support import page_probe

from models.validation_report import ValidationReport
from services import photo_face_service
from services import web_template_contract_service

SHEET_TOOL_LIST = ["sheet_secret", "sheet_quote", "sheet_farewell"]
LOW_FACE = {"x": 0.3, "y": 0.45, "w": 0.35, "h": 0.4}
READ_WORDS = "return {state: window.sheetState ?? null, shown: D2V.listShownTexts().map((one) => one.id)};"
# where the shown words stand, from side to side
READ_SIDES = (
    "const boxList = [...document.querySelectorAll('.sheet-words')].filter((one) => one.style.visibility === 'visible').map((one) => one.getBoundingClientRect());"
    "return {count: boxList.length, left: Math.min(...boxList.map((box) => box.left)), right: Math.max(...boxList.map((box) => box.right)), bottom: Math.max(...boxList.map((box) => box.bottom))};"
)
# how many pixels of brown or blue ink stand where the lowest line of handwriting goes
COUNT_INK = (
    "const sheet = Object.assign(document.createElement('canvas'), {width: 1080, height: 1920});"
    "const pen = sheet.getContext('2d');"
    "pen.drawImage(document.getElementById('picture'), 0, 0);"
    "const {data} = pen.getImageData(120, 1385, 400, 90);"
    "let brown = 0, blue = 0;"
    "for (let place = 0; place < data.length; place += 4) {"
    "  const [red, green, sky] = [data[place], data[place + 1], data[place + 2]];"
    "  if (red + green + sky < 420) { brown += red - sky > 45 ? 1 : 0; blue += sky >= red ? 1 : 0; }"
    "}"
    "return {brown, blue};"
)
# how light the middle of the portrait is
READ_PHOTO = (
    "const sheet = Object.assign(document.createElement('canvas'), {width: 1080, height: 1920});"
    "const pen = sheet.getContext('2d');"
    "pen.drawImage(document.getElementById('picture'), 0, 0);"
    "const {data} = pen.getImageData(400, 500, 200, 200);"
    "let sum = 0;"
    "for (let place = 0; place < data.length; place += 4) { sum += data[place] + data[place + 1] + data[place + 2]; }"
    "return sum / (data.length / 4) / 3;"
)


@lru_cache(maxsize=None)
def _write_photo(width: int, height: int) -> str:
    """Give me the path of a plain dark orange picture of this size."""

    path = Path(tempfile.mkdtemp()) / f"photo-{width}x{height}.png"
    Image.new(mode="RGB", size=(width, height), color=(120, 70, 40)).save(path)

    return str(path)


def _event(action: str, *target_list: str, at: float = 0.0) -> dict:
    return {"action": action, "targets": list(target_list), "at": at}


def _make_case(tool: str, script: str, time: float, change: dict | None = None) -> dict:
    """Give me a probe case of the tall frame for one tool, its photo with a face that stands low."""

    photo = _write_photo(1200, 1500)
    data, event_list = {
        "sheet_secret": ({"src": photo, "title": "Home Again", "name": "Ada Example", "secrets": [{"id": "one", "text": "airfields"}, {"id": "two", "text": "to London"}]},
                         [(1, _event("open")), (2, _event("title")), (2, _event("name", at=0.3)), (3, _event("reveal", "one")), (3, _event("reveal", "two", at=0.4))]),
        "sheet_quote": ({"src": photo, "lines": ["I would do it", "all again,", "every day", "of my life."], "who": "Ada Example"},
                        [(1, _event("open")), (2, _event("write", "words")), (3, _event("write", "who"))]),
        "sheet_farewell": ({"src": photo, "name": "Ada Example", "born": 1931, "died": 2019, "song": {"text": "my home and you", "out": "and", "in": "is"}},
                           [(1, _event("remember", at=0.3)), (2, _event("song")), (3, _event("strike")), (3, _event("write", at=0.3))]),
    }[tool]
    case = page_probe.make_case(tool, {**data, **(change or {})}, event_list, script, time=time, resolution=page_probe.TALL)
    case["timeline"]["data"]["photo_faces"] = [{"src": photo, "faces": [LOW_FACE]}]

    return case


def test_each_sheet_contract_and_its_example_hold_together():
    contract_dict = web_template_contract_service.load_web_template_contracts()
    for tool in SHEET_TOOL_LIST:
        contract = contract_dict[tool]
        report = ValidationReport(subject=tool)
        web_template_contract_service.check_scene(template=tool, scene_data=contract.example["data"], events=contract.example["events"], report=report)
        harness.check(f"{tool}: the example passes its own contract", report.ok, str(report.as_dict()))
        harness.check(f"{tool}: its photos come with the faces found on them", tool in photo_face_service.FACE_READING_TOOLS)


def test_no_word_stands_on_the_sheet_before_its_event_and_all_stand_at_the_end():
    last_dict = {"sheet_secret": 4, "sheet_quote": 5, "sheet_farewell": 5}
    found_list = page_probe.probe([_make_case(tool, READ_WORDS, time) for tool in SHEET_TOOL_LIST for time in (0.1, page_probe.LATE)])
    for number, tool in enumerate(SHEET_TOOL_LIST):
        start, end = found_list[2 * number], found_list[2 * number + 1]
        harness.check(f"{tool}: no word stands at the start", start["shown"] == [], str(start["shown"]))
        harness.check(f"{tool}: {last_dict[tool]} words stand at the end", len(end["shown"]) == last_dict[tool], str(end["shown"]))


def test_the_words_stand_under_the_face_and_inside_the_phone_band():
    for tool in SHEET_TOOL_LIST:
        [state, sides] = page_probe.probe([_make_case(tool, READ_WORDS, page_probe.LATE), _make_case(tool, READ_SIDES, page_probe.LATE)])
        sheet = state["state"]
        harness.check(f"{tool}: a face that stands low ends above the words", all(face["bottom"] <= sheet["wordTop"] for face in sheet["faceBoxes"]) and sheet["faceBoxes"], str(sheet))
        harness.check(f"{tool}: the words stand 120 px in from both sides", sides["count"] > 0 and sides["left"] >= 119 and sides["right"] <= 961, str(sides))
        harness.check(f"{tool}: the words end above the player's buttons", sides["bottom"] <= 1505, str(sides))


def test_warmth_brings_up_brown_writing_and_a_quotation_is_written_in_blue():
    [before, after, quoted] = page_probe.probe([_make_case("sheet_secret", COUNT_INK, 0.5 + page_probe.LATE / 2), _make_case("sheet_secret", COUNT_INK, page_probe.LATE),
                                                _make_case("sheet_quote", COUNT_INK, page_probe.LATE)])
    harness.check("no brown writing stands on the last line before its warmth", before["brown"] < 30, str(before))
    harness.check("brown writing stands there after it", after["brown"] > 400, str(after))
    harness.check("a quotation is written in blue ink", quoted["blue"] > 400 and quoted["brown"] < quoted["blue"], str(quoted))


def test_a_word_written_over_the_struck_one_passes_the_builds_scene_check_defect():
    # Defect: the build refused every farewell that changes a word of the song, since the new word stands over the struck one.
    # Fix: the page names the line in parts, and the struck word is no word to read any more once another one is written over it.
    case = _make_case("sheet_farewell", READ_WORDS, page_probe.LATE)
    finding_list = page_probe.find_scene_check_findings(timeline=case["timeline"], style=case["style"])
    overlap_list = [finding.detail for finding in finding_list if finding.code == "TEXT_OVERLAP"]
    harness.check("the scene check names no word over another one", overlap_list == [], str(overlap_list))
    [found] = page_probe.probe([case])
    harness.check("the words round the struck one still stand to be read", {"song-before", "write", "song-after"} <= set(found["shown"]), str(found["shown"]))


def test_the_portrait_pales_and_a_word_to_strike_out_must_be_in_the_line():
    [at_first, paled] = page_probe.probe([_make_case("sheet_farewell", READ_PHOTO, time) for time in (0.5, page_probe.LATE)])
    harness.check("the portrait is paler once the person is remembered", paled > at_first + 20, f"{at_first} {paled}")
    [refused] = page_probe.probe_results([_make_case("sheet_farewell", READ_WORDS, page_probe.LATE, {"song": {"text": "my home and you", "out": "never", "in": "is"}})])
    harness.check("a struck word that the line does not hold is refused by name", "never" in refused.get("error", ""), str(refused))
