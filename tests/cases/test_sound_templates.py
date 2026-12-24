"""The sound-picture look's web templates (`sound_bars`, `sound_rings`, `sound_string`, `sound_wave`, `sound_quote`), read off the drawn pages:
every face stays whole, no word stands on a face or before its event, the columns move little and those of the face not at all, and no word
stands where a phone cuts it off. The contract case needs no page."""

import tempfile
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path

from PIL import Image

from support import harness
from support import page_probe

from models.validation_report import ValidationReport
from services import photo_face_service
from services import web_template_contract_service

SOUND_TOOL_LIST = ["sound_bars", "sound_rings", "sound_string", "sound_wave", "sound_quote"]
PLACE_TOOL_LIST = ["sound_rings", "sound_string"]
SIDE_MARGIN = 120                                              # what a phone's player cuts off each side of a tall video (constitution rule 8)
LOWEST_LINE = 1500                                             # the subtitles' and buttons' room starts here
MOST_SWING = 64                                                # the owner: "Reduce the movement of the columns"
FACE_AT_THE_EDGE = {"x": 0.02, "y": 0.2, "w": 0.2, "h": 0.12}
PLACE_CODES = {"TEXT_OVERLAP", "TEXT_OFF_FRAME", "TEXT_IN_PHONE_CUT"}
READ_WORDS = "return {state: window.posterState || window.soundState, shown: D2V.listShownTexts().map((one) => one.id)};"
# how far down the page shows over the photo, in the middle of each of the opening's 18 columns
READ_COLUMN_TOPS = (
    "const pixels = document.getElementById('picture').getContext('2d');"
    "return Array.from({length: 18}, (_, column) => { const {data} = pixels.getImageData(60 * column + 30, 0, 1, 200);"
    "let top = 0; while (top < 200 && data[4 * top + 2] > 200) { top += 1; } return top; });"
)


@lru_cache(maxsize=None)
def _write_photo(width: int, height: int) -> str:
    """Give me the path of a plain picture of this size."""

    path = Path(tempfile.mkdtemp()) / f"photo-{width}x{height}.png"
    Image.new(mode="RGB", size=(width, height), color=(120, 110, 100)).save(path)

    return str(path)


def _make_case(tool: str, data: dict, event_list: list[tuple[int, dict]], script: str = READ_WORDS, time: float = page_probe.LATE, faces: dict | None = None) -> dict:
    """Give me a probe case of the tall frame; `faces` names the face boxes of each photo, as the build writes them."""

    case = page_probe.make_case(tool, data, event_list, script, time=time, resolution=page_probe.TALL)
    case["timeline"]["data"]["photo_faces"] = [{"src": source, "faces": face_list} for source, face_list in (faces or {}).items()]

    return case


def _event(action: str, *target_list: str, at: float = 0.0) -> dict:
    return {"action": action, "targets": list(target_list), "at": at}


def test_each_sound_contract_and_its_example_hold_together():
    contract_dict = web_template_contract_service.load_web_template_contracts()
    for tool in SOUND_TOOL_LIST:
        contract = contract_dict[tool]
        report = ValidationReport(subject=tool)
        web_template_contract_service.check_scene(template=tool, scene_data=contract.example["data"], events=contract.example["events"], report=report)
        harness.check(f"{tool}: the example passes its own contract", report.ok, str(report.as_dict()))
        harness.check(f"{tool}: its photos come with the faces found on them", tool in photo_face_service.FACE_READING_TOOLS)


