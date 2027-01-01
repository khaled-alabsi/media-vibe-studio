"""The gramophone look's web templates (`gramophone_quote`, `gramophone_table`), read off the drawn pages: the singer's words come up on the sleeve
while they are spoken, each photo stands at its word and inside the picture, the needle's state follows the story, and a plan the gramophone cannot
follow is refused by name. The contract, list and sound cases need no page."""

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
from services import record_player_sound_service
from services import timeline_compile_service
from services import unchanged_picture_service
from services import web_template_contract_service

GRAMOPHONE_TOOL_LIST = ["gramophone_quote", "gramophone_table"]
SUBTITLE_TOP = 1660                                            # the subtitles of a tall video stand under this line, so what is put down ends over it
FACE = {"x": 0.35, "y": 0.2, "w": 0.3, "h": 0.2}
QUOTE = "How can I laugh when my heart is breaking, and make others smile when the tears are in my eyes?"
RECORD = {"singer": "Harry Lauder", "title_lines": ["Back, Back to Where", "the Heather Grows"], "year": "1917"}
READ_STATE = "return window.gramophoneState;"
VIDEO_SECONDS = 100.0


@lru_cache(maxsize=None)
def _write_photo(width: int = 1080, height: int = 1620) -> str:
    """Give me the path of a plain grey picture."""

    path = Path(tempfile.mkdtemp()) / f"photo-{width}-{height}.png"
    Image.new(mode="RGB", size=(width, height), color=(90, 90, 90)).save(path)

    return str(path)


def _event(animation: int, action: str, *target_list: str, at: float = 0.0) -> tuple[int, dict]:
    return animation, {"action": action, "targets": list(target_list), "at": at}


def _make_case(tool: str, data: dict, event_list: list[tuple[int, dict]], time: float = page_probe.LATE, script: str = READ_STATE) -> dict:
    """Give me a probe case of the tall frame, drawn in the quick way the layout checks use."""

    case = page_probe.make_case(tool, data, event_list, script, time=time, resolution=page_probe.TALL)
    source_list = [data.get("src"), *[thing.get("src") for thing in data.get("things", [])]]
    case["timeline"]["data"]["photo_faces"] = [{"src": source, "faces": [FACE]} for source in dict.fromkeys(filter(None, source_list))]
    case["timeline"]["layoutOnly"] = True

    return case


def _make_table(**extra: bool) -> dict:
    photo_list = [{"id": name, "kind": "photo", "src": _write_photo()} for name in ("father", "son")]

    return {"record": RECORD, "things": [*photo_list, {"id": "news", "kind": "telegram", "lines": ["COME HOME AT ONCE."]}], **extra}


def _make_sound_scene(start: float, action_list: list[tuple[str, float]], template: str = "gramophone_table", **data: bool) -> dict:
    return {"start": start, "timeline": {"template": template, "data": data, "events": [{"action": action, "start": second} for action, second in action_list]}}


def test_each_gramophone_contract_holds_and_every_list_knows_its_tool():
    contract_dict = web_template_contract_service.load_web_template_contracts()
    render = config.settings.render
    for tool in GRAMOPHONE_TOOL_LIST:
        contract = contract_dict[tool]
        report = ValidationReport(subject=tool)
        web_template_contract_service.check_scene(template=tool, scene_data=contract.example["data"], events=contract.example["events"], report=report)
        harness.check(f"{tool}: the example passes its own contract", report.ok, str(report.as_dict()))
        harness.check(f"{tool}: its photos come with the faces found on them", tool in photo_face_service.FACE_READING_TOOLS)
        harness.check(f"{tool}: it is offered in a tall video alone and with no headline",
                      tool in render.tall_templates and tool in render.tall_only_templates and tool in render.no_headline_templates)
    harness.check("the words on the sleeve need no subtitles over them", "gramophone_quote" in finalize_run_node.WORD_WRITING_TEMPLATES)
    harness.check("the table of the story does not write what the voice says, so the subtitles stay", "gramophone_table" not in finalize_run_node.WORD_WRITING_TEMPLATES)
    harness.check("the words follow the voice", "gramophone_quote" in timeline_compile_service.SPOKEN_WORD_TEMPLATES)
    harness.check("the words change the picture all the while", "gramophone_quote" in unchanged_picture_service.ALWAYS_CHANGING_TOOLS)
    harness.check("the words at the end are no second quotation", "gramophone_quote" in quote_face_service.OPENING_QUOTATION_TOOLS)


