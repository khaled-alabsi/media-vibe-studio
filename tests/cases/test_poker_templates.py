"""The poker table look's web templates (`poker_roles`, `poker_photo`, `poker_place`, `poker_bet`, `poker_quote`, `poker_farewell`), read off the
drawn pages: a name, the years and a quote stand only once their word is said, inside the band a phone leaves and off every face, and a scene
whose moves come too close together is refused with the seconds it needs. The contract case needs no page."""

import tempfile
from functools import lru_cache
from pathlib import Path

from PIL import Image

from support import harness
from support import page_probe

from models.validation_report import ValidationReport
from services import photo_face_service
from services import web_template_contract_service

POKER_TOOL_LIST = ["poker_roles", "poker_photo", "poker_place", "poker_bet", "poker_quote", "poker_farewell"]
SIDE_MARGIN = 120                                              # what a phone's player cuts off each side of a tall video (constitution rule 8)
LOWEST_LINE = 1500                                             # and the subtitles' and buttons' room starts here
FRAME_WIDTH = 1080
LOW_FACE = {"x": 0.1, "y": 0.55, "w": 0.8, "h": 0.45}         # a face where the plate and the words' card stand
SIDE_FACE = {"x": 0.14, "y": 0.84, "w": 0.14, "h": 0.15}      # a face behind the plate's left end, beside a short name's letters
HIGH_FACE = {"x": 0.2, "y": 0.1, "w": 0.6, "h": 0.5}           # a face well over the plate
READ_STATE = "return window.pokerState;"


@lru_cache(maxsize=None)
def _write_photo(height: int) -> str:
    """Give me the path of a plain picture 1000 pixels wide and this high."""

    path = Path(tempfile.mkdtemp()) / f"photo-{height}.png"
    Image.new(mode="RGB", size=(1000, height), color=(170, 120, 80)).save(path)

    return str(path)


def _event(action: str, *target_list: str, at: float = 0.0, **fields) -> dict:
    return {"action": action, "targets": list(target_list), "at": at, **fields}


def _make_case(tool: str, data: dict, event_list: list, time: float, face_list: list | None = None) -> dict:
    """Give me a probe case of the tall frame, drawn with one picture for a frame instead of a shutter's many."""

    case = page_probe.make_case(tool, data, event_list, READ_STATE, time=time, resolution=page_probe.TALL)
    case["timeline"]["layoutOnly"] = True
    source_list = [data["src"]] if "src" in data else [one["src"] for one in data.get("photos", data.get("frames", []))]
    case["timeline"]["data"]["photo_faces"] = [{"src": source, "faces": face_list or []} for source in source_list]

    return case


def _list_texts(state: dict) -> list[str]:
    return [word["id"] for word in state["wordList"]]


def _is_inside(word: dict) -> bool:
    return word["left"] >= SIDE_MARGIN - 1 and word["right"] <= FRAME_WIDTH - SIDE_MARGIN + 1 and word["bottom"] <= LOWEST_LINE


def _find_error(case: dict) -> str:
    [result] = page_probe.probe_results([case])

    return str(result.get("error"))


def test_each_poker_contract_and_its_example_hold_together():
    contract_dict = web_template_contract_service.load_web_template_contracts()
    for tool in POKER_TOOL_LIST:
        contract = contract_dict[tool]
        report = ValidationReport(subject=tool)
        web_template_contract_service.check_scene(template=tool, scene_data=contract.example["data"], events=contract.example["events"], report=report)
        harness.check(f"{tool}: the example passes its own contract", report.ok, str(report.as_dict()))
        harness.check(f"{tool}: its photos come with the faces found on them", tool == "poker_roles" or tool in photo_face_service.FACE_READING_TOOLS)