def test_the_columns_of_the_opening_move_little_and_those_of_the_face_stand_still():
    photo = _write_photo(1200, 2100)
    time_list = [0.5 + 0.4 * step for step in range(8)]
    case_list = [_make_case("sound_bars", {"photos": [{"id": "one", "src": photo}]}, [(1, _event("show", "one"))], READ_COLUMN_TOPS, time=time,
                            faces={photo: [{"x": 0.35, "y": 0.2, "w": 0.3, "h": 0.2}]}) for time in time_list]
    for case in case_list:
        # how loud the voice is, as the build measures it: loud and silent by turns
        case["timeline"]["data"]["voice"] = [{"start": 0, "end": 60, "rate": 10, "values": [1 if step // 12 % 2 else 0 for step in range(600)]}]
    found_list = page_probe.probe(case_list)
    harness.check("no column moves further than the most the owner accepted", max(max(tops) for tops in found_list) <= MOST_SWING + 1, str(found_list))
    harness.check("the outer columns do move with the voice", max(tops[0] for tops in found_list) - min(tops[0] for tops in found_list) > 5, str(found_list))
    harness.check("the columns of the face never move", all(top <= 1 for tops in found_list for top in tops[7:11]), str(found_list))


def test_a_place_and_a_year_come_at_their_words_beside_the_face_and_leave_again():
    data = {"photos": [{"id": "one", "src": _write_photo(1200, 2100), "place": "Lisbon", "year": 1941}, {"id": "two", "src": _write_photo(1200, 2101)}]}
    faces = {data["photos"][0]["src"]: [{"x": 0.3, "y": 0.6, "w": 0.4, "h": 0.2}]}
    event_list = [(1, _event("place", "one", at=0.3)), (1, _event("year", "one", at=0.5)), (3, _event("show", "two"))]
    for tool in PLACE_TOOL_LIST:
        [before, said, after] = page_probe.probe([_make_case(tool, data, event_list, time=time, faces=faces) for time in (0.5, 2.6, page_probe.LATE)])
        harness.check(f"{tool}: no word stands before the voice says it", before["shown"] == [], str(before["shown"]))
        harness.check(f"{tool}: the place and the year stand once they are said", said["shown"] == ["one:place", "one:year"], str(said["shown"]))
        harness.check(f"{tool}: both have left with their photo", after["shown"] == [] and after["state"]["shown"] == "two", str(after)[:300])
        face = said["state"]["faceBoxes"][0]
        for label in said["state"]["labels"]:
            harness.check(f"{tool}: the {label['key']} stands off the face, inside a Short's safe frame",
                          (label["bottom"] <= face["top"] or label["top"] >= face["bottom"]) and label["right"] <= 1080 - SIDE_MARGIN and label["bottom"] <= LOWEST_LINE + 1, f"{label} {face}")


def test_a_face_near_the_edge_of_a_wide_photo_stays_whole_in_the_frame():
    photo = _write_photo(3000, 2000)
    data = {"photos": [{"id": "one", "src": photo, "aim": {"x": 0.9, "y": 0.5}}]}
    case_list = [_make_case(tool, data, [(1, _event("show", "one"))], time=time, faces={photo: [FACE_AT_THE_EDGE]}) for tool in ("sound_bars", *PLACE_TOOL_LIST) for time in (0.8, 9.0)]
    for case, found in zip(case_list, page_probe.probe(case_list)):
        box = found["state"]["faceBoxes"][0]
        harness.check(f"{case['timeline']['template']} at {case['seek']} s: the face is whole", box["left"] >= -1 and box["right"] <= 1081 and box["top"] >= -1, str(box))


def test_a_song_s_columns_are_never_shorter_than_the_face_they_hold():
    photo = _write_photo(2000, 2000)
    data = {"songs": [{"id": "one", "src": photo, "title": "Home"}]}
    [found] = page_probe.probe([_make_case("sound_wave", data, [(1, _event("show", "one")), (1, _event("title", "one", at=0.5))], faces={photo: [FACE_AT_THE_EDGE]})])
    state = found["state"]
    [box] = state["faceBoxes"]
    for column, height in enumerate(state["heights"]):
        if box["left"] < 90 * (column + 1) and box["right"] > 90 * column:
            harness.check(f"column {column} holds the whole face", state["middleY"] - height / 2 <= box["top"] + 1 and state["middleY"] + height / 2 >= box["bottom"] - 1, f"{height} {box}")
    harness.check("the title stands", found["shown"] == ["one:title:1"], str(found["shown"]))


def test_the_words_of_a_quote_come_after_the_lead_in_and_stand_under_the_photo():
    event_list = [(1, _event("open", at=0.5)), (2, _event("print", "words")), (3, _event("print", "who"))]
    data = {"src": _write_photo(2000, 1400), "words": "I would do it all again with the same four people in the same small room.", "who": "Ada Example"}
    [start, end] = page_probe.probe([_make_case("sound_quote", data, event_list, time=time) for time in (1.0, page_probe.LATE)])
    harness.check("the photo fills the frame and no word stands before the lead-in ends", start["state"]["open"] == 0 and start["shown"] == [], str(start)[:300])
    harness.check("every line and who said it stand at the end, under the photo", end["shown"][-1] == "who" and len(end["shown"]) > 2 and end["state"]["wordsTop"] >= end["state"]["photoHeight"], str(end)[:300])


def test_no_word_overlaps_or_stands_where_a_phone_cuts_it_off_defect():
    # Defect: the words on a ring lean, their ends stood 18 px inside the band a phone cuts off, and a place hung into the year under it.
    # Fix: a bent line keeps the room its ends take inside its own box.
    photo = _write_photo(1200, 2100)
    case_dict = {}
    for tool in PLACE_TOOL_LIST:
        for place in ("Rome", "San Francisco", "Jerry Garcia"):
            case_dict[f"{tool}, {place}"] = _make_case(tool, {"photos": [{"id": "one", "src": photo, "place": place, "year": 1947}]}, [(1, _event("place", "one", at=0.2)), (1, _event("year", "one", at=0.4))])
        case_dict[f"{tool}, a year alone"] = _make_case(tool, {"photos": [{"id": "one", "src": photo, "year": 1995}]}, [(1, _event("year", "one", at=0.4))])
        # Defect: a place said after its year jumped up through the year that stood under it. Fix: the word said last stands lowest.
        for at in (0.5, 0.7, 0.9):
            case_dict[f"{tool}, the place at {at} after the year"] = _make_case(tool, {"photos": [{"id": "one", "src": photo, "place": "Jerry Garcia", "year": 1963}]},
                                                                                [(1, _event("year", "one", at=0.2)), (1, _event("place", "one", at=at))])
    case_dict["sound_bars"] =_make_case("sound_bars", {"photos": [{"id": "one", "src": photo, "song": "Good Vibrations", "name": "Ada Example"}]},
                                         [(1, _event("song", "one", at=0.2)), (2, _event("name", "one", at=0.2))])
    case_dict["sound_wave"] = _make_case("sound_wave", {"songs": [{"id": "one", "src": photo, "title": "Sugar Magnolia", "year": 1970, "foot": "Number one"}, {"id": "two", "src": photo, "title": "Cassidy"}]},
                                         [(1, _event("show", "one")), (1, _event("title", "one", at=0.3)), (2, _event("foot", "one")), (3, _event("show", "two")), (3, _event("title", "two", at=0.5))])
    case_dict["sound_quote"] = _make_case("sound_quote", {"src": photo, "words": "I'd probably say, I love you.", "who": "Ada Example"},
                                          [(1, _event("open", at=0.5)), (2, _event("print", "words")), (3, _event("print", "who"))])
    with ThreadPoolExecutor(max_workers=4) as pool:
        finding_table = pool.map(lambda case: page_probe.find_scene_check_findings(case["timeline"], case["style"]), case_dict.values())
        for name, finding_list in zip(case_dict, finding_table):
            refused_list = [f"{finding.code} {finding.detail}" for finding in finding_list if finding.code in PLACE_CODES]
            harness.check(f"{name}: no words overlap, stand outside the frame or in the band a phone cuts off", refused_list == [], str(refused_list)[:500])
