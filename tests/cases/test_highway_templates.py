"""The highway look's web templates (`highway_roles`, `highway_photo`, `highway_life`, `highway_quote`, `highway_farewell`), read off the drawn
pages: a year, a name and a quote stand only once their word is said, inside the band a phone leaves and off every face, and the ride rests
before each billboard. The contract case needs no page."""

import tempfile
from functools import lru_cache
from pathlib import Path

from PIL import Image

from support import harness
from support import page_probe

from models.validation_report import ValidationReport
from services import photo_face_service
from services import web_template_contract_service

HIGHWAY_TOOL_LIST = ["highway_roles", "highway_photo", "highway_life", "highway_quote", "highway_farewell"]
SIDE_MARGIN = 120                                              # what a phone's player cuts off each side of a tall video (constitution rule 8)
LOWEST_LINE = 1500                                             # and the subtitles' and buttons' room starts here
FRAME_WIDTH = 1080
LEFT_LOW_FACE = {"x": 0.05, "y": 0.5, "w": 0.4, "h": 0.4}      # where the shield stands when nobody is there
READ_STATE = "return window.highwayState;"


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
    source_list = [data["src"]] if "src" in data else [one["src"] for one in data.get("photos", data.get("frames", [])) if "src" in one]
    case["timeline"]["data"]["photo_faces"] = [{"src": source, "faces": face_list or []} for source in source_list]

    return case


def _list_texts(state: dict) -> list[str]:
    return [word["id"] for word in state["wordList"]]


def _is_inside(word: dict) -> bool:
    return word["left"] >= SIDE_MARGIN - 1 and word["right"] <= FRAME_WIDTH - SIDE_MARGIN + 1


def _make_life() -> dict:
    return {"frames": [{"id": "farm", "src": _write_photo(1220), "year": 1931, "caption": "Santa Example"}, {"id": "stage", "src": _write_photo(1221), "year": 1958}]}


def test_each_highway_contract_and_its_example_hold_together():
    contract_dict = web_template_contract_service.load_web_template_contracts()
    for tool in HIGHWAY_TOOL_LIST:
        contract = contract_dict[tool]
        report = ValidationReport(subject=tool)
        web_template_contract_service.check_scene(template=tool, scene_data=contract.example["data"], events=contract.example["events"], report=report)
        harness.check(f"{tool}: the example passes its own contract", report.ok, str(report.as_dict()))
        harness.check(f"{tool}: its photos come with the faces found on them", tool == "highway_roles" or tool in photo_face_service.FACE_READING_TOOLS)


def test_a_year_and_a_place_stand_only_once_they_are_said_and_keep_off_a_face():
    """Integration: the first event's year waits for its word, both stand inside the side band, and the shield goes to the side with no face."""

    event_list = [(1, _event("show", "farm", at=0.5)), (2, _event("caption", "farm")), (3, _event("show", "stage"))]
    case_list = [_make_case("highway_life", _make_life(), event_list, time, face_list) for time, face_list in ((1.4, []), (5.0, []), (5.0, [LEFT_LOW_FACE]), (8.6, []))]
    [before, rest, beside_face, after] = page_probe.probe(case_list)
    harness.check("no year and no place stand before their words", _list_texts(before) == [], str(before["wordList"]))
    harness.check("both stand once they are said", sorted(_list_texts(rest)) == ["1931", "Santa Example"], str(rest["wordList"]))
    harness.check("both stand inside what a phone shows", all(_is_inside(word) for word in rest["wordList"]), str(rest["wordList"]))
    [year] = [word for word in rest["wordList"] if word["id"] == "1931"]
    harness.check("the year stands above the subtitles", year["bottom"] <= LOWEST_LINE, str(year))
    [face] = beside_face["faceList"]
    [moved_year] = [word for word in beside_face["wordList"] if word["id"] == "1931"]
    harness.check("the year goes to the side where no face is", moved_year["left"] > face["right"] and year["right"] < FRAME_WIDTH / 2, f"{moved_year} {face}")
    harness.check("the ride rests before the next event, with its year alone", after["photoId"] == "stage" and _list_texts(after) == ["1958"], str(after))