def test_a_name_stands_on_its_plate_only_once_it_is_said_and_never_over_a_face():
    """Integration: the plate waits for its word, stands inside the safe frame, leaves with its photo, and a face as low as the plate is refused."""

    data = {"photos": [{"id": "young", "src": _write_photo(1400), "caption": "Ada Example"}, {"id": "later", "src": _write_photo(1401)}]}
    event_list = [(1, _event("show", "young")), (1, _event("caption", "young", at=0.5)), (3, _event("show", "later"))]
    [before, rest, after] = page_probe.probe([_make_case("poker_photo", data, event_list, time) for time in (1.3, 4.0, 8.8)])
    harness.check("no name stands before its word", _list_texts(before) == [], str(before["wordList"]))
    harness.check("the name stands once it is said", _list_texts(rest) == ["Ada Example"],str(rest["wordList"]))
    harness.check("it stands inside what a phone shows", all(_is_inside(word) for word in rest["wordList"]), str(rest["wordList"]))
    harness.check("the next photo stands with no name", after["photoId"] == "later" and _list_texts(after) == [], str(after))
    error = _find_error(_make_case("poker_photo", data, event_list, 4.0, [LOW_FACE]))
    harness.check("a face where the plate stands is refused", "would stand on a face" in error, error)


def test_a_face_behind_the_plate_beside_a_short_name_is_refused_defect():
    # Defect: a plate with a short name lay over a face beside the letters, and no check refused it, since only the letters' box was compared.
    # Fix: the whole plate, or the whole card a quote is written on, is compared with the faces of the photo behind it.
    data = {"photos": [{"id": "young", "src": _write_photo(1400), "caption": "Al"}]}
    event_list = [(1, _event("show", "young")), (1, _event("caption", "young", at=0.5))]
    error = _find_error(_make_case("poker_photo", data, event_list, 4.0, [SIDE_FACE]))
    harness.check("a face behind the plate's end is refused", "would stand on a face" in error, error)
    [rest] = page_probe.probe([_make_case("poker_photo", data, event_list, 4.0, [HIGH_FACE])])
    harness.check("a face over the plate is taken", _list_texts(rest) == ["Al"], str(rest["wordList"]))


def test_the_free_place_needs_its_four_moves_in_time():
    """Integration: the person's photo is what the viewer sees once the card has turned over, and a move that comes too soon is refused."""

    data = {"src": _write_photo(1400)}
    event_list = [(1, _event("come", at=0.1)), (1, _event("leave", at=0.85)), (2, _event("take", at=0.4)), (3, _event("turn", at=0.1))]
    [before, end] = page_probe.probe([_make_case("poker_place", data, event_list, time) for time in (6.0, 9.0)])
    harness.check("the photo shows only after the turn", before["photoId"] is None and end["photoId"] is not None, f"{before} {end}")
    error = _find_error(_make_case("poker_place", data, [*event_list[:2], (2, _event("take")), event_list[3]], 1.0))
    harness.check("a card that would go into a place not yet free is refused", "`take` comes" in error and "later" in error, error)
    error = _find_error(_make_case("poker_place", data, event_list[:3], 1.0))
    harness.check("a scene with no turn is refused", "no `turn` event" in error, error)


def test_the_rivals_name_stands_before_its_towers_and_off_the_persons_card():
    data = {"src": _write_photo(1400), "rival": "Example Studio"}
    event_list = [(1, _event("rival", at=0.1)), (2, _event("take")), (3, _event("win"))]
    face = {"x": 0.2, "y": 0.05, "w": 0.6, "h": 0.5}
    [before, rest, end] = page_probe.probe([_make_case("poker_bet", data, event_list, time, [face]) for time in (0.6, 2.5, 9.0)])
    harness.check("no name stands before its word", _list_texts(before) == [], str(before["wordList"]))
    harness.check("the rival's name stands from its word to the end", _list_texts(rest) == _list_texts(end) == ["EXAMPLE STUDIO"], f"{rest['wordList']} {end['wordList']}")
    harness.check("it stands inside what a phone shows", all(_is_inside(word) for word in rest["wordList"] + end["wordList"]), str(end["wordList"]))
    [person_face] = end["faceList"]
    harness.check("the person's face stands under the name and over the subtitles", person_face["top"] > end["wordList"][0]["bottom"] and person_face["bottom"] < LOWEST_LINE,
                  f"{person_face} {end['wordList']}")
    error = _find_error(_make_case("poker_bet", data, [(1, _event("rival")), (1, _event("take", at=0.2))], 1.0))
    harness.check("two moves too close together are refused", "one hand needs" in error, error)
    error = _find_error(_make_case("poker_bet", data, [(1, _event("take"))], 1.0))
    harness.check("towers nobody names are refused", "no `rival` event" in error, error)


