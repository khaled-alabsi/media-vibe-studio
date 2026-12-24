"""The concert-poster look's web templates (`poster_print`, `poster_fold`, `poster_tear`, `poster_column`, `poster_wall`, `poster_quote`), read
off the drawn pages: every face stays whole, no word stands on a face or before its event, the inks reach the frame's edges, and every
poster of the wall is seen at its end. The contract case needs no page."""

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

POSTER_TOOL_LIST = ["poster_print", "poster_fold", "poster_tear", "poster_column", "poster_wall", "poster_quote"]
RUN_TOOL_LIST = ["poster_fold", "poster_tear", "poster_column"]
SIDE_MARGIN = 120                                              # what a phone's player cuts off each side of a tall video (constitution rule 8)
LOWEST_LINE = 1500                                             # the subtitles' and buttons' room starts here
FACE_AT_THE_EDGE = {"x": 0.02, "y": 0.2, "w": 0.2, "h": 0.12}
PLACE_CODES = {"TEXT_OVERLAP", "TEXT_OFF_FRAME", "TEXT_IN_PHONE_CUT"}
READ_WORDS = "return {state: window.posterState, shown: D2V.listShownTexts().map((one) => one.id)};"


@lru_cache(maxsize=None)
def _write_photo(width: int, height: int, shade: int = 120) -> str:
    """Give me the path of a plain picture of this size."""

    path = Path(tempfile.mkdtemp()) / f"photo-{width}x{height}-{shade}.png"
    Image.new(mode="RGB", size=(width, height), color=(shade, shade - 10, shade - 20)).save(path)

    return str(path)


def _make_case(tool: str, data: dict, event_list: list[tuple[int, dict]], script: str = READ_WORDS, time: float = page_probe.LATE, faces: dict | None = None) -> dict:
    """Give me a probe case of the tall frame; `faces` names the face boxes of each photo, as the build writes them."""

    case = page_probe.make_case(tool, data, event_list, script, time=time, resolution=page_probe.TALL)
    case["timeline"]["data"]["photo_faces"] = [{"src": source, "faces": face_list} for source, face_list in (faces or {}).items()]

    return case


def _event(action: str, *target_list: str, at: float = 0.0) -> dict:
    return {"action": action, "targets": list(target_list), "at": at}


def test_each_poster_contract_and_its_example_hold_together():
    contract_dict = web_template_contract_service.load_web_template_contracts()
    for tool in POSTER_TOOL_LIST:
        contract = contract_dict[tool]
        report = ValidationReport(subject=tool)
        web_template_contract_service.check_scene(template=tool, scene_data=contract.example["data"], events=contract.example["events"], report=report)
        harness.check(f"{tool}: the example passes its own contract", report.ok, str(report.as_dict()))
        harness.check(f"{tool}: its photos come with the faces found on them", tool in photo_face_service.FACE_READING_TOOLS)


def test_a_place_and_a_year_come_at_their_words_beside_the_face_and_leave_again():
    data = {"genre": "pop", "photos": [{"id": "one", "src": _write_photo(1200, 2100), "place": "Lisbon", "year": 1941}, {"id": "two", "src": _write_photo(1200, 2101)}]}
    faces = {data["photos"][0]["src"]: [{"x": 0.3, "y": 0.6, "w": 0.4, "h": 0.2}]}
    event_list = [(1, _event("place", "one", at=0.3)), (1, _event("year", "one", at=0.5)), (3, _event("show", "two"))]
    for tool in RUN_TOOL_LIST:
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
    case_list = [_make_case(tool, data, [(1, _event("show", "one"))], time=time, faces={photo: [FACE_AT_THE_EDGE]}) for tool in RUN_TOOL_LIST for time in (0.8, 9.0)]
    for case, found in zip(case_list, page_probe.probe(case_list)):
        box = found["state"]["faceBoxes"][0]
        harness.check(f"{case['timeline']['template']} at {case['seek']} s: the face is whole", box["left"] >= -1 and box["right"] <= 1081 and box["top"] >= -1, str(box))


def test_a_photo_with_no_free_place_for_its_words_is_refused_in_words():
    photo = _write_photo(1200, 2100)
    data = {"photos": [{"id": "one", "src": photo, "place": "Lisbon"}]}
    [found] = page_probe.probe_results([_make_case("poster_fold", data, [(1, _event("place", "one"))], faces={photo: [{"x": 0.05, "y": 0.2, "w": 0.9, "h": 0.6}]})])
    harness.check("the photo is refused, and the message says what to do", "Choose a photo with the face higher up" in str(found.get("error")), str(found)[:300])


