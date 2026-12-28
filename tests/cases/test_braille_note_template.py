"""The braille look's web template (`braille_note`), read off the drawn page: the camera reads the news item, comes down to the empty sheet, the dots come up
and the lamp lights them; and an order the note cannot follow is refused by name. The contract, picture and alphabet cases need no page."""

import ast

from support import harness
from support import page_probe

import config
from graph.nodes import finalize_run_node
from models.validation_report import ValidationReport
from services import web_template_contract_service

NOTE = "braille_note"
READ_STATE = "return window.brailleNoteState;"
DAY, RISEN = {"set": "helen-keller", "start": "day"}, {"set": "helen-keller", "start": "risen"}
ROOT = config.WEB_TEMPLATES_DIR.parents[1]


def _event(animation: int, action: str, at: float = 0.0) -> tuple[int, dict]:
    return animation, {"action": action, "targets": [], "at": at}


def _make_case(data: dict, event_list: list[tuple[int, dict]], time: float = page_probe.LATE) -> dict:
    return page_probe.make_case(NOTE, data, event_list, READ_STATE, time=time, resolution=page_probe.TALL)


def test_the_contract_holds_and_every_list_knows_the_tool():
    render = config.settings.render
    report = ValidationReport(subject=NOTE)
    example = web_template_contract_service.load_web_template_contracts()[NOTE].example
    web_template_contract_service.check_scene(template=NOTE, scene_data=example["data"], events=example["events"], report=report)
    harness.check("the example passes its own contract", report.ok, str(report.as_dict()))
    harness.check("it is offered in a tall video alone and with no headline",
                  NOTE in render.tall_templates and NOTE in render.tall_only_templates and NOTE in render.no_headline_templates)
    harness.check("the subtitles stay on", NOTE not in finalize_run_node.WORD_WRITING_TEMPLATES)


def test_every_set_of_pictures_is_whole():
    set_list = web_template_contract_service.load_web_template_contracts()[NOTE].data_schema["properties"]["set"]["enum"]
    wanted_list = sorted(["lamp", "news", *(f"note-{risen:03d}" for risen in range(0, 101, 5))])
    for name in set_list:
        found_list = sorted(path.stem for path in (ROOT / "assets" / "braille-note" / name).glob("*.jpg"))
        harness.check(f"{name}: the news item, the lamp and the 21 lights are there", found_list == wanted_list, str(found_list))


def test_the_dots_spell_the_words_in_the_braille_alphabet():
    # In Unicode, the character for a cell is U+2800 plus one bit for each raised dot, dot 1 the lowest: the alphabet a to z in order.
    alphabet = "⠁⠃⠉⠙⠑⠋⠛⠓⠊⠚⠅⠇⠍⠝⠕⠏⠟⠗⠎⠞⠥⠧⠺⠭⠽⠵"
    tree = ast.parse((ROOT / "scripts" / "braille-note" / "scene.py").read_text(encoding="utf-8"))
    value_dict = {node.targets[0].id: ast.literal_eval(node.value) for node in tree.body
                  if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name) and node.targets[0].id in ("LETTER_DICT", "LINE_LIST")}
    wrong_list = [letter for letter, cell in zip("abcdefghijklmnopqrstuvwxyz", alphabet)
                  if sum(1 << (int(dot) - 1) for dot in value_dict["LETTER_DICT"][letter]) != ord(cell) - 0x2800]
    harness.check("each letter has its own dots", wrong_list == [], str(wrong_list))
    harness.check("each line fits the sheet", all(len(line) <= 8 for line in value_dict["LINE_LIST"]), str(value_dict["LINE_LIST"]))


def test_the_camera_reads_the_news_then_the_dots_come_up_on_the_empty_sheet():
    event_list = [_event(1, "read"), _event(1, "blank", 0.65), _event(2, "feel", 0.35)]          # they begin at 0, 1.95 and 4.05 seconds of a scene of 9.6
    [whole, reading, empty, rising, risen] = page_probe.probe([_make_case(DAY, event_list, time=time) for time in (0.0, 1.9, 4.0, 6.0, 9.4)])
    harness.check("the scene starts on the whole table, with an empty sheet", whole["risen"] == 0 and whole["camera"]["near"] == 1, str(whole))
    harness.check("the camera stands near the lit news item", reading["lit"] == 1 and reading["camera"]["near"] > 1.55 and reading["camera"]["y"] < 0.4, str(reading))
    harness.check("then the sheet is still empty and nothing is lit apart", empty["risen"] == 0 and empty["lit"] == 0 and empty["camera"]["y"] > 0.5, str(empty))
    harness.check("two neighbouring lights lie over each other while the dots come up", 0 < rising["risen"] < 100 and len(rising["shown"]) == 2, str(rising))
    harness.check("the dots stand at the end, with no lamp yet", risen["risen"] > 95 and risen["lamp"] == 0, str(risen))


def test_the_lamp_lights_the_risen_note():
    [low, lamp] = page_probe.probe([_make_case(RISEN, [_event(1, "look"), _event(2, "lamp")], time=time) for time in (1.0, 8.7)])
    harness.check("the dots stand from the first moment", low["risen"] == 100 and low["shown"] == ["note-100.jpg"], str(low))
    harness.check("the lamp burns at the end", lamp["lamp"] == 1, str(lamp))


def test_an_order_the_note_cannot_follow_is_refused_by_name():
    refused_dict = {"going back to the news": (DAY, [_event(1, "blank"), _event(3, "read")], "goes one way"),
                    "dots that rise twice": (RISEN, [_event(1, "feel")], "is over when the scene starts"),
                    "a lamp over an empty sheet": (DAY, [_event(1, "read"), _event(3, "lamp")], "put `feel` before it"),
                    "two steps at once": (DAY, [_event(1, "read"), _event(1, "blank", 0.3)], "is over: put it at least 1.8 seconds"),
                    "a step too late": (DAY, [_event(1, "look"), _event(3, "feel", 0.6)], "the scene ends before")}
    result_list = page_probe.probe_results([_make_case(data, event_list) for data, event_list, _ in refused_dict.values()])
    for (name, (_, _, word)), result in zip(refused_dict.items(), result_list):
        harness.check(f"{name}: refused by name", word in result.get("error", ""), str(result)[:400])
