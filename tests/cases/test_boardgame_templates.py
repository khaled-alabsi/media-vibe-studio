"""The board game look's web templates (`boardgame_quote`, `boardgame_trip`), read off the drawn pages: the person's words come up on the card while
they are spoken, the figure stands on the field the voice speaks of and whole inside the picture, the storm rages only between its words, and a plan
the board cannot follow is refused by name. The contract and list cases need no page."""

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

BOARDGAME_TOOL_LIST = ["boardgame_quote", "boardgame_trip"]
SUBTITLE_TOP = 1660                                            # the subtitles of a tall video stand under this line, so the figure ends over it
FACE = {"x": 0.35, "y": 0.2, "w": 0.3, "h": 0.2}
QUOTE = "I would rather go in dead and successful than alive and behind time."
FIELD_LIST = [{"id": "one", "x": 15.6, "y": 5.2}, {"id": "two", "x": 25.2, "y": 5.2}, {"id": "sea", "x": 48.2, "y": 24.3}, {"id": "storm", "x": 57.7, "y": 25.6}, {"id": "home", "x": 48.0, "y": 55.6}]
READ_STATE = "return window.boardgameState;"
SAMPLE_FOLDER = config.PLAYBOOK_ROOT / "assets" / "samples"


@lru_cache(maxsize=None)
def _write_picture(width: int, height: int, mode: str = "RGB") -> str:
    """Give me the path of a plain grey picture."""

    path = Path(tempfile.mkdtemp()) / f"picture-{width}-{height}.png"
    Image.new(mode=mode, size=(width, height), color=(90, 90, 90) if mode == "RGB" else (90, 90, 90, 255)).save(path)

    return str(path)


def _event(animation: int, action: str, *target_list: str, at: float = 0.0) -> tuple[int, dict]:
    return animation, {"action": action, "targets": list(target_list), "at": at}


def _make_case(tool: str, data: dict, event_list: list[tuple[int, dict]], time: float = page_probe.LATE) -> dict:
    """Give me a probe case of the tall frame, drawn in the quick way the layout checks use."""

    case = page_probe.make_case(tool, data, event_list, READ_STATE, time=time, resolution=page_probe.TALL)
    if data.get("src"):
        case["timeline"]["data"]["photo_faces"] = [{"src": data["src"], "faces": [FACE]}]
    case["timeline"]["layoutOnly"] = True

    return case


def _make_quote(**extra: bool) -> dict:
    return {"src": _write_picture(1080, 1620), "words": QUOTE, "board": str(SAMPLE_FOLDER / "example-board-game.jpg"), **extra}


def _make_trip(**extra: str) -> dict:
    return {"board": str(SAMPLE_FOLDER / "example-board-game.jpg"), "figure": str(SAMPLE_FOLDER / "example-board-figure.png"), "fields": FIELD_LIST, "starts_on": "one", **extra}


def test_each_boardgame_contract_holds_and_every_list_knows_its_tool():
    contract_dict = web_template_contract_service.load_web_template_contracts()
    render = config.settings.render
    for tool in BOARDGAME_TOOL_LIST:
        contract = contract_dict[tool]
        report = ValidationReport(subject=tool)
        web_template_contract_service.check_scene(template=tool, scene_data=contract.example["data"], events=contract.example["events"], report=report)
        harness.check(f"{tool}: the example passes its own contract", report.ok, str(report.as_dict()))
        harness.check(f"{tool}: it is offered in a tall video alone and with no headline",
                      tool in render.tall_templates and tool in render.tall_only_templates and tool in render.no_headline_templates)
    harness.check("the card's photo comes with the face found on it", "boardgame_quote" in photo_face_service.FACE_READING_TOOLS)
    harness.check("the words on the card need no subtitles over them", "boardgame_quote" in finalize_run_node.WORD_WRITING_TEMPLATES)
    harness.check("the board of the story does not write what the voice says, so the subtitles stay", "boardgame_trip" not in finalize_run_node.WORD_WRITING_TEMPLATES)
    harness.check("the words follow the voice", "boardgame_quote" in timeline_compile_service.SPOKEN_WORD_TEMPLATES)
    harness.check("the words change the picture all the while", "boardgame_quote" in unchanged_picture_service.ALWAYS_CHANGING_TOOLS)
    harness.check("the words at the end are no second quotation", "boardgame_quote" in quote_face_service.OPENING_QUOTATION_TOOLS)


def test_the_words_come_up_on_the_card_while_they_are_spoken():
    [first, middle, last] = page_probe.probe([_make_case("boardgame_quote", _make_quote(), [_event(1, "write")], time=time) for time in (0.0, 4.5, 8.9)])
    harness.check("the words come up one after the other", first["writtenCount"] <= 1 < middle["writtenCount"] < last["writtenCount"] == last["wordCount"], str(middle)[:300])
    harness.check("the whole quotation stands on the card", " ".join(row["text"] for row in last["rowList"]) == f"“{QUOTE}”", str(last["rowList"]))
    harness.check("every line stands inside a phone's picture", all(row["x"] >= 120 and row["x"] + row["width"] <= 960 and row["y"] <= 1600 for row in last["rowList"]), str(last["rowList"]))
    harness.check("the letters are large enough to read", all(row["size"] >= 40 for row in last["rowList"]), str(last["rowList"]))


