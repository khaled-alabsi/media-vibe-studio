"""The sea-and-daylight look's web templates (`sea_shore`, `sea_wave`, `sea_dawn`, `sea_prints`, `sea_sand`), read off the drawn pages: every
face stays whole and above the water, no word stands before its event, a night turns to day at its own word, and no word stands where a phone cuts
it off. The contract case needs no page."""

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

SEA_TOOL_LIST = ["sea_shore", "sea_wave", "sea_dawn", "sea_prints", "sea_sand"]
PLACE_TOOL_LIST = ["sea_wave", "sea_dawn"]
FACE_AT_THE_EDGE = {"x": 0.02, "y": 0.2, "w": 0.2, "h": 0.12}
PLACE_CODES = {"TEXT_OVERLAP", "TEXT_OFF_FRAME", "TEXT_IN_PHONE_CUT"}
READ_WORDS = "return {state: window.posterState, sea: window.seaState, shown: D2V.listShownTexts().map((one) => one.id)};"
# the colour in the middle of the frame, where no word stands
READ_MIDDLE = (
    "const {data} = document.getElementById('picture').getContext('2d').getImageData(540, 700, 1, 1);"
    "return {red: data[0], green: data[1], blue: data[2]};"
)
# how far any point of the lowest 80 rows of the face is from the plain photo's colour
READ_CHIN = (
    "const {faceBoxes: [face], shoreY} = window.seaState;"
    "const {data} = document.getElementById('picture').getContext('2d').getImageData(Math.ceil(face.left), Math.floor(face.bottom) - 80, Math.floor(face.right - face.left), 80);"
    "const farthest = data.reduce((most, value, place) => place % 4 === 3 ? most : Math.max(most, Math.abs(value - [190, 150, 120][place % 4])), 0);"
    "return {farthest, chin: face.bottom, shoreY};"
)


@lru_cache(maxsize=None)
def _write_photo(width: int, height: int) -> str:
    """Give me the path of a plain picture of this size."""

    path = Path(tempfile.mkdtemp()) / f"photo-{width}x{height}.png"
    Image.new(mode="RGB", size=(width, height), color=(190, 150, 120)).save(path)

    return str(path)


def _make_case(tool: str, data: dict, event_list: list[tuple[int, dict]], script: str = READ_WORDS, time: float = page_probe.LATE, faces: dict | None = None) -> dict:
    """Give me a probe case of the tall frame; `faces` names the face boxes of each photo, as the build writes them."""

    case = page_probe.make_case(tool, data, event_list, script, time=time, resolution=page_probe.TALL)
    case["timeline"]["data"]["photo_faces"] = [{"src": source, "faces": face_list} for source, face_list in (faces or {}).items()]

    return case


def _event(action: str, *target_list: str, at: float = 0.0) -> dict:
    return {"action": action, "targets": list(target_list), "at": at}


def test_each_sea_contract_and_its_example_hold_together():
    contract_dict = web_template_contract_service.load_web_template_contracts()
    for tool in SEA_TOOL_LIST:
        contract = contract_dict[tool]
        report = ValidationReport(subject=tool)
        web_template_contract_service.check_scene(template=tool, scene_data=contract.example["data"], events=contract.example["events"], report=report)
        harness.check(f"{tool}: the example passes its own contract", report.ok, str(report.as_dict()))
        harness.check(f"{tool}: its photos come with the faces found on them", tool in photo_face_service.FACE_READING_TOOLS)


def test_the_water_of_the_opening_rests_under_the_chin():
    photo = _write_photo(1200, 2100)
    for top, height in ((0.15, 0.25), (0.25, 0.3)):
        case = _make_case("sea_shore", {"photos": [{"id": "one", "src": photo}]}, [(1, _event("show", "one"))], faces={photo: [{"x": 0.3, "y": top, "w": 0.4, "h": height}]})
        [found] = page_probe.probe([case])
        water_top = 1920 * (1 - found["sea"]["rest"])
        chin = found["sea"]["faceBoxes"][0]["bottom"]
        harness.check(f"a face from {top} on: its chin stands above the water", chin <= water_top, f"chin {chin}, water {water_top}")


