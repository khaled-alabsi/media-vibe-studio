"""The playing card look's web templates (`card_quote`, `card_table`), read off the drawn pages: the person's words come up on their card while
they are spoken, no photo card ever lies on another, a card does what the words say, and a plan the cards cannot follow is refused by name. The
contract and list cases need no page."""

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

CARD_TOOL_LIST = ["card_quote", "card_table"]
SUBTITLE_TOP = 1660                                            # the subtitles of a tall video stand under this line, so the lying cards end over it
FACE = {"x": 0.35, "y": 0.2, "w": 0.3, "h": 0.2}
QUOTE = "I too would have parted gladly with a large share of my earthly possessions for the solace of one word from my loved departed ..."
READ_STATE = "return window.cardState;"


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
    source_list = [data.get("src"), *[card.get("src") for card in data.get("cards", [])]]
    case["timeline"]["data"]["photo_faces"] = [{"src": source, "faces": [FACE]} for source in dict.fromkeys(filter(None, source_list))]
    case["timeline"]["layoutOnly"] = True

    return case


def _make_table(*card_list: dict, **extra: int) -> dict:
    return {"cards": [{"id": name, "src": _write_photo(), "rank": "K", "suit": "spade", **card} for name, card in zip(("son", "mother", "town", "friend"), card_list)], **extra}


def _find_card(state: dict, card_id: str) -> dict | None:
    return next((card for card in state["table"] if card["id"] == card_id and not card["isOff"]), None)


def _do_overlap(one: dict, other: dict) -> bool:
    return one["left"] < other["right"] and other["left"] < one["right"] and one["top"] < other["bottom"] and other["top"] < one["bottom"]


def test_each_card_contract_holds_and_every_list_knows_its_tool():
    contract_dict = web_template_contract_service.load_web_template_contracts()
    for tool in CARD_TOOL_LIST:
        contract = contract_dict[tool]
        report = ValidationReport(subject=tool)
        web_template_contract_service.check_scene(template=tool, scene_data=contract.example["data"], events=contract.example["events"], report=report)
        harness.check(f"{tool}: the example passes its own contract", report.ok, str(report.as_dict()))
        harness.check(f"{tool}: its photos come with the faces found on them", tool in photo_face_service.FACE_READING_TOOLS)
        render = config.settings.render
        harness.check(f"{tool}: it is offered in a tall video alone and with no headline",
                      tool in render.tall_templates and tool in render.tall_only_templates and tool in render.no_headline_templates)
    harness.check("the words on the card need no subtitles over them", "card_quote" in finalize_run_node.WORD_WRITING_TEMPLATES)
    harness.check("the cards of the story hold no words, so the subtitles stay", "card_table" not in finalize_run_node.WORD_WRITING_TEMPLATES)
    harness.check("the ink follows the voice", "card_quote" in timeline_compile_service.SPOKEN_WORD_TEMPLATES)
    harness.check("the ink changes the picture all the while", "card_quote" in unchanged_picture_service.ALWAYS_CHANGING_TOOLS)
    harness.check("the still card at the end is no second quotation", "card_quote" in quote_face_service.OPENING_QUOTATION_TOOLS)


def test_the_words_come_up_on_the_card_while_they_are_spoken():
    data = {"src": _write_photo(), "words": QUOTE}
    [first, middle, last] = page_probe.probe([_make_case("card_quote", data, [_event(1, "print")], time=time) for time in (0.0, 4.5, 8.9)])
    harness.check("the words come up one after the other", first["printedCount"] <= 1 < middle["printedCount"] < last["printedCount"] == last["wordCount"], str(middle)[:200])
    harness.check("the whole quotation stands on the card", " ".join(row["text"] for row in last["rowList"]) == QUOTE)
    harness.check("every line stands inside a phone's picture", all(row["x"] >= 120 and row["x"] + row["width"] <= 960 and row["y"] <= 1500 for row in last["rowList"]), str(last["rowList"]))
    harness.check("the letters are large enough to read", all(row["size"] >= 40 for row in last["rowList"]), str(last["rowList"]))


def test_the_still_card_holds_every_word_from_its_first_moment():
    data = {"src": _write_photo(), "words": QUOTE, "still": True}
    [first, last] = page_probe.probe([_make_case("card_quote", data, [_event(1, "print")], time=time) for time in (0.0, 8.0)])
    harness.check("all words stand there at once and nothing changes", first["printedCount"] == first["wordCount"] and first == last, str(first)[:200])


