"""The letters look's web templates (`letter_quote`, `letter_table`), read off the drawn pages: the person's words come up on the letter while they are
spoken, each thing lies open at its word and inside the picture, the post falls and is taken away, and a plan the desk cannot follow is refused by
name. The contract and list cases need no page."""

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

LETTER_TOOL_LIST = ["letter_quote", "letter_table"]
SUBTITLE_TOP = 1660                                            # the subtitles of a tall video stand under this line, so what lies open ends over it
FACE = {"x": 0.35, "y": 0.2, "w": 0.3, "h": 0.2}
QUOTE = "How can I laugh when my heart is breaking, and make others smile when the tears are in my eyes?"
NEWS = "COME HOME AT ONCE. THE SHOW IS YOURS."
READ_STATE = "return window.letterState;"


@lru_cache(maxsize=None)
def _write_photo(width: int = 1080, height: int = 1620) -> str:
    """Give me the path of a plain grey picture."""

    path = Path(tempfile.mkdtemp()) / f"photo-{width}-{height}.png"
    Image.new(mode="RGB", size=(width, height), color=(90, 90, 90)).save(path)

    return str(path)


def _event(animation: int, action: str, *target_list: str, at: float = 0.0) -> tuple[int, dict]:
    return animation, {"action": action, "targets": list(target_list), "at": at}


def _make_case(tool: str, data: dict, event_list: list[tuple[int, dict]], time: float = page_probe.LATE) -> dict:
    """Give me a probe case of the tall frame, drawn in the quick way the layout checks use."""

    case = page_probe.make_case(tool, data, event_list, READ_STATE, time=time, resolution=page_probe.TALL)
    source_list = [data.get("src"), *[thing.get("src") for thing in data.get("things", [])]]
    case["timeline"]["data"]["photo_faces"] = [{"src": source, "faces": [FACE]} for source in dict.fromkeys(filter(None, source_list))]
    case["timeline"]["layoutOnly"] = True

    return case


def _make_table(**extra: int) -> dict:
    photo_list = [{"id": name, "kind": "photo", "src": _write_photo()} for name in ("father", "son")]

    return {"things": [*photo_list, {"id": "news", "kind": "telegram", "words": NEWS}], **extra}


def test_each_letter_contract_holds_and_every_list_knows_its_tool():
    contract_dict = web_template_contract_service.load_web_template_contracts()
    render = config.settings.render
    for tool in LETTER_TOOL_LIST:
        contract = contract_dict[tool]
        report = ValidationReport(subject=tool)
        web_template_contract_service.check_scene(template=tool, scene_data=contract.example["data"], events=contract.example["events"], report=report)
        harness.check(f"{tool}: the example passes its own contract", report.ok, str(report.as_dict()))
        harness.check(f"{tool}: its photos come with the faces found on them", tool in photo_face_service.FACE_READING_TOOLS)
        harness.check(f"{tool}: it is offered in a tall video alone and with no headline",
                      tool in render.tall_templates and tool in render.tall_only_templates and tool in render.no_headline_templates)
    harness.check("the words on the letter need no subtitles over them", "letter_quote" in finalize_run_node.WORD_WRITING_TEMPLATES)
    harness.check("the desk of the story does not write what the voice says, so the subtitles stay", "letter_table" not in finalize_run_node.WORD_WRITING_TEMPLATES)
    harness.check("the ink follows the voice", "letter_quote" in timeline_compile_service.SPOKEN_WORD_TEMPLATES)
    harness.check("the ink changes the picture all the while", "letter_quote" in unchanged_picture_service.ALWAYS_CHANGING_TOOLS)
    harness.check("the still letter at the end is no second quotation", "letter_quote" in quote_face_service.OPENING_QUOTATION_TOOLS)


def test_the_words_come_up_on_the_letter_while_they_are_spoken():
    data = {"src": _write_photo(), "words": QUOTE}
    [first, middle, last] = page_probe.probe([_make_case("letter_quote", data, [_event(1, "write")], time=time) for time in (0.0, 4.5, 8.9)])
    harness.check("the words come up one after the other", first["writtenCount"] <= 1 < middle["writtenCount"] < last["writtenCount"] == last["wordCount"], str(middle)[:300])
    harness.check("the whole quotation stands on the letter", " ".join(row["text"] for row in last["rowList"]) == QUOTE, str(last["rowList"]))
    harness.check("every line stands inside a phone's picture", all(row["x"] >= 120 and row["x"] + row["width"] <= 960 and row["y"] <= 1500 for row in last["rowList"]), str(last["rowList"]))
    harness.check("the letters are large enough to read", all(row["size"] >= 40 for row in last["rowList"]), str(last["rowList"]))