def test_a_billboard_named_too_soon_after_the_one_before_is_refused():
    event_list = [(1, _event("show", "farm")), (1, _event("show", "stage", at=0.2))]
    [result] = page_probe.probe_results([_make_case("highway_life", _make_life(), event_list, 2.0)])
    harness.check("the page says which photo comes too soon", "too soon" in str(result.get("error")) and "stage" in str(result.get("error")), str(result))


def test_a_quote_comes_line_by_line_and_stays_inside_the_safe_frame():
    """Integration: nothing of the quote before its event, and at the end every word of it, of a short one and of the longest."""

    text_list = ["Be bold.", "I never learned to stand still, and I never wanted to.",
                 "I never learned to stand still, and I never wanted to, because the ones who stand still are the ones who are asked to leave when the music ends."]
    event_list = [(1, _event("show", at=0.6, seconds=2))]
    case_list = [_make_case("highway_quote", {"src": _write_photo(1220), "text": text}, event_list, time) for text in text_list for time in (1.6, 8.5)]
    result_list = page_probe.probe(case_list)
    for number, text in enumerate(text_list):
        before, end = result_list[2 * number], result_list[2 * number + 1]
        harness.check(f"{len(text)} letters: no word stands before the event", before["wordList"] == [], str(before["wordList"]))
        harness.check(f"{len(text)} letters: every word stands at the end", " ".join(_list_texts(end)) == f"“{text}”", str(_list_texts(end)))
        harness.check(f"{len(text)} letters: they stand inside the safe frame", all(_is_inside(word) and word["bottom"] <= LOWEST_LINE for word in end["wordList"]), str(end["wordList"]))


def test_the_farewell_shows_the_name_and_the_years_and_then_the_ride_goes_on():
    data = {"src": _write_photo(1220), "name": "Ada Example", "born": 1931, "died": 2019}
    event_list = [(1, _event("remember", at=0.5))]
    [before, rest, end] = page_probe.probe([_make_case("highway_farewell", data, event_list, time) for time in (1.3, 5.0, 9.4)])
    harness.check("the name does not stand before the words of the death", _list_texts(before) == [], str(before["wordList"]))
    harness.check("the name and both years stand after them", "Ada Example" in _list_texts(rest) and any("1931" in text and "2019" in text for text in _list_texts(rest)), str(rest["wordList"]))
    harness.check("they stand inside what a phone shows", all(_is_inside(word) for word in rest["wordList"]), str(rest["wordList"]))
    harness.check("at the end the ride has gone on", end["isLeaving"] and end["photoId"] is None, str(end))
    harness.check("no word is read off a billboard the ride has left", _list_texts(end) == [], str(end["wordList"]))


def test_the_years_never_lie_on_a_face():
    data = {"src": _write_photo(1220), "name": "Ada Example", "born": 1931, "died": 2019}
    [result] = page_probe.probe_results([_make_case("highway_farewell", data, [(1, _event("remember", at=0.5))], 5.0, [{"x": 0.1, "y": 0.3, "w": 0.8, "h": 0.65}])])
    harness.check("a face as low as the plate on both sides is refused", "would lie on a face" in str(result.get("error")), str(result))


def test_a_sign_with_neither_a_thing_nor_a_drawing_is_refused():
    data = {"frames": [{"id": "reporter", "thing": "camera"}, {"id": "coach", "thing": "ball"}, {"id": "driver", "thing": "bus"}, {"id": "nobody"}]}
    [result] = page_probe.probe_results([_make_case("highway_roles", data, [(1, _event("run"))], 1.0)])
    harness.check("the page names the empty sign", "nobody" in str(result.get("error")), str(result))
