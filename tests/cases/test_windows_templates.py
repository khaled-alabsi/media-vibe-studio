"""The lit windows look's web templates (`windows_roles`, `windows_photo`, `windows_door`, `windows_quote`, `windows_farewell`), read off the
drawn pages: a name, a year and a quote stand only once their word is said, inside the band a phone leaves and off every face, a face the
window's wood would cross is refused, and so is a move that comes too soon. The contract case needs no page."""

import tempfile
from functools import lru_cache
from pathlib import Path

from PIL import Image

from support import harness
from support import page_probe

from models.validation_report import ValidationReport
from services import photo_face_service
from services import web_template_contract_service

WINDOW_TOOL_LIST = ["windows_roles", "windows_photo", "windows_door", "windows_quote", "windows_farewell"]
PHOTOLESS_TOOLS = ("windows_roles", "windows_door")            # they show no photo of a person
SIDE_MARGIN = 120                                              # what a phone's player cuts off each side of a tall video (constitution rule 8)
HIGHEST_LINE = 240                                             # no word stands above it
LOWEST_LINE = 1500                                             # and the subtitles' and buttons' room starts here
FRAME_WIDTH = 1080
UPPER_FACE = {"x": 0.3, "y": 0.1, "w": 0.4, "h": 0.3}          # a face in the photo's upper half, as the tools ask for it
LARGE_FACE = {"x": 0.02, "y": 0.05, "w": 0.96, "h": 0.8}       # a face as large as the photo, which the wood would cross
READ_STATE = "return window.windowsState;"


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
    source_list = [data["src"]] if "src" in data else [one["src"] for one in data.get("photos", [])]
    case["timeline"]["data"]["photo_faces"] = [{"src": source, "faces": [UPPER_FACE] if face_list is None else face_list} for source in source_list]

    return case


def _list_texts(state: dict) -> list[str]:
    return [word["id"] for word in state["wordList"]]


def _is_inside(word: dict) -> bool:
    return word["left"] >= SIDE_MARGIN - 1 and word["right"] <= FRAME_WIDTH - SIDE_MARGIN + 1 and word["top"] >= HIGHEST_LINE and word["bottom"] <= LOWEST_LINE


def _find_error(case: dict) -> str:
    [result] = page_probe.probe_results([case])

    return str(result.get("error"))


def test_each_window_contract_and_its_example_hold_together():
    contract_dict = web_template_contract_service.load_web_template_contracts()
    for tool in WINDOW_TOOL_LIST:
        contract = contract_dict[tool]
        report = ValidationReport(subject=tool)
        web_template_contract_service.check_scene(template=tool, scene_data=contract.example["data"], events=contract.example["events"], report=report)
        harness.check(f"{tool}: the example passes its own contract", report.ok, str(report.as_dict()))
        harness.check(f"{tool}: a photo of a person comes with the faces found on it", tool in PHOTOLESS_TOOLS or tool in photo_face_service.FACE_READING_TOOLS)


def test_a_name_stands_over_its_window_only_once_it_is_said_and_the_wood_crosses_no_face():
    """Integration: the plate waits for its word, stands inside the safe frame and leaves with its photo; a face the wood would cross is refused."""

    data = {"photos": [{"id": "young", "src": _write_photo(1400), "caption": "Ada Example"}, {"id": "later", "src": _write_photo(1401)}]}
    event_list = [(1, _event("show", "young")), (1, _event("caption", "young", at=0.5)), (3, _event("show", "later"))]
    [before, rest, after] = page_probe.probe([_make_case("windows_photo", data, event_list, time) for time in (1.2, 4.0, 8.8)])
    harness.check("no name stands before its word", _list_texts(before) == [], str(before["wordList"]))
    harness.check("the name stands once it is said", _list_texts(rest) == ["ADA EXAMPLE"], str(rest["wordList"]))
    harness.check("it stands inside what a phone shows", all(_is_inside(word) for word in rest["wordList"]), str(rest["wordList"]))
    harness.check("the next photo stands with no name", after["photoId"] == "later" and _list_texts(after) == [], str(after))
    error = _find_error(_make_case("windows_photo", data, event_list, 4.0, [LARGE_FACE]))
    harness.check("a face the window's wood would cross is refused", "wood would cross the face" in error, error)


