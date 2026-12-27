"""The words in the air look's web templates (`verse_quote`, `verse_desk`, `verse_book`), read off the drawn pages: a word turns red only once it is said, a
written line stays on its paper until its `say`, the lines of a poem rise from the book and stay when it shuts, all of them inside a phone's picture, and a plan
the desk cannot follow is refused by name. The contract and list cases need no page."""

import tempfile
from functools import lru_cache
from pathlib import Path

from PIL import Image

from support import harness
from support import page_probe

import config
from graph.nodes import finalize_run_node
from models.validation_report import ValidationReport
from services import photo_face_service
from services import quote_face_service
from services import timeline_compile_service
from services import unchanged_picture_service
from services import web_template_contract_service

VERSE_TOOL_LIST = ["verse_quote", "verse_desk", "verse_book"]
SUBTITLE_TOP = 1600                                            # the subtitles of a tall video stand under this line, so the words hang over it
SAFE_SIDE = 120                                                # a phone's player can cut this much off each side
FACE = {"x": 0.35, "y": 0.2, "w": 0.3, "h": 0.2}
QUOTE = "In the back of my mind, there was a need to learn how to speak again, just to speak at all."
READ_STATE = "return window.verseState;"


@lru_cache(maxsize=None)
def _write_picture(width: int, height: int) -> str:
    """Give me the path of a plain grey picture."""

    path = Path(tempfile.mkdtemp()) / f"picture-{width}-{height}.png"
    Image.new(mode="RGB", size=(width, height), color=(90, 90, 90)).save(path)

    return str(path)


def _event(animation: int, action: str, at: float = 0.0) -> tuple[int, dict]:
    return animation, {"action": action, "targets": [], "at": at}


def _make_case(tool: str, data: dict, event_list: list[tuple[int, dict]], time: float = page_probe.LATE) -> dict:
    """Give me a probe case of the tall frame, drawn in the quick way the layout checks use."""

    case = page_probe.make_case(tool, data, event_list, READ_STATE, time=time, resolution=page_probe.TALL)
    if data.get("src"):
        case["timeline"]["data"]["photo_faces"] = [{"src": data["src"], "faces": [FACE]}]
    case["timeline"]["layoutOnly"] = True

    return case


def _make_quote(**extra: bool) -> dict:
    return {"src": _write_picture(1080, 1620), "words": QUOTE, **extra}


def _make_poem() -> dict:
    return {"place": "class", "title": ["Ode to", "Grapefruit"], "lines": ["... and my belly", "full of grapefruit."], "grapefruit": True}


def _make_book() -> dict:
    return {"lines": ["By the shores", "of Gitche Gumee,", "By the shining", "Big-Sea-Water,"], "rest": ["Stood the wigwam of Nokomis,"]}


def _check_rows(name: str, row_list: list[dict]) -> None:
    """Check that every line stands whole inside a phone's picture and over the subtitles."""

    for row in row_list:
        harness.check(f"{name}: \"{row['text']}\" stands clear of the edges and the subtitles",
                      row["x"] >= SAFE_SIDE and row["x"] + row["width"] <= 1080 - SAFE_SIDE and row["y"] - row["size"] > 0 and row["y"] <= SUBTITLE_TOP, str(row))


def test_each_verse_contract_holds_and_every_list_knows_its_tool():
    contract_dict = web_template_contract_service.load_web_template_contracts()
    render = config.settings.render
    for tool in VERSE_TOOL_LIST:
        contract = contract_dict[tool]
        report = ValidationReport(subject=tool)
        web_template_contract_service.check_scene(template=tool, scene_data=contract.example["data"], events=contract.example["events"], report=report)
        harness.check(f"{tool}: the example passes its own contract", report.ok, str(report.as_dict()))
        harness.check(f"{tool}: it is offered in a tall video alone and with no headline",
                      tool in render.tall_templates and tool in render.tall_only_templates and tool in render.no_headline_templates)
    harness.check("the photo comes with the face found on it", "verse_quote" in photo_face_service.FACE_READING_TOOLS)
    harness.check("the words on the paper need no subtitles over them", "verse_quote" in finalize_run_node.WORD_WRITING_TEMPLATES)
    harness.check("the desk and the book do not write what the voice says, so the subtitles stay", not {"verse_desk", "verse_book"} & finalize_run_node.WORD_WRITING_TEMPLATES)
    harness.check("the words follow the voice", "verse_quote" in timeline_compile_service.SPOKEN_WORD_TEMPLATES)
    harness.check("the words change the picture all the while", "verse_quote" in unchanged_picture_service.ALWAYS_CHANGING_TOOLS)
    harness.check("the words at the end are no second quotation", "verse_quote" in quote_face_service.OPENING_QUOTATION_TOOLS)


