"""The sea-and-daylight look's web templates (`sea_shore`, `sea_steps`, `sea_dawn`, `sea_prints`, `sea_sand`, `sea_farewell`), read off the drawn
pages: every face stays whole and clear of the sand and the water, no word stands before its event, water comes only where it means something and
leaves wet sand behind it, a night turns to day at its own word, and no word stands where a phone cuts it off. The contract case needs no page."""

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

SEA_TOOL_LIST = ["sea_shore", "sea_steps", "sea_dawn", "sea_prints", "sea_sand", "sea_farewell"]
FACE_AT_THE_EDGE = {"x": 0.02, "y": 0.2, "w": 0.2, "h": 0.12}
PLACE_CODES = {"TEXT_OVERLAP", "TEXT_OFF_FRAME", "TEXT_IN_PHONE_CUT"}
READ_WORDS = "return {state: window.posterState ?? null, sea: window.seaState ?? null, shown: D2V.listShownTexts().map((one) => one.id)};"
# the colour in the middle of the frame, where no word stands
READ_MIDDLE = (
    "const {data} = document.getElementById('picture').getContext('2d').getImageData(540, 700, 1, 1);"
    "return {red: data[0], green: data[1], blue: data[2]};"
)
# the share of the frame that is turquoise water, and how light the sand is in a band near the lower edge, beside and under every word
READ_BEACH = (
    "const page = document.getElementById('picture').getContext('2d');"
    "const {data} = page.getImageData(0, 0, 1080, 1920);"
    "let water = 0;"
    "for (let place = 0; place < data.length; place += 4) { water += data[place + 2] > data[place] + 30 && data[place + 1] > data[place] + 30 ? 1 : 0; }"
    "const band = page.getImageData(0, 1600, 1080, 120).data;"
    "let light = 0;"
    "for (let place = 0; place < band.length; place += 4) { light += (band[place] + band[place + 1] + band[place + 2]) / 3; }"
    "return {water: water / (data.length / 4), light: light / (band.length / 4)};"
)
# how uneven the light is where the name stood: pressed letters have dark walls and bright rims, washed ones hardly any
READ_NAME_RELIEF = (
    "const {data} = document.getElementById('picture').getContext('2d').getImageData(200, 1120, 680, 240);"
    "const lightList = [];"
    "for (let place = 0; place < data.length; place += 4) { lightList.push((data[place] + data[place + 1] + data[place + 2]) / 3); }"
    "const middle = lightList.reduce((sum, one) => sum + one, 0) / lightList.length;"
    "return {dark: lightList.filter((one) => one < 0.62 * middle).length / lightList.length};"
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


def _make_farewell_case(script: str, time: float, faces: dict | None = None) -> dict:
    data = {"src": _write_photo(1200, 2100), "name": "Ada Example", "born": 1927, "died": 2023}

    return _make_case("sea_farewell", data, [(1, _event("remember")), (2, _event("wave"))], script, time=time, faces=faces)


def test_each_sea_contract_and_its_example_hold_together():
    contract_dict = web_template_contract_service.load_web_template_contracts()
    for tool in SEA_TOOL_LIST:
        contract = contract_dict[tool]
        report = ValidationReport(subject=tool)
        web_template_contract_service.check_scene(template=tool, scene_data=contract.example["data"], events=contract.example["events"], report=report)
        harness.check(f"{tool}: the example passes its own contract", report.ok, str(report.as_dict()))
        harness.check(f"{tool}: its photos come with the faces found on them", tool in photo_face_service.FACE_READING_TOOLS)


def test_no_water_comes_between_the_opening_and_the_farewell_defect():
    # The defect: a wave ran over the frame at every change of photo, so the viewer asked what the waves mean and why there are so many.
    # The fix: photographs lie on dry sand and the camera walks on to the next one; water comes in the opening and at the farewell alone.
    first, second = _write_photo(1200, 2100), _write_photo(1200, 2101)
    pair = [{"id": "one", "src": first}, {"id": "two", "src": second}]
    show_list = [(1, _event("show", "one")), (3, _event("show", "two"))]
    case_dict = {("sea_steps", time): _make_case("sea_steps", {"photos": pair}, show_list, READ_BEACH, time=time) for time in (0.5, 4.6, page_probe.LATE)}
    case_dict |= {("sea_prints", time): _make_case("sea_prints", {"prints": pair}, show_list, READ_BEACH, time=time) for time in (0.5, 4.6, page_probe.LATE)}
    case_dict["sea_sand", page_probe.LATE] = _make_case("sea_sand", {"src": first, "words": "I would do it all again."}, [(1, _event("open")), (2, _event("print", "words"))], READ_BEACH)
    for (tool, time), found in zip(case_dict, page_probe.probe(list(case_dict.values()))):
        harness.check(f"{tool} at {time} s: no water stands in the frame", found["water"] < 0.001, str(found))


def test_a_wave_leaves_dark_wet_sand_and_washes_the_name_away_defect():
    # The defect: waves came and went and the ground under them stayed as it was; there was no sand and no effect of a wave on it.
    # The fix: the wave runs over photographed sand, leaves it dark and wet, and takes what is pressed into it.
    moment_list = [("before", 2.9), ("after", page_probe.LATE)]
    [dry, wet] = page_probe.probe([_make_farewell_case(READ_BEACH, time) for _, time in moment_list])
    harness.check("the sand is dry and light before the wave", dry["water"] < 0.001 and dry["light"] > 150, str(dry))
    harness.check("the wave has gone and left much darker sand", wet["water"] < 0.01 and wet["light"] < 0.8 * dry["light"], f"{dry} {wet}")
    [pressed, washed] = page_probe.probe([_make_farewell_case(READ_NAME_RELIEF, time) for _, time in moment_list])
    harness.check("the name's walls stood in the sand and are washed out", pressed["dark"] > 0.03 and washed["dark"] < 0.4 * pressed["dark"], f"{pressed} {washed}")


def test_the_one_wave_of_the_opening_has_left_before_the_first_word_is_pressed():
    photo = _write_photo(1200, 2100)
    data = {"photos": [{"id": "one", "src": photo, "song": "Morning Song", "name": "Ada Example"}]}
    event_list = [(1, _event("song", "one", at=0.6)), (2, _event("name", "one"))]
    [start, end] = page_probe.probe([_make_case("sea_shore", data, event_list, time=time) for time in (0.1, page_probe.LATE)])
    harness.check("the wave has left the words' place when the first one comes", start["sea"]["waveGone"] <= start["sea"]["firstWord"] + 0.001, str(start["sea"]))
    harness.check("no word stands before the voice says it", start["shown"] == [], str(start["shown"]))
    harness.check("the song and the name stay in the wet sand to the end", len(end["shown"]) == 2 and end["sea"]["waterTop"] >= 1920, str(end)[:400])


def test_no_single_dots_lie_on_the_portrait_of_the_opening_defect():
    # The defect: a grid of light dots lay over the whole portrait, since the grains of sand beside its lower edge were switched on far above it too.
    # The fix: a grain lies on the photo only in the narrow band beside the sand.
    read_dots = (
        "const {data} = document.getElementById('picture').getContext('2d').getImageData(0, 0, 1080, 1000);"
        "let dots = 0;"
        "for (let place = 0; place < data.length; place += 4) { dots += Math.abs(data[place] - 190) > 12 ? 1 : 0; }"
        "return {dots};"
    )
    [found] = page_probe.probe([_make_case("sea_shore", {"photos": [{"id": "one", "src": _write_photo(1200, 2100)}]}, [(1, _event("show", "one"))], read_dots)])
    harness.check("the plain photo has its own colour everywhere above the sand", found["dots"] == 0, str(found))


def test_the_sand_of_the_opening_lies_under_the_chin():
    photo = _write_photo(1200, 2100)
    for top, height in ((0.15, 0.25), (0.25, 0.3)):
        case = _make_case("sea_shore", {"photos": [{"id": "one", "src": photo}]}, [(1, _event("show", "one"))], faces={photo: [{"x": 0.3, "y": top, "w": 0.4, "h": height}]})
        [found] = page_probe.probe([case])
        chin = found["sea"]["faceBoxes"][0]["bottom"]
        harness.check(f"a face from {top} on: its chin stands above the sand", chin <= found["sea"]["sandTop"], str(found["sea"]))


def test_the_farewell_wave_never_reaches_the_face():
    photo = _write_photo(1200, 2100)
    faces = {photo: [{"x": 0.25, "y": 0.2, "w": 0.5, "h": 0.4}]}
    for found in page_probe.probe([_make_farewell_case(READ_WORDS, time, faces=faces) for time in (4.2, 4.7, 5.2)]):
        sea = found["sea"]
        harness.check(f"at {sea['time']} s the water stands under the chin", sea["faceBoxes"][0]["bottom"] < sea["waterTop"], str(sea))


def test_a_place_and_a_year_come_at_their_words_and_leave_with_their_photo():
    data = {"photos": [{"id": "one", "src": _write_photo(1200, 2100), "place": "Lisbon", "year": 1941}, {"id": "two", "src": _write_photo(1200, 2101)}]}
    faces = {data["photos"][0]["src"]: [{"x": 0.3, "y": 0.6, "w": 0.4, "h": 0.2}]}
    event_list = [(1, _event("place", "one", at=0.3)), (1, _event("year", "one", at=0.5)), (3, _event("show", "two"))]
    for tool, word_list in (("sea_steps", ["one:place:1", "one:year:2"]), ("sea_dawn", ["one:place", "one:year"])):
        [before, said, after] = page_probe.probe([_make_case(tool, data, event_list, time=time, faces=faces) for time in (0.5, 3.4, page_probe.LATE)])
        read = "sea" if tool == "sea_steps" else "state"
        harness.check(f"{tool}: no word stands before the voice says it", before["shown"] == [], str(before["shown"]))
        harness.check(f"{tool}: the place and the year stand once they are said", said["shown"] == word_list, str(said["shown"]))
        harness.check(f"{tool}: both have left with their photo", after["shown"] == [] and after[read]["shown"] == "two", str(after)[:300])
        face_list = said["state"]["faceBoxes"] if tool == "sea_dawn" else []
        for label in said["state"]["labels"] if tool == "sea_dawn" else []:
            harness.check(f"{tool}: the {label['key']} stands off the face", label["bottom"] <= face_list[0]["top"] or label["top"] >= face_list[0]["bottom"], f"{label} {face_list}")


def test_a_name_shrinks_to_stand_under_a_low_face_and_not_on_the_hair_defect():
    # The defect: a woman's name stood across her hair and forehead, since the words went above a face as soon as they did not fit under it at full size.
    # The fix: words above a face keep clear of the hair, so a name with a little less room under the chin is drawn smaller there.
    photo = _write_photo(1200, 2100)
    data = {"photos": [{"id": "one", "src": photo, "place": "Coretta King"}]}
    [found] = page_probe.probe([_make_case("sea_dawn", data, [(1, _event("place", "one"))], time=2.6, faces={photo: [{"x": 0.27, "y": 0.33, "w": 0.47, "h": 0.34}]})])
    [label], [face] = found["state"]["labels"], found["state"]["faceBoxes"]
    harness.check("the name stands under the chin", label["top"] >= face["bottom"], f"{label} {face}")


def test_a_face_near_the_edge_of_a_wide_photo_stays_whole():
    photo = _write_photo(3000, 2000)
    faces = {photo: [FACE_AT_THE_EDGE]}
    data = {"photos": [{"id": "one", "src": photo, "aim": {"x": 0.9, "y": 0.5}}]}
    case_list = [_make_case(tool, data, [(1, _event("show", "one"))], time=time, faces=faces) for tool in ("sea_shore", "sea_dawn") for time in (0.8, 9.0)]
    for case, found in zip(case_list, page_probe.probe(case_list)):
        box = (found["state"] or found["sea"])["faceBoxes"][0]
        harness.check(f"{case['timeline']['template']} at {case['seek']} s: the face is whole", box["left"] >= -1 and box["right"] <= 1081 and box["top"] >= -1, str(box))
    print_case_list = [_make_case("sea_steps", data, [(1, _event("show", "one"))], faces=faces),
                       _make_case("sea_prints", {"prints": [{"id": "one", "src": photo, "title": "Home"}]}, [(1, _event("title", "one", at=0.5))], faces=faces)]
    for case, found in zip(print_case_list, page_probe.probe(print_case_list)):
        box, inner = found["sea"]["faceBoxes"][0], found["sea"]["inner"]
        is_whole = box["left"] >= -1 and box["right"] <= inner["width"] + 1 and box["top"] >= -1 and box["bottom"] <= inner["height"] + 1
        harness.check(f"{case['timeline']['template']}: the print holds the whole face", is_whole, f"{box} {inner}")
    [sand] = page_probe.probe([_make_case("sea_sand", {"src": photo, "words": "I would do it all again."}, [(1, _event("open", at=0.5)), (2, _event("print", "words"))], faces=faces)])
    box = sand["sea"]["faceBoxes"][0]
    harness.check("sea_sand: the face stands whole above the sand", box["left"] >= -1 and box["right"] <= 1081 and box["top"] >= -1 and box["bottom"] <= sand["sea"]["shoreY"], str(box))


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
    for tool in ("sea_steps", "sea_dawn"):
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
    case_dict["sea_farewell"] = _make_farewell_case(READ_WORDS, page_probe.LATE)
    with ThreadPoolExecutor(max_workers=4) as pool:
        finding_table = pool.map(lambda case: page_probe.find_scene_check_findings(case["timeline"], case["style"]), case_dict.values())
        for name, finding_list in zip(case_dict, finding_table):
            refused_list = [f"{finding.code} {finding.detail}" for finding in finding_list if finding.code in PLACE_CODES]
            harness.check(f"{name}: no words overlap, stand outside the frame or in the band a phone cuts off", refused_list == [], str(refused_list)[:500])
