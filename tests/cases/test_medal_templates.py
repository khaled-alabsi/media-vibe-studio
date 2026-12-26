"""The medal look's web templates (`medal_quote`, `medal_case`), read off the drawn pages: the person's words come up on the card under their photo while
they are spoken, a medal hangs only once its word is said and whole inside the picture, the medals melt before the coins fall, and a plan the case cannot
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

MEDAL_TOOL_LIST = ["medal_quote", "medal_case"]
SUBTITLE_TOP = 1660                                            # the subtitles of a tall video stand under this line, so the medals hang over it
SAFE_SIDE = 120                                                # a phone's player can cut this much off each side
FACE = {"x": 0.35, "y": 0.2, "w": 0.3, "h": 0.2}
QUOTE = "If I ever spend one dollar foolishly I see the tear-stained faces of little helpless children, beaten as I was."
MEDAL_LIST = [{"id": "one", "sign": "target", "silk": "red"}, {"id": "two", "sign": "rifles", "silk": "green"}, {"id": "three", "sign": "star", "silk": "blue"},
              {"id": "four", "sign": "laurel", "silk": "white"}, {"id": "five", "sign": "target", "silk": "red"}, {"id": "six", "sign": "star", "silk": "green"}]
READ_STATE = "return window.medalState;"


@lru_cache(maxsize=None)
def _write_picture(width: int, height: int) -> str:
    """Give me the path of a plain grey picture."""

    path = Path(tempfile.mkdtemp()) / f"picture-{width}-{height}.png"
    Image.new(mode="RGB", size=(width, height), color=(90, 90, 90)).save(path)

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
    return {"src": _write_picture(1080, 1620), "words": QUOTE, **extra}


def _make_case_data() -> dict:
    return {"name": "Ada Example", "medals": MEDAL_LIST}


def test_each_medal_contract_holds_and_every_list_knows_its_tool():
    contract_dict = web_template_contract_service.load_web_template_contracts()
    render = config.settings.render
    for tool in MEDAL_TOOL_LIST:
        contract = contract_dict[tool]
        report = ValidationReport(subject=tool)
        web_template_contract_service.check_scene(template=tool, scene_data=contract.example["data"], events=contract.example["events"], report=report)
        harness.check(f"{tool}: the example passes its own contract", report.ok, str(report.as_dict()))
        harness.check(f"{tool}: it is offered in a tall video alone and with no headline",
                      tool in render.tall_templates and tool in render.tall_only_templates and tool in render.no_headline_templates)
    harness.check("the photo comes with the face found on it", "medal_quote" in photo_face_service.FACE_READING_TOOLS)
    harness.check("the words on the card need no subtitles over them", "medal_quote" in finalize_run_node.WORD_WRITING_TEMPLATES)
    harness.check("the medals do not write what the voice says, so the subtitles stay", "medal_case" not in finalize_run_node.WORD_WRITING_TEMPLATES)
    harness.check("the words follow the voice", "medal_quote" in timeline_compile_service.SPOKEN_WORD_TEMPLATES)
    harness.check("the words change the picture all the while", "medal_quote" in unchanged_picture_service.ALWAYS_CHANGING_TOOLS)
    harness.check("the words at the end are no second quotation", "medal_quote" in quote_face_service.OPENING_QUOTATION_TOOLS)


def test_the_words_come_up_under_the_photo_while_they_are_spoken():
    [first, middle, last] = page_probe.probe([_make_case("medal_quote", _make_quote(), [_event(1, "write")], time=time) for time in (0.0, 4.5, 8.9)])
    harness.check("the words come up one after the other", first["writtenCount"] <= 1 < middle["writtenCount"] < last["writtenCount"] == last["wordCount"], str(middle)[:300])
    harness.check("the whole quotation stands on the card", " ".join(row["text"] for row in last["rowList"]) == f"“{QUOTE}”", str(last["rowList"]))
    harness.check("every line stands inside a phone's picture",
                  all(row["x"] >= SAFE_SIDE and row["x"] + row["width"] <= 1080 - SAFE_SIDE and row["y"] <= 1500 for row in last["rowList"]), str(last["rowList"]))
    harness.check("the letters are large enough to read", all(row["size"] >= 40 for row in last["rowList"]), str(last["rowList"]))
    harness.check("the face is whole on the print", last["photo"]["top"] <= FACE["y"] and last["photo"]["bottom"] >= FACE["y"] + FACE["h"], str(last["photo"]))


def test_the_card_at_the_end_holds_every_word_from_its_first_moment():
    [first] = page_probe.probe([_make_case("medal_quote", _make_quote(still=True), [_event(1, "write")], time=0.0)])
    harness.check("all words stand there at once", first["writtenCount"] == first["wordCount"], str(first)[:300])


def test_a_medal_hangs_only_from_its_word_on_and_whole_in_the_picture():
    event_list = [_event(1, "hang", "one", "two"), _event(2, "hang", "three", at=0.3), _event(3, "hang", "four", "five", "six")]
    state_list = page_probe.probe([_make_case("medal_case", _make_case_data(), event_list, time=time) for time in (0.05, 2.6, 5.6, 9.3)])
    hanging_list = [[medal["id"] for medal in state["medalList"] if medal["isHanging"]] for state in state_list]
    harness.check("each medal comes at its word", hanging_list == [[], ["one", "two"], ["one", "two", "three"], ["one", "two", "three", "four", "five", "six"]], str(hanging_list))
    for state in state_list:
        for medal in [medal for medal in state["medalList"] if medal["isHanging"]]:
            harness.check(f"{medal['id']}: it hangs whole inside the picture and over the subtitles",
                          medal["x"] - medal["radius"] > 0 and medal["x"] + medal["radius"] < 1080 and medal["y"] - medal["radius"] > 0 and medal["y"] + medal["radius"] < SUBTITLE_TOP, str(medal))


def test_a_hanging_medal_stays_out_of_the_band_phones_cut_off_defect():
    # Defect: the viewer stood so near that the outer medals of a row hung in the 120 px a phone's player cuts off at each side.
    # Fix: the viewer stands near only to a single medal, turned to it, and sees the whole case from the second one on.
    event_list = [_event(1, "hang", "one"), _event(2, "hang", "two", "three"), _event(3, "hang", "four", "five", "six")]
    state_list = page_probe.probe([_make_case("medal_case", _make_case_data(), event_list, time=time) for time in (2.6, 5.6, 9.3)])
    for state in state_list:
        for medal in [medal for medal in state["medalList"] if medal["isHanging"]]:
            harness.check(f"{medal['id']}: it hangs clear of the band at each side",
                          medal["x"] - medal["radius"] >= SAFE_SIDE and medal["x"] + medal["radius"] <= 1080 - SAFE_SIDE, str(medal))


def test_the_medals_melt_before_the_coins_fall():
    data = {**_make_case_data(), "medals": MEDAL_LIST[:3]}
    event_list = [_event(1, "melt", at=0.5), _event(3, "coins", at=0.3)]
    state_list = page_probe.probe([_make_case("medal_case", data, event_list, time=time) for time in (0.3, 6.8, 9.3)])
    harness.check("a medal nobody hangs is there from the start", all(medal["isHanging"] for medal in state_list[0]["medalList"]), str(state_list[0]))
    harness.check("they are gold in the pot", state_list[1]["isMolten"] and state_list[1]["coinCount"] == 0, str(state_list[1]))
    harness.check("then the coins lie there", state_list[2]["coinCount"] == 6, str(state_list[2]))


def test_a_plan_the_case_cannot_follow_is_refused_by_name():
    refused_dict = {"a medal hung up twice": ([_event(1, "hang", "one"), _event(2, "hang", "one")], "hangs there already"),
                    "a medal hung up after the melting": ([_event(1, "melt"), _event(3, "hang", "one")], "after the medals are melted"),
                    "a melting nobody sees to its end": ([_event(1, "hang", "one"), _event(3, "melt", at=0.8)], "need"),
                    "coins from nowhere": ([_event(1, "hang", "one"), _event(2, "coins")], "no \"melt\" before them"),
                    "coins before the gold": ([_event(1, "melt"), _event(1, "coins", at=0.5)], "before the medals have melted")}
    result_list = page_probe.probe_results([_make_case("medal_case", _make_case_data(), events) for events, _ in refused_dict.values()])
    for (name, (_, word)), result in zip(refused_dict.items(), result_list):
        harness.check(f"{name}: refused by name", word in result.get("error", ""), str(result)[:400])