def test_the_still_letter_holds_every_word_from_its_first_moment():
    data = {"src": _write_photo(), "words": QUOTE, "still": True}
    [first, last] = page_probe.probe([_make_case("letter_quote", data, [_event(1, "write")], time=time) for time in (0.0, 8.0)])
    harness.check("all words stand there at once and nothing changes", first["writtenCount"] == first["wordCount"] and first == last, str(first)[:300])


def test_each_thing_lies_open_at_its_word_and_inside_the_picture():
    event_list = [_event(1, "open", "father"), _event(2, "open", "news", at=0.2), _event(3, "open", "son", at=0.4)]
    state_list = page_probe.probe([_make_case("letter_table", _make_table(), event_list, time=time) for time in (2.4, 6.0, 9.4)])
    harness.check("the things come in the order of the words", [state["shownId"] for state in state_list] == ["father", "news", "son"], str(state_list)[:600])
    harness.check("each one is at rest after its word", not any(state["isMoving"] for state in state_list), str(state_list)[:600])
    for state in state_list:
        box = state["box"] or {"left": -1, "right": 9999, "top": -1, "bottom": 9999}
        harness.check(f"{state['shownId']}: whole inside the picture and over the subtitles", box["left"] > 0 and box["right"] < 1080 and box["top"] > 0 and box["bottom"] < SUBTITLE_TOP, str(box))


def test_the_post_falls_until_the_desk_is_full_and_is_taken_away():
    event_list = [_event(1, "open", "father"), _event(2, "post"), _event(3, "open", "son", at=0.5)]
    [before, falling, full, cleared] = page_probe.probe([_make_case("letter_table", _make_table(post_count=20), event_list, time=time) for time in (2.4, 4.0, 5.9, 9.4)])
    harness.check("no envelope lies there before the word", before["postCount"] == 0, str(before))
    harness.check("the envelopes fall one after the other", 0 < falling["postCount"] < full["postCount"] == 20, str([falling["postCount"], full["postCount"]]))
    harness.check("the next thing finds an empty desk", cleared["postCount"] == 0 and cleared["shownId"] == "son", str(cleared))
    [opening] = page_probe.probe([_make_case("letter_table", _make_table(), [_event(1, "post"), _event(3, "open", "son")], time=0.0)])
    harness.check("a scene that opens with the post shows envelopes from its first moment", opening["postCount"] > 0, str(opening))


def test_a_plan_the_desk_cannot_follow_is_refused_by_name():
    first = _event(1, "open", "father")
    refused_dict = {"the scene opens on an empty desk": ([], "begins with something on the desk"),
                    "a thing goes before it was seen": ([first, _event(1, "open", "son", at=0.4)], "before the next thing comes"),
                    "an envelope is opened twice": ([first, _event(2, "open", "father", at=0.5)], "opened twice"),
                    "the post falls twice": ([first, _event(2, "post"), _event(3, "post", at=0.5)], "falls once")}
    result_list = page_probe.probe_results([_make_case("letter_table", _make_table(), events) for events, _ in refused_dict.values()])
    for (name, (_, word)), result in zip(refused_dict.items(), result_list):
        harness.check(f"{name}: refused by name", word in result.get("error", ""), str(result)[:400])
    bad_dict = {"a tiny photo": ({"id": "father", "kind": "photo", "src": _write_photo(200, 300)}, "too small"),
                "a photo with no picture": ({"id": "father", "kind": "photo"}, "no photo"),
                "a telegram with no words": ({"id": "father", "kind": "telegram"}, "no words")}
    result_list = page_probe.probe_results([_make_case("letter_table", {"things": [thing]}, [first]) for thing, _ in bad_dict.values()])
    for (name, (_, word)), result in zip(bad_dict.items(), result_list):
        harness.check(f"{name}: refused by name", word in result.get("error", ""), str(result)[:400])