def test_the_door_shuts_between_the_familys_light_and_its_dark():
    """Integration: the year stands from its word to the end, and a scene in which nobody leaves or the moves come in another order is refused."""

    event_list = [(1, _event("year", at=0.4)), (2, _event("home")), (3, _event("shut")), (3, _event("dark", at=0.7))]
    [before, end] = page_probe.probe([_make_case("windows_door", {"year": 1931}, event_list, time) for time in (0.5, 9.0)])
    harness.check("no year stands before its word", _list_texts(before) == [], str(before["wordList"]))
    harness.check("the year stands to the scene's end, inside what a phone shows", _list_texts(end) == ["1931"] and all(_is_inside(word) for word in end["wordList"]), str(end["wordList"]))
    error = _find_error(_make_case("windows_door", {"year": 1931}, event_list[:2], 1.0))
    harness.check("a scene with no `shut` is refused", "no `shut` event" in error, error)
    error = _find_error(_make_case("windows_door", {}, [(1, _event("dark")), (2, _event("shut"))], 1.0))
    harness.check("a window that goes dark before the door shuts is refused", "`dark` comes" in error, error)


def test_a_quote_comes_line_by_line_on_the_lower_pane():
    """Integration: nothing of the quote before its event, and at the end every word of it, of a short one and of the longest."""

    text_list = ["Be bold.", "I never learned to stand still, and I never wanted to.",
                 "I never learned to stand still, and I never wanted to, because the ones who stand still are asked to leave when the music ends."]
    event_list = [(1, _event("show", at=0.6, seconds=2))]
    case_list = [_make_case("windows_quote", {"src": _write_photo(1400), "text": text}, event_list, time) for text in text_list for time in (1.6, 8.5)]
    result_list = page_probe.probe(case_list)
    for number, text in enumerate(text_list):
        before, end = result_list[2 * number], result_list[2 * number + 1]
        harness.check(f"{len(text)} letters: no word stands before the event", before["wordList"] == [], str(before["wordList"]))
        harness.check(f"{len(text)} letters: every word stands at the end", " ".join(_list_texts(end)) == f"“{text}”", str(_list_texts(end)))
        harness.check(f"{len(text)} letters: they stand inside the safe frame", all(_is_inside(word) for word in end["wordList"]), str(end["wordList"]))
        harness.check(f"{len(text)} letters: the face stands over them", end["faceList"][0]["bottom"] < end["wordList"][0]["top"], str(end))


def test_the_farewell_shows_the_name_and_the_years_and_then_the_next_window():
    data = {"src": _write_photo(1400), "name": "Ada Example", "born": 1931, "died": 2019, "photos": [{"id": "friend", "src": _write_photo(1401)}]}
    event_list = [(1, _event("remember", at=0.1)), (3, _event("show", "friend"))]
    [before, rest, end] = page_probe.probe([_make_case("windows_farewell", data, event_list, time) for time in (2.0, 5.0, 9.0)])
    harness.check("the name does not stand while the windows go dark", _list_texts(before) == [], str(before["wordList"]))
    harness.check("the name and both years stand after them", _list_texts(rest) == ["ADA EXAMPLE", "1931 – 2019"], str(rest["wordList"]))
    harness.check("they stand inside what a phone shows", all(_is_inside(word) for word in rest["wordList"]), str(rest["wordList"]))
    harness.check("the next photo stands alone", end["photoId"] == "friend" and _list_texts(end) == [], str(end))
    error = _find_error(_make_case("windows_farewell", data, [event_list[0], (2, _event("show", "friend"))], 5.0))
    harness.check("a photo that comes before the years could be read is refused", "could be read" in error, error)


def test_the_name_and_the_years_on_the_plate_do_not_overlap_defect():
    # Defect: the build refused every farewell, since the page's copy of the plate's letters was taller than the letters seen from
    # below, so the name lay over the years. Fix: the copy is as flat as the drawn letters.
    data = {"src": _write_photo(1400), "name": "Ada Example", "born": 1931, "died": 2019}
    case = _make_case("windows_farewell", data, [(1, _event("remember", at=0.1))], 5.0)
    finding_list = page_probe.find_scene_check_findings(timeline=case["timeline"], style=case["style"])
    overlap_list = [str(finding) for finding in finding_list if finding.code in ("TEXT_OVERLAP", "TEXT_TOO_SMALL")]
    harness.check("the build's scene check finds no line over another and none too small", overlap_list == [], str(overlap_list)[:600])