def test_the_card_at_the_end_holds_every_word_from_its_first_moment():
    [first] = page_probe.probe([_make_case("boardgame_quote", _make_quote(still=True), [_event(1, "write")], time=0.0)])
    harness.check("all words stand there at once", first["writtenCount"] == first["wordCount"], str(first)[:300])


def test_a_large_face_keeps_its_hair_and_its_chin_on_the_card_defect():
    # Defect: a close portrait stood on the card with its hair cut off at the top, since every face stood at the same height of the cut.
    # Fix: the larger the face, the lower it stands, until the hair over it is on the card and the chin still is.
    case = _make_case("boardgame_quote", {**_make_quote(), "src": _write_picture(926, 1396)}, [_event(1, "write")], time=0.0)
    face = {"x": 0.254, "y": 0.236, "w": 0.484, "h": 0.431}
    case["timeline"]["data"]["photo_faces"][0]["faces"] = [face]
    [state] = page_probe.probe([case])
    harness.check("the hair over the face is on the card", state["photo"]["top"] <= face["y"] - 0.35 * face["h"], str(state["photo"]))
    harness.check("the chin is on the card", state["photo"]["bottom"] >= face["y"] + face["h"], str(state["photo"]))


def test_the_figure_stands_on_the_field_the_voice_speaks_of_and_whole_in_the_picture():
    event_list = [_event(1, "hop", "two"), _event(2, "hop", "sea", "storm"), _event(2, "rival", "sea", at=0.6), _event(3, "show_board"), _event(3, "hop", "home", at=0.5)]
    state_list = page_probe.probe([_make_case("boardgame_trip", _make_trip(), event_list, time=time) for time in (2.4, 5.6, 9.3)])
    harness.check("it goes from field to field in the order of the words", [state["field"] for state in state_list] == ["two", "storm", "home"], str(state_list)[:600])
    harness.check("the other player comes at its word", [state["rivalField"] for state in state_list] == [None, "sea", "sea"], str(state_list)[:600])
    for state in state_list:
        box = state["box"]
        harness.check(f"{state['field']}: the figure is whole inside the picture and over the subtitles", box["left"] > 0 and box["right"] < 1080 and box["top"] > 0 and box["bottom"] < SUBTITLE_TOP, str(box))
    height_list = [state["box"]["bottom"] - state["box"]["top"] for state in state_list]
    harness.check("the viewer stands near it, and far away for the whole board", height_list[0] > 500 and height_list[2] < 250, str(height_list))


def test_the_storm_rages_only_between_its_words():
    event_list = [_event(1, "hop", "two"), _event(2, "storm"), _event(3, "calm", at=0.4)]
    state_list = page_probe.probe([_make_case("boardgame_trip", _make_trip(), event_list, time=time) for time in (2.0, 5.0, 9.0)])
    harness.check("the room is still, dark and still again", [round(state["storm"]) for state in state_list] == [0, 1, 0], str(state_list)[:600])
    box = state_list[1]["box"]
    harness.check("the figure is whole in the picture while the board rocks", box["left"] > 0 and box["right"] < 1080 and box["top"] > 0 and box["bottom"] < SUBTITLE_TOP, str(box))


def test_a_plan_the_board_cannot_follow_is_refused_by_name():
    first = _event(1, "hop", "two")
    refused_dict = {"a hop comes before the last one landed": ([_event(1, "hop", "two", "sea", "storm"), _event(1, "hop", "home", at=0.2)], "still hopping"),
                    "a hop to the field it stands on": ([first, _event(2, "hop", "two")], "already"),
                    "a storm in a storm": ([_event(1, "storm"), _event(2, "storm")], "while one rages"),
                    "a storm nobody sees": ([_event(1, "storm"), _event(1, "calm", at=0.4)], "to be seen"),
                    "a calm with no storm": ([_event(1, "calm")], "no storm before it")}
    result_list = page_probe.probe_results([_make_case("boardgame_trip", _make_trip(), events) for events, _ in refused_dict.values()])
    for (name, (_, word)), result in zip(refused_dict.items(), result_list):
        harness.check(f"{name}: refused by name", word in result.get("error", ""), str(result)[:400])
    bad_dict = {"a tiny board": (_make_trip(board=_write_picture(900, 900)), "too small to go near"),
                "a figure with its background": (_make_trip(figure=_write_picture(400, 800, "RGBA")), "still has its background"),
                "a start that is no field": (_make_trip(starts_on="moon"), "no field has that name")}
    result_list = page_probe.probe_results([_make_case("boardgame_trip", data, [first]) for data, _ in bad_dict.values()])
    for (name, (_, word)), result in zip(bad_dict.items(), result_list):
        harness.check(f"{name}: refused by name", word in result.get("error", ""), str(result)[:400])