def test_a_place_and_a_year_come_at_their_words_and_leave_with_their_photo():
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
            harness.check(f"{tool}: the {label['key']} stands off the face", label["bottom"] <= face["top"] or label["top"] >= face["bottom"], f"{label} {face}")


def test_a_name_shrinks_to_stand_under_a_low_face_and_not_on_the_hair_defect():
    # The defect: a woman's name stood across her hair and forehead, since the words went above a face as soon as they did not fit under it at full size.
    # The fix: words above a face keep clear of the hair, so a name with a little less room under the chin is drawn smaller there.
    photo = _write_photo(1200, 2100)
    data = {"photos": [{"id": "one", "src": photo, "place": "Coretta King"}]}
    case_list = [_make_case(tool, data, [(1, _event("place", "one"))], time=2.6, faces={photo: [{"x": 0.27, "y": 0.33, "w": 0.47, "h": 0.34}]}) for tool in PLACE_TOOL_LIST]
    for tool, found in zip(PLACE_TOOL_LIST, page_probe.probe(case_list)):
        [label], [face] = found["state"]["labels"], found["state"]["faceBoxes"]
        harness.check(f"{tool}: the name stands under the chin", label["top"] >= face["bottom"], f"{label} {face}")


def test_a_face_near_the_edge_of_a_wide_photo_stays_whole_in_the_frame():
    photo = _write_photo(3000, 2000)
    data = {"photos": [{"id": "one", "src": photo, "aim": {"x": 0.9, "y": 0.5}}]}
    case_list = [_make_case(tool, data, [(1, _event("show", "one"))], time=time, faces={photo: [FACE_AT_THE_EDGE]}) for tool in ("sea_shore", *PLACE_TOOL_LIST) for time in (0.8, 9.0)]
    for case, found in zip(case_list, page_probe.probe(case_list)):
        box = found["state"]["faceBoxes"][0]
        harness.check(f"{case['timeline']['template']} at {case['seek']} s: the face is whole", box["left"] >= -1 and box["right"] <= 1081 and box["top"] >= -1, str(box))


def test_a_face_near_the_edge_stays_whole_on_a_print_and_above_the_shore():
    photo = _write_photo(3000, 2000)
    faces = {photo: [FACE_AT_THE_EDGE]}
    print_case = _make_case("sea_prints", {"prints": [{"id": "one", "src": photo, "title": "Home"}]}, [(1, _event("show", "one")), (1, _event("title", "one", at=0.5))], faces=faces)
    sand_case = _make_case("sea_sand", {"src": photo, "words": "I would do it all again."}, [(1, _event("open", at=0.5)), (2, _event("print", "words"))], faces=faces)
    [printed, sand] = page_probe.probe([print_case, sand_case])
    box, inner = printed["sea"]["faceBoxes"][0], printed["sea"]["inner"]
    harness.check("the print holds the whole face", box["left"] >= -1 and box["right"] <= inner["width"] + 1 and box["top"] >= -1 and box["bottom"] <= inner["height"] + 1, f"{box} {inner}")
    box = sand["sea"]["faceBoxes"][0]
    harness.check("the face stands whole above the shore", box["left"] >= -1 and box["right"] <= 1081 and box["top"] >= -1 and box["bottom"] <= sand["sea"]["shoreY"], str(box))


def test_the_foam_of_a_quote_ends_under_the_chin_defect():
    # The defect: thin lines of foam and the water's colour ran up over the chin of the portrait above a quote.
    # The fix: the sand page tells its drawing where the chin stands, and foam and water end there.
    photo = _write_photo(1200, 2100)
    case = _make_case("sea_sand", {"src": photo, "words": "I would do it all again."}, [(1, _event("open")), (2, _event("print", "words"))], READ_CHIN, faces={photo: [{"x": 0.25, "y": 0.2, "w": 0.5, "h": 0.4}]})
    [found] = page_probe.probe([case])
    harness.check("the chin of this photo stands near the water", found["shoreY"] - found["chin"] < 200, str(found))
    harness.check("the lowest part of the face has the photo's own colour", found["farthest"] <= 8, str(found))