def test_the_music_is_off_from_the_needles_lift_to_its_next_fall():
    up, down = record_player_sound_service.NEEDLE_UP_S, record_player_sound_service.NEEDLE_DOWN_S
    scene_list = [_make_sound_scene(0.0, [], template="gramophone_quote"), _make_sound_scene(10.0, [("stop", 8.0)]), _make_sound_scene(30.0, [], template="footage_mix"),
                  _make_sound_scene(50.0, [("play", 6.0)], starts_silent=True), _make_sound_scene(80.0, [], template="gramophone_quote")]
    window_list = record_player_sound_service.find_quiet_window_list(scene_list=scene_list, total_seconds=VIDEO_SECONDS)
    harness.check("one silence, through the photo scene between the two gramophone scenes", window_list == ((18.0 + up, 56.0 + down),), str(window_list))
    window_list = record_player_sound_service.find_quiet_window_list(scene_list=[_make_sound_scene(10.0, [("stop", 8.0)])], total_seconds=VIDEO_SECONDS)
    harness.check("a record that never plays again stays silent to the end", window_list == ((18.0 + up, VIDEO_SECONDS),), str(window_list))
    scene_list = [_make_sound_scene(10.0, [("stop", 8.0)]), _make_sound_scene(80.0, [], template="gramophone_quote")]
    window_list = record_player_sound_service.find_quiet_window_list(scene_list=scene_list, total_seconds=VIDEO_SECONDS)
    harness.check("a later scene on a turning record ends the silence", window_list == ((18.0 + up, 80.0),), str(window_list))
    harness.check("a video with no gramophone keeps its music", not record_player_sound_service.is_gramophone_video(scene_list=[{"start": 0.0, "timeline": {}}]))


def test_a_gramophone_that_plays_no_record_is_refused():
    scene_list = [{"template": "gramophone_table"}]
    refusal_list = record_player_sound_service.list_refusals({"scenes": scene_list})
    harness.check("the refusal names what is missing", len(refusal_list) == 1 and "musicRecordings" in refusal_list[0], str(refusal_list))
    harness.check("with the singer's record it passes", not record_player_sound_service.list_refusals({"scenes": scene_list, "musicRecordings": ["resource:song.mp3"]}))
    harness.check("a video with no gramophone needs no record", not record_player_sound_service.list_refusals({"scenes": [{"template": "footage_mix"}]}))


def test_the_words_come_up_on_the_sleeve_while_they_are_spoken():
    data = {"src": _write_photo(), "words": QUOTE, "record": RECORD}
    [first, middle, last] = page_probe.probe([_make_case("gramophone_quote", data, [_event(1, "write")], time=time) for time in (0.0, 4.5, 8.9)])
    harness.check("the words come up one after the other", first["writtenCount"] <= 1 < middle["writtenCount"] < last["writtenCount"] == last["wordCount"], str(middle)[:300])
    harness.check("the whole quotation stands on the sleeve", " ".join(row["text"] for row in last["rowList"]) == f"“{QUOTE}”", str(last["rowList"]))
    harness.check("every line stands inside a phone's picture", all(row["x"] >= 120 and row["x"] + row["width"] <= 960 and row["y"] <= 1600 for row in last["rowList"]), str(last["rowList"]))
    harness.check("the letters are large enough to read", all(row["size"] >= 40 for row in last["rowList"]), str(last["rowList"]))


def test_the_longest_line_stays_inside_a_phones_picture_after_the_view_drifted_closer_defect():
    # Defect: a line as wide as the sleeve ended at x 994 at the end of Chaliapin's opening, where a phone shows nothing after 960: the view
    # drifts closer while it holds, and the turned sleeve's words stood right of the middle, so the build refused the scene.
    # Fix: the view stands a little further back and in the middle of the words (`CLOSER` in `gramophone_quote.html`).
    words_list = ["The curtain fell, and I still stood, spellbound by a waking dream I'd never seen, but always waited for, and wait for to this day.",
                  "Birinci kontralto olacağım ... hem de bütün dünyada!"]
    data_list = [{"src": _write_photo(), "words": words, "record": RECORD, **extra} for words in words_list for extra in ({}, {"still": True})]
    state_list = page_probe.probe([_make_case("gramophone_quote", data, [_event(1, "write")], time=8.9) for data in data_list])
    for state in state_list:
        harness.check("every line stands inside a phone's picture",
                      all(row["x"] >= 120 and row["x"] + row["width"] <= 960 for row in state["rowList"]), str(state["rowList"]))


def test_an_arabic_quotation_stands_on_the_sleeve_between_guillemets_inside_the_picture_defect():
    # Defect: the words of an Arabic quotation were placed left to right, so the sleeve read from its last word to its first.
    # Fix: an Arabic row is mirrored and its pen runs right to left (`renderer_web/kit/right_to_left.mjs`).
    words = "سأكون أول كونترالتو ... في العالم كله!"
    data = {"src": _write_photo(), "words": words, "record": RECORD, "still": True}
    [state] = page_probe.probe([_make_case("gramophone_quote", data, [_event(1, "write")], time=0.0)])
    harness.check("every word stands on the sleeve, between Arabic quotation marks",
                  " ".join(row["text"] for row in state["rowList"]) == f"«{words}»", str(state["rowList"]))
    harness.check("every line stands inside a phone's picture",
                  all(row["width"] > 0 and row["x"] >= 120 and row["x"] + row["width"] <= 960 for row in state["rowList"]), str(state["rowList"]))