def test_a_quote_comes_line_by_line_and_stays_inside_the_safe_frame():
    """Integration: nothing of the quote before its event, and at the end every word of it, of a short one and of the longest."""

    text_list = ["Be bold.", "I never learned to stand still, and I never wanted to.",
                 "I never learned to stand still, and I never wanted to, because the ones who stand still are the ones who are asked to leave when the music ends."]
    event_list = [(1, _event("show", at=0.6, seconds=2))]
    case_list = [_make_case("poker_quote", {"src": _write_photo(1400), "text": text}, event_list, time) for text in text_list for time in (1.6, 8.5)]
    result_list = page_probe.probe(case_list)
    for number, text in enumerate(text_list):
        before, end = result_list[2 * number], result_list[2 * number + 1]
        harness.check(f"{len(text)} letters: no word stands before the event", before["wordList"] == [], str(before["wordList"]))
        harness.check(f"{len(text)} letters: every word stands at the end", " ".join(_list_texts(end)) == f"“{text}”", str(_list_texts(end)))
        harness.check(f"{len(text)} letters: they stand inside the safe frame", all(_is_inside(word) for word in end["wordList"]), str(end["wordList"]))


def test_the_farewell_shows_the_name_and_the_years_and_then_the_next_photo():
    data = {"src": _write_photo(1400), "name": "Ada Example", "born": 1931, "died": 2019, "photos": [{"id": "friend", "src": _write_photo(1401)}]}
    event_list = [(1, _event("remember", at=0.5)), (3, _event("show", "friend"))]
    [before, rest, end] = page_probe.probe([_make_case("poker_farewell", data, event_list, time) for time in (1.3, 5.0, 9.0)])
    harness.check("the name does not stand before the words of the death", _list_texts(before) == [], str(before["wordList"]))
    harness.check("the name and both years stand after them", _list_texts(rest) == ["Ada Example", "1931 – 2019"], str(rest["wordList"]))
    harness.check("they stand inside what a phone shows", all(_is_inside(word) for word in rest["wordList"]), str(rest["wordList"]))
    harness.check("the next photo stands alone", end["photoId"] == "friend" and _list_texts(end) == [], str(end))
    error = _find_error(_make_case("poker_farewell", data, [event_list[0], (2, _event("show", "friend"))], 5.0))
    harness.check("a photo that comes before the years could be read is refused", "could be read" in error, error)


def test_the_name_and_the_years_on_the_farewells_plate_do_not_overlap_defect():
    # Defect: the build refused a farewell after its drawing, since the page's copy of the plate's letters was taller than the drawn
    # letters, so the name lay over the years. Fix: the farewell's copy is as flat as the drawn letters.
    data = {"src": _write_photo(1400), "name": "James Garner", "born": 1928, "died": 2014}
    case = _make_case("poker_farewell", data, [(1, _event("remember", at=0.1))], 5.0)
    finding_list = page_probe.find_scene_check_findings(timeline=case["timeline"], style=case["style"])
    overlap_list = [str(finding) for finding in finding_list if finding.code in ("TEXT_OVERLAP", "TEXT_TOO_SMALL")]
    harness.check("the build's scene check finds no line over another and none too small", overlap_list == [], str(overlap_list)[:600])