def test_a_night_photo_is_dark_until_its_dawn_and_shows_its_own_colours_after_it():
    data = {"photos": [{"id": "one", "src": _write_photo(1200, 2100), "night": True}]}
    event_list = [(1, _event("show", "one")), (2, _event("dawn", "one"))]
    [night, day] = page_probe.probe([_make_case("sea_dawn", data, event_list, READ_MIDDLE, time=time) for time in (2.0, page_probe.LATE)])
    harness.check("before its dawn the photo stands in blue night light", night["blue"] > night["red"] and night["red"] < 110, str(night))
    harness.check("after its dawn the photo has its own colours", abs(day["red"] - 190) <= 3 and abs(day["green"] - 150) <= 3 and abs(day["blue"] - 120) <= 3, str(day))


def test_the_words_of_a_quote_come_after_the_lead_in_and_stand_on_the_sand():
    event_list = [(1, _event("open", at=0.5)), (2, _event("print", "words")), (3, _event("print", "who"))]
    data = {"src": _write_photo(2000, 1400), "words": "I would do it all again with the same four people in the same small room.", "who": "Ada Example"}
    [start, end] = page_probe.probe([_make_case("sea_sand", data, event_list, time=time) for time in (1.0, page_probe.LATE)])
    harness.check("the photo fills the frame and no word stands before the lead-in ends", start["sea"]["open"] == 0 and start["shown"] == [], str(start)[:300])
    harness.check("every line and who said it stand at the end, on the sand", end["shown"][-1] == "who" and len(end["shown"]) > 2 and end["sea"]["wordsTop"] >= end["sea"]["shoreY"], str(end)[:300])


def test_no_word_overlaps_or_stands_where_a_phone_cuts_it_off():
    photo = _write_photo(1200, 2100)
    case_dict = {}
    for tool in PLACE_TOOL_LIST:
        for place in ("Rome", "San Francisco", "Jerry Garcia"):
            case_dict[f"{tool}, {place}"] = _make_case(tool, {"photos": [{"id": "one", "src": photo, "place": place, "year": 1947}]}, [(1, _event("place", "one", at=0.2)), (1, _event("year", "one", at=0.4))])
        case_dict[f"{tool}, a place after its year"] = _make_case(tool, {"photos": [{"id": "one", "src": photo, "place": "Jerry Garcia", "year": 1963}]},
                                                                  [(1, _event("year", "one", at=0.2)), (1, _event("place", "one", at=0.7))])
    case_dict["sea_shore"] = _make_case("sea_shore", {"photos": [{"id": "one", "src": photo, "song": "Good Vibrations", "name": "Ada Example"}]},
                                        [(1, _event("song", "one", at=0.2)), (2, _event("name", "one", at=0.2))])
    case_dict["sea_prints"] = _make_case("sea_prints", {"prints": [{"id": "one", "src": photo, "title": "Sugar Magnolia Morning", "foot": "Number one"}, {"id": "two", "src": photo, "title": "Cassidy"}]},
                                         [(1, _event("show", "one")), (1, _event("title", "one", at=0.3)), (2, _event("foot", "one")), (3, _event("show", "two")), (3, _event("title", "two", at=0.7))])
    case_dict["sea_sand"] = _make_case("sea_sand", {"src": photo, "words": "I'd probably say, I love you.", "who": "Ada Example"},
                                       [(1, _event("open", at=0.5)), (2, _event("print", "words")), (3, _event("print", "who"))])
    with ThreadPoolExecutor(max_workers=4) as pool:
        finding_table = pool.map(lambda case: page_probe.find_scene_check_findings(case["timeline"], case["style"]), case_dict.values())
        for name, finding_list in zip(case_dict, finding_table):
            refused_list = [f"{finding.code} {finding.detail}" for finding in finding_list if finding.code in PLACE_CODES]
            harness.check(f"{name}: no words overlap, stand outside the frame or in the band a phone cuts off", refused_list == [], str(refused_list)[:500])