def test_the_copy_the_checks_read_is_as_wide_as_the_drawn_words_defect():
    # Defect: Chaliapin's Arabic opening was refused for words at x 107, while its letters were drawn from x 130: the unseen copy of a line is set
    # in another typeface, whose wider letters ran out of the line's room, to the left in Arabic and to the right in English.
    # Fix: each line of the copy is drawn together to the width of the drawn line (`addPageTexts` in `book_page_texts.mjs`).
    read_boxes = """return {rowList: window.gramophoneState.rowList, copyList: [...document.querySelectorAll("#texts > div > div")].map((line) => {
      const range = document.createRange();
      range.selectNodeContents(line);
      const box = range.getBoundingClientRect();
      return {left: box.left, right: box.right};
    })};"""
    words_list = ["أسدل الستار وأنا ما زلت واقفا، مسحورا بحلم لم أره قط، لكني انتظرته دائما، وأنتظره إلى اليوم.", QUOTE]
    case_list = [_make_case("gramophone_quote", {"src": _write_photo(), "words": words, "record": RECORD, "still": True}, [_event(1, "write")], time=8.9, script=read_boxes) for words in words_list]
    for state in page_probe.probe(case_list):
        harness.check("every drawn line has its copy", len(state["copyList"]) == len(state["rowList"]) > 1, str(state))
        harness.check("the copy ends where the drawn line ends, on both sides",
                      all(abs(copy["left"] - row["x"]) <= 6 and abs(copy["right"] - row["x"] - row["width"]) <= 6 for copy, row in zip(state["copyList"], state["rowList"])), str(state))


def test_the_sleeve_at_the_end_holds_every_word_from_its_first_moment():
    data = {"src": _write_photo(), "words": QUOTE, "record": RECORD, "still": True}
    [first] = page_probe.probe([_make_case("gramophone_quote", data, [_event(1, "write")], time=0.0)])
    harness.check("all words stand there at once, and the record turns", first["writtenCount"] == first["wordCount"] and first["isPlaying"], str(first)[:300])


def test_each_thing_stands_at_its_word_and_inside_the_picture_and_the_needle_follows_the_story():
    event_list = [_event(1, "place", "father"), _event(2, "stop"), _event(2, "place", "news", at=0.3), _event(3, "play", at=0.5)]
    state_list = page_probe.probe([_make_case("gramophone_table", _make_table(), event_list, time=time) for time in (1.8, 5.6, 9.2)])
    harness.check("the things come in the order of the words", [state["shownId"] for state in state_list] == ["father", "news", None], str(state_list)[:600])
    harness.check("the record turns, stops for the telegram and turns again", [state["isPlaying"] for state in state_list] == [True, False, True], str(state_list)[:600])
    for state in state_list[:2]:
        box = state["box"] or {"left": -1, "right": 9999, "top": -1, "bottom": 9999}
        harness.check(f"{state['shownId']}: whole inside the picture and over the subtitles", box["left"] > 0 and box["right"] < 1080 and box["top"] > 0 and box["bottom"] < SUBTITLE_TOP, str(box))
    [silent] = page_probe.probe([_make_case("gramophone_table", _make_table(starts_silent=True), [_event(1, "place", "son")], time=2.0)])
    harness.check("a scene after a stop opens on a still record", silent["isPlaying"] is False and silent["shownId"] == "son", str(silent))


def test_a_plan_the_gramophone_cannot_follow_is_refused_by_name():
    first = _event(1, "place", "father")
    refused_dict = {"a thing goes before it was seen": ([first, _event(1, "place", "son", at=0.3)], "before the next action"),
                    "a thing is placed twice": ([first, _event(2, "place", "father", at=0.5)], "placed twice"),
                    "a telegram on a turning record": ([first, _event(2, "place", "news", at=0.5)], "still turns"),
                    "the record is started while it plays": ([first, _event(2, "play", at=0.5)], "turning already")}
    result_list = page_probe.probe_results([_make_case("gramophone_table", _make_table(), events) for events, _ in refused_dict.values()])
    for (name, (_, word)), result in zip(refused_dict.items(), result_list):
        harness.check(f"{name}: refused by name", word in result.get("error", ""), str(result)[:400])
    bad_dict = {"a tiny photo": ({"id": "father", "kind": "photo", "src": _write_photo(200, 300)}, "too small"),
                "a photo with no picture": ({"id": "father", "kind": "photo"}, "no photo")}
    result_list = page_probe.probe_results([_make_case("gramophone_table", {"record": RECORD, "things": [thing]}, [first]) for thing, _ in bad_dict.values()])
    for (name, (_, word)), result in zip(bad_dict.items(), result_list):
        harness.check(f"{name}: refused by name", word in result.get("error", ""), str(result)[:400])