def test_two_cards_lie_side_by_side_and_never_on_each_other():
    table = _make_table({}, {"rank": "Q", "suit": "heart"}, {})
    event_list = [_event(1, "deal", "son"), _event(1, "join", "mother", at=0.6), _event(2, "lean", "mother", at=0.3), _event(3, "join", "town", at=0.3)]
    [alone, pair, leaning, replaced] = page_probe.probe([_make_case("card_table", table, event_list, time=time) for time in (1.0, 3.6, 6.0, 8.9)])
    harness.check("the first card lies alone", [card["id"] for card in alone["table"]] == ["son"], str(alone)[:300])
    for name, state, upper in (("joined", pair, "mother"), ("leaning", leaning, "mother"), ("replaced", replaced, "town")):
        cards = [_find_card(state, upper), _find_card(state, "son")]
        harness.check(f"{name}: both cards lie there", None not in cards, str(state)[:400])
        harness.check(f"{name}: the upper one stands over the other and does not cover it", cards[0]["box"]["bottom"] <= cards[1]["box"]["bottom"] - 500
                      and not (name != "leaning" and _do_overlap(cards[0]["box"], cards[1]["box"])), str(cards))
        harness.check(f"{name}: both stand inside the picture and over the subtitles", all(card["box"]["top"] > 40 and card["box"]["bottom"] < SUBTITLE_TOP for card in cards), str(cards))
    gap = _find_card(leaning, "son")["box"]["top"] - _find_card(leaning, "mother")["box"]["bottom"]
    harness.check("the leaning card touches the other", abs(gap) < 25, str(gap))
    harness.check("the card that was replaced is gone", _find_card(replaced, "mother") is None, str(replaced)[:300])


def test_a_card_is_turned_and_leaves_at_its_word():
    table = _make_table({}, {"face_down": True})
    event_list = [_event(1, "deal", "son"), _event(1, "join", "mother", at=0.6), _event(2, "turn", "mother", at=0.3), _event(2, "leave", "mother", at=0.8), _event(3, "turn", "son", at=0.5)]
    [hidden, shown, left, dead] = page_probe.probe([_make_case("card_table", table, event_list, time=time) for time in (3.2, 5.0, 7.0, 8.9)])
    harness.check("the card lands with its back up", _find_card(hidden, "mother")["isFaceDown"], str(hidden)[:300])
    harness.check("its photo shows after its turn", not _find_card(shown, "mother")["isFaceDown"], str(shown)[:300])
    harness.check("it is gone after it left, and the other one lies there", _find_card(left, "mother") is None and not _find_card(left, "son")["isFaceDown"], str(left)[:300])
    harness.check("the other one is turned face down", _find_card(dead, "son")["isFaceDown"], str(dead)[:300])
    for name, state in (("back up", hidden), ("face up", shown), ("turned back", dead)):
        harness.check(f"{name}: the long edges of a lying card stand up from the cloth", all(card["edgeHeight"] > 0.03 for card in state["table"]), str(state)[:300])


def test_the_empty_cards_of_the_fan_are_dealt_face_down_and_all_turned():
    table = _make_table({}, fan_count=14)
    event_list = [_event(1, "deal", "son"), _event(2, "fan"), _event(3, "reveal", at=0.4)]
    [dealt, shown] = page_probe.probe([_make_case("card_table", table, event_list, time=time) for time in (6.8, 9.5)])
    for name, state, is_down in (("dealt", dealt, True), ("turned", shown, False)):
        fan = [card for card in state["table"] if card["id"].startswith("fan-")]
        harness.check(f"{name}: 14 cards lie there", len(fan) == 14 and all(card["isFaceDown"] is is_down for card in fan), str(fan)[:300])
        harness.check(f"{name}: all of them inside the picture", all(card["box"]["left"] > 0 and card["box"]["right"] < 1080 and card["box"]["bottom"] < SUBTITLE_TOP for card in fan), str(fan)[:900])
    harness.check("the table was cleared for them", _find_card(dealt, "son") is None, str(dealt)[:300])


def test_a_plan_the_cards_cannot_follow_is_refused_by_name():
    deal = _event(1, "deal", "son")
    refused_dict = {"a card joins an empty table": ([_event(1, "join", "son")], '"deal" a card first'),
                    "a card leans alone": ([deal, _event(2, "lean", "son")], "only the upper of two cards"),
                    "a card is turned that does not lie there": ([deal, _event(2, "turn", "mother")], "does not lie on the table"),
                    "a card moves while it still moves": ([deal, _event(1, "join", "mother", at=0.5), _event(1, "leave", "mother", at=0.6)], "still moving"),
                    "a fan with no number": ([deal, _event(2, "fan")], "fan_count"),
                    "the fan is turned while it is dealt": ([deal, _event(2, "fan"), _event(2, "reveal", at=0.4)], "still being dealt")}
    result_list = page_probe.probe_results([_make_case("card_table", _make_table({}, {}, **({"fan_count": 14} if "dealt" in word else {})), events) for events, word in refused_dict.values()])
    for (name, (_, word)), result in zip(refused_dict.items(), result_list):
        harness.check(f"{name}: refused by name", word in result.get("error", ""), str(result)[:400])
    [tiny] = page_probe.probe_results([_make_case("card_table", _make_table({"src": _write_photo(200, 300)}), [deal])])
    harness.check("a tiny photo is refused", "too small" in tiny.get("error", ""), str(tiny)[:300])