def test_words_with_little_room_under_a_face_shrink_to_it_defect():
    # Defect: a school portrait left little room under its chin, a place over a year needs more, and the build refused the photo after the
    # whole voice was spoken. Fix: the words shrink, or stand side by side on one line.
    photo = _write_photo(824, 1464)
    data = {"genre": "pop", "photos": [{"id": "one", "src": photo, "place": "Los Angeles", "year": 1941}]}
    event_list = [(1, _event("place", "one", at=0.3)), (1, _event("year", "one", at=0.5))]
    case_list = [_make_case(tool, data, event_list, time=2.6, faces={photo: [{"x": 0.1644, "y": 0.1582, "w": 0.6561, "h": 0.5035}]}) for tool in RUN_TOOL_LIST]
    for tool, found in zip(RUN_TOOL_LIST, page_probe.probe(case_list)):
        face = found["state"]["faceBoxes"][0]
        [place, year] = found["state"]["labels"]
        harness.check(f"{tool}: the place and the year stand under the face", found["shown"] == ["one:place", "one:year"]
                      and all(face["bottom"] <= label["top"] and label["bottom"] <= LOWEST_LINE + 1 and label["right"] <= 1080 - SIDE_MARGIN for label in (place, year)),
                      str(found)[:400])
        harness.check(f"{tool}: the two words do not touch", place["right"] < year["left"] or place["bottom"] <= year["top"], str(found)[:400])


def test_the_first_ink_reaches_the_edges_of_the_frame_from_the_first_second_defect():
    # Defect: the portrait is smaller at the start than at the end, and its inks ended before the frame did: a cream margin stood round the print.
    # Fix: the inks are printed past the frame.
    data = {"src": _write_photo(1200, 2100, shade=60), "face": {"x": 0.35, "y": 0.2, "w": 0.3, "h": 0.2}, "genre": "pop", "song": "Home", "name": "Ada Example"}
    script = ("const pixels = document.getElementById('picture').getContext('2d'); const read = (x, y) => { const all = pixels.getImageData(x, y, 24, 24).data; let green = 0;"
              "for (let at = 1; at < all.length; at += 4) { green += all[at]; } return green / 576; };"
              "return {corners: [read(0, 0), read(1056, 0), read(0, 1896), read(1056, 1896)], middle: read(540, 1700), shown: D2V.listShownTexts().map((one) => one.id)};")
    event_list = [(1, _event("print", "song", at=0.5)), (2, _event("ink", "photo")), (2, _event("print", "name", at=0.6))]
    [start, end] = page_probe.probe([_make_case("poster_print", data, event_list, script, time=time) for time in (0.0, page_probe.LATE)])
    harness.check("every corner holds as much ink as the middle", all(abs(corner - start["middle"]) < 25 for corner in start["corners"]), str(start))
    harness.check("no word stands at the start, the song and the name at the end", start["shown"] == [] and end["shown"] == ["song:1", "name"], f"{start['shown']} {end['shown']}")


def test_every_poster_of_the_wall_is_whole_in_the_frame_at_its_end():
    for count in (2, 3, 4, 5, 6):
        poster_list = [{"id": f"song-{number}", "src": _write_photo(1400, 1400), "title": f"Song number {number}", "year": 1960 + number} for number in range(count)]
        event_list = [(1 if number < count / 2 else 2, _event(action, poster["id"], at=round((number % (count / 2)) / (count / 2), 3))) for number, poster in enumerate(poster_list) for action in ("paste", "title")]
        [found] = page_probe.probe([_make_case("poster_wall", {"posters": poster_list}, [*event_list, (3, _event("whole"))])])
        box_list = [one["box"] for one in found["state"]["posters"]]
        harness.check(f"{count} songs: every poster is whole in the frame", all(box["left"] >= 0 and box["right"] <= 1080 and box["top"] >= 0 and box["bottom"] <= 1920 for box in box_list), str(box_list)[:400])
        harness.check(f"{count} songs: every title is on its poster", all(f"song-{number}:title:1" in found["shown"] for number in range(count)), str(found["shown"]))


