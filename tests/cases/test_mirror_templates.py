"""The dressing room mirror look's web templates (`mirror_quote`, `mirror_table`), read off the drawn pages: the person's words are written on the
glass while they are spoken, each swing brings the photo of its word, the bulbs come on and go out at their words, and a plan the mirror cannot
follow is refused by name. The contract and list cases need no page."""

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

MIRROR_TOOL_LIST = ["mirror_quote", "mirror_table"]
SUBTITLE_TOP = 1660                                            # the subtitles of a tall video stand under this line, so the mirror ends over it
FACE = {"x": 0.35, "y": 0.2, "w": 0.3, "h": 0.2}
QUOTE = "I wanted to remind people that the lowest types of humanity may have within them the capacity for supreme self-sacrifice."
READ_STATE = "return window.mirrorState;"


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
    source_list = [data.get("src"), *[photo["src"] for photo in data.get("photos", [])]]
    case["timeline"]["data"]["photo_faces"] = [{"src": source, "faces": [FACE]} for source in dict.fromkeys(filter(None, source_list))]
    case["timeline"]["layoutOnly"] = True

    return case


def _make_table(**extra: bool) -> dict:
    return {"photos": [{"id": name, "src": _write_photo()} for name in ("young", "clown", "old")], **extra}


def test_each_mirror_contract_holds_and_every_list_knows_its_tool():
    contract_dict = web_template_contract_service.load_web_template_contracts()
    render = config.settings.render
    for tool in MIRROR_TOOL_LIST:
        contract = contract_dict[tool]
        report = ValidationReport(subject=tool)
        web_template_contract_service.check_scene(template=tool, scene_data=contract.example["data"], events=contract.example["events"], report=report)
        harness.check(f"{tool}: the example passes its own contract", report.ok, str(report.as_dict()))
        harness.check(f"{tool}: its photos come with the faces found on them", tool in photo_face_service.FACE_READING_TOOLS)
        harness.check(f"{tool}: it is offered in a tall video alone and with no headline",
                      tool in render.tall_templates and tool in render.tall_only_templates and tool in render.no_headline_templates)
    harness.check("the words on the glass need no subtitles over them", "mirror_quote" in finalize_run_node.WORD_WRITING_TEMPLATES)
    harness.check("the mirror of the story holds no words, so the subtitles stay", "mirror_table" not in finalize_run_node.WORD_WRITING_TEMPLATES)
    harness.check("the greasepaint follows the voice", "mirror_quote" in timeline_compile_service.SPOKEN_WORD_TEMPLATES)
    harness.check("the greasepaint changes the picture all the while", "mirror_quote" in unchanged_picture_service.ALWAYS_CHANGING_TOOLS)
    harness.check("the still mirror at the end is no second quotation", "mirror_quote" in quote_face_service.OPENING_QUOTATION_TOOLS)


def test_the_words_are_written_on_the_glass_while_they_are_spoken():
    data = {"src": _write_photo(), "words": QUOTE}
    [first, middle, last] = page_probe.probe([_make_case("mirror_quote", data, [_event(1, "write")], time=time) for time in (0.0, 4.5, 8.9)])
    harness.check("the words are written one after the other", first["writtenCount"] <= 1 < middle["writtenCount"] < last["writtenCount"] == last["wordCount"], str(middle)[:300])
    harness.check("the whole quotation stands on the glass", " ".join(row["text"] for row in last["rowList"]) == QUOTE, str(last["rowList"]))
    harness.check("every line stands inside a phone's picture", all(row["x"] >= 120 and row["x"] + row["width"] <= 960 and row["y"] <= 1500 for row in last["rowList"]), str(last["rowList"]))
    harness.check("the letters are large enough to read", all(row["size"] >= 40 for row in last["rowList"]), str(last["rowList"]))


def test_the_still_mirror_holds_every_word_from_its_first_moment():
    data = {"src": _write_photo(), "words": QUOTE, "still": True}
    [first, last] = page_probe.probe([_make_case("mirror_quote", data, [_event(1, "write")], time=time) for time in (0.0, 8.0)])
    harness.check("all words stand there at once and nothing changes", first["writtenCount"] == first["wordCount"] and first == last, str(first)[:300])


def test_each_swing_brings_its_photo_and_the_empty_glass_nobody():
    event_list = [_event(1, "swing", "young"), _event(1, "swing", "clown", at=0.7), _event(2, "empty", at=0.5), _event(3, "swing", "old", at=0.3)]
    state_list = page_probe.probe([_make_case("mirror_table", _make_table(), event_list, time=time) for time in (0.5, 2.1, 3.2, 5.8, 8.9)])
    harness.check("the photos stand in the glass in the order of the words", [state_list[k]["shownId"] for k in (0, 2, 3, 4)] == ["young", "clown", "empty glass", "old"], str(state_list)[:600])
    harness.check("the mirror moves at the word and rests after it", [state["isMoving"] for state in state_list] == [False, True, False, False, False], str(state_list)[:600])
    harness.check("the frame stands inside the picture and over the subtitles", all(state["frameBox"]["left"] > 0 and state["frameBox"]["right"] < 1080 and state["frameBox"]["top"] > 0
                  and state["frameBox"]["bottom"] < SUBTITLE_TOP for state in state_list), str(state_list)[:900])


def test_the_bulbs_come_on_and_go_out_at_their_words():
    event_list = [_event(1, "swing", "young"), _event(1, "light", at=0.5), _event(2, "dim", at=0.3)]
    [dark, lit, out] = page_probe.probe([_make_case("mirror_table", _make_table(), event_list, time=time) for time in (0.5, 3.5, 9.5)])
    harness.check("dark, lit, and out again", dark["litShare"] == 0 and lit["litShare"] == 1 and out["litShare"] < 0.02, str([dark, lit, out])[:600])
    [burning] = page_probe.probe([_make_case("mirror_table", _make_table(bulbs_lit=True), [_event(1, "swing", "young")], time=0.0)])
    harness.check("they burn from the start when the scene says so", burning["litShare"] == 1, str(burning)[:300])


def test_a_plan_the_mirror_cannot_follow_is_refused_by_name():
    swing = _event(1, "swing", "young")
    refused_dict = {"the scene opens on nobody": ([_event(1, "empty")], "opens on a photo in the glass", {}),
                    "a photo follows itself": ([swing, _event(2, "swing", "young")], "stands in the mirror already", {}),
                    "a swing comes while the mirror swings": ([swing, _event(2, "swing", "clown"), _event(2, "swing", "old", at=0.2)], "still swings", {}),
                    "the bulbs go out in the dark": ([swing, _event(2, "dim")], "are dark already", {}),
                    "the bulbs come on twice": ([swing, _event(2, "light")], "burn already", {"bulbs_lit": True})}
    result_list = page_probe.probe_results([_make_case("mirror_table", _make_table(**extra), events) for events, _, extra in refused_dict.values()])
    for (name, (_, word, _)), result in zip(refused_dict.items(), result_list):
        harness.check(f"{name}: refused by name", word in result.get("error", ""), str(result)[:400])
    tiny_table = {"photos": [{"id": "young", "src": _write_photo(200, 300)}]}
    [tiny] = page_probe.probe_results([_make_case("mirror_table", tiny_table, [swing])])
    harness.check("a tiny photo is refused", "too small" in tiny.get("error", ""), str(tiny)[:300])