def test_the_words_come_up_on_the_paper_while_they_are_spoken():
    [first, middle, last] = page_probe.probe([_make_case("verse_quote", _make_quote(), [_event(1, "write")], time=time) for time in (0.0, 4.5, 8.9)])
    harness.check("the words come up one after the other", first["writtenCount"] <= 1 < middle["writtenCount"] < last["writtenCount"] == last["wordCount"], str(middle)[:300])
    harness.check("the whole quotation stands on the paper", " ".join(row["text"] for row in last["rowList"]) == f"“{QUOTE}”", str(last["rowList"]))
    _check_rows(name="the paper", row_list=last["rowList"])
    harness.check("the letters are large enough to read", all(row["size"] >= 60 for row in last["rowList"]), str(last["rowList"]))
    [face] = last["faceList"]
    harness.check("the face is whole on the print", face["left"] >= 0 and face["right"] <= 1080 and face["top"] >= 0 and face["bottom"] < min(row["y"] - row["size"] for row in last["rowList"]), str(face))


def test_the_paper_at_the_end_holds_every_word_from_its_first_moment():
    [first] = page_probe.probe([_make_case("verse_quote", _make_quote(still=True), [_event(1, "write")], time=0.0)])
    harness.check("all words stand there at once", first["writtenCount"] == first["wordCount"], str(first)[:300])


def test_written_words_stay_on_the_paper_until_they_are_said():
    event_list = [_event(1, "look"), _event(2, "face"), _event(2, "say", at=0.3)]
    [before, after] = page_probe.probe([_make_case("verse_desk", _make_poem(), event_list, time=time) for time in (3.0, 9.9)])
    harness.check("nothing rises before its word", not any(before["liftList"]) and before["view"] == "sheet", str(before)[:300])
    harness.check("then every word is in the air", all(lift == 1 for lift in after["liftList"]) and after["view"] == "room", str(after)[:300])
    _check_rows(name="the class", row_list=after["rowList"])


def test_the_answers_are_written_one_word_after_the_other_and_nobody_says_them():
    data = {"place": "window", "title": ["James"], "lines": ["My answers:", "1."]}
    [first, last] = page_probe.probe([_make_case("verse_desk", data, [_event(1, "write", at=0.3)], time=time) for time in (0.1, 9.0)])
    harness.check("the paper is empty before the pencil writes", first["written"] == 0, str(first)[:300])
    harness.check("the words stay on the paper", last["written"] == 1 and not any(last["liftList"]), str(last)[:300])


def test_the_lines_of_the_book_rise_and_stay_when_it_shuts():
    event_list = [_event(1, "rise", at=0.1), _event(3, "close", at=0.3)]
    [first, last] = page_probe.probe([_make_case("verse_book", _make_book(), event_list, time=time) for time in (0.1, 9.9)])
    harness.check("the lines are on the page first", not any(first["liftList"]) and first["closed"] == 0, str(first)[:300])
    harness.check("the book is shut and they hang in the air", last["closed"] == 1 and all(lift == 1 for lift in last["liftList"]), str(last)[:300])
    _check_rows(name="the book", row_list=last["rowList"])


def test_the_words_somebody_knows_hang_there_in_the_dark():
    [first, last] = page_probe.probe([_make_case("verse_book", _make_book(), [_event(1, "dark")], time=time) for time in (0.0, 5.0)])
    harness.check("they hang there from the start over the shut book", first["closed"] == 1 and all(lift == 1 for lift in first["liftList"]) and first["night"] == 0, str(first)[:300])
    harness.check("then the daylight is gone", last["night"] == 1, str(last)[:300])


def test_a_plan_the_desk_cannot_follow_is_refused_by_name():
    refused_dict = {"words said before they are written": ("verse_desk", _make_poem(), [_event(1, "write"), _event(1, "say", at=0.5)], "before they are written"),
                    "words with no time to rise": ("verse_desk", _make_poem(), [_event(1, "look"), _event(3, "say", at=0.9)], "to rise from the paper"),
                    "a book shut with nothing risen": ("verse_book", _make_book(), [_event(1, "close")], "no \"rise\""),
                    "a book shut on its words": ("verse_book", _make_book(), [_event(1, "rise"), _event(1, "close", at=0.5)], "to rise from the page")}
    result_list = page_probe.probe_results([_make_case(tool, data, event_list) for tool, data, event_list, _ in refused_dict.values()])
    for (name, (_, _, _, word)), result in zip(refused_dict.items(), result_list):
        harness.check(f"{name}: refused by name", word in result.get("error", ""), str(result)[:400])