def test_the_words_of_the_wall_and_of_a_quote_pass_the_scene_check_in_every_lettering_defect():
    # Defect: rows of words stood closer than the check allows ("Kokomo" over "Number one", two lines of a quote), a hanging poster's words were
    # read while it was out of the frame, and the year stood in the band a phone cuts off. The build refused both scenes after the voice.
    # Fix: the rows stand further apart, a poster out of the frame shows no words, and the camera's views keep the words in the safe frame.
    poster_list = [{"id": "one", "src": _write_photo(1400, 1400), "title": "Kokomo", "year": 1988, "foot": "Number one"},
                   {"id": "two", "src": _write_photo(1400, 1400), "title": "California Girls", "year": 1965, "foot": "Ada Example"},
                   {"id": "three", "src": _write_photo(1400, 1400), "title": "Good Vibrations", "foot": "Ada Example", "hangs": True},
                   {"id": "four", "src": _write_photo(1400, 1400), "title": "Go up", "year": 1961, "hangs": True}]
    wall_event_list = [(number, _event(action, poster["id"], at=at)) for number, poster in enumerate(poster_list[:2], start=1) for action, at in (("paste", 0.0), ("title", 0.3), ("foot", 0.6))]
    quote_event_list = [(1, _event("open", at=0.5)), (2, _event("print", "words")), (3, _event("print", "who"))]
    print_event_list = [(1, _event("print", "song", at=0.3)), (2, _event("ink", "photo")), (2, _event("print", "name", at=0.5))]
    case_dict = {}
    for genre in ("pop", "rock", "metal", "soul", "country", "hiphop"):
        case_dict[f"opening, {genre}"] = _make_case("poster_print", {"genre": genre, "src": _write_photo(1200, 2100), "face": {"x": 0.35, "y": 0.2, "w": 0.3, "h": 0.2},
                                                                     "song": "Good Vibrations", "name": "Ada Example"}, print_event_list)
        case_dict[f"wall, {genre}"] = _make_case("poster_wall", {"genre": genre, "posters": poster_list}, [*wall_event_list, (3, _event("whole"))])
        case_dict[f"quote, {genre}"] = _make_case("poster_quote", {"genre": genre, "src": _write_photo(2000, 1400), "words": "I'd probably say, I love you.", "who": "Ada Example"}, quote_event_list)
    with ThreadPoolExecutor(max_workers=4) as pool:
        finding_table = pool.map(lambda case: page_probe.find_scene_check_findings(case["timeline"], case["style"]), case_dict.values())
        for name, finding_list in zip(case_dict, finding_table):
            refused_list = [f"{finding.code} {finding.detail}" for finding in finding_list if finding.code in PLACE_CODES]
            harness.check(f"{name}: no words overlap, stand outside the frame or in the band a phone cuts off", refused_list == [], str(refused_list)[:500])


def test_a_song_not_yet_told_is_not_on_the_wall():
    poster_list = [{"id": name, "src": _write_photo(1400, 1400), "title": name} for name in ("first", "second")]
    event_list = [(1, _event("paste", "first")), (1, _event("title", "first", at=0.4)), (2, _event("paste", "second")), (2, _event("title", "second", at=0.4))]
    [found] = page_probe.probe([_make_case("poster_wall", {"posters": poster_list}, event_list, time=2.6)])
    harness.check("only the first song's title stands", found["shown"] == ["first:title:1"], str(found["shown"]))


def test_the_words_of_a_quote_stand_on_the_paper_under_the_photo():
    text_list = ["Be kind.", "I would do it all again, and I would do it with the same four people in the same small room."]
    event_list = [(1, _event("open", at=0.5)), (2, _event("print", "words")), (3, _event("print", "who"))]
    script = ("const boxes = [...document.querySelectorAll('.poster-line')].map((one) => { const box = one.getBoundingClientRect(); return [box.left, box.top, box.right, box.bottom]; });"
              "return {boxes, state: window.posterState, shown: D2V.listShownTexts().map((one) => one.id)};")
    case_list = [_make_case("poster_quote", {"src": _write_photo(2000, 1400), "words": text, "who": "Ada Example"}, event_list, script, time=time) for text in text_list for time in (1.0, page_probe.LATE)]
    found_list = page_probe.probe(case_list)
    for text, start, end in zip(text_list, found_list[::2], found_list[1::2]):
        name = f"{len(text)} letters"
        harness.check(f"{name}: the photo fills the frame and no word stands before the lead-in ends", start["state"]["open"] == 0 and start["shown"] == [], str(start)[:300])
        harness.check(f"{name}: every line and who said it stand at the end", len(end["shown"]) == len(end["boxes"]) and end["shown"][-1] == "who", str(end["shown"]))
        harness.check(f"{name}: they stand under the photo, inside a Short's safe frame",
                      all(left >= SIDE_MARGIN - 1 and right <= 1080 - SIDE_MARGIN + 1 and top >= end["state"]["photoHeight"] and bottom <= LOWEST_LINE + 1 for left, top, right, bottom in end["boxes"]), str(end["boxes"]))
