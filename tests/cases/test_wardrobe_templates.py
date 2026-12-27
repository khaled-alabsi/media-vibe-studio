"""The clothes rail look's web templates (`wardrobe_quote`, `wardrobe_rail`), read off the drawn pages: a word is woven into the label only once it is said and stands
clear of a phone's edges, garments come, get pins and go at their words, all that hangs there is whole in the picture, and a plan the rail cannot follow is
refused by name. The contract and list cases need no page."""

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

WARDROBE_TOOL_LIST = ["wardrobe_quote", "wardrobe_rail"]
SUBTITLE_TOP = 1600                                            # the subtitles of a tall video stand under this line, so the words hang over it
SAFE_SIDE = 120                                                # a phone's player can cut this much off each side
FACE = {"x": 0.25, "y": 0.2, "w": 0.45, "h": 0.4}
QUOTE = "I had never been to China, but somehow it seemed that I had always been homesick for it."
READ_STATE = "return window.wardrobeState;"


@lru_cache(maxsize=None)
def _write_picture(width: int, height: int) -> str:
    """Give me the path of a plain grey picture."""

    path = Path(tempfile.mkdtemp()) / f"picture-{width}-{height}.png"
    Image.new(mode="RGB", size=(width, height), color=(90, 90, 90)).save(path)

    return str(path)


def _event(animation: int, action: str, *targets: str, at: float = 0.0) -> tuple[int, dict]:
    return animation, {"action": action, "targets": list(targets), "at": at}


def _make_case(tool: str, data: dict, event_list: list[tuple[int, dict]], time: float = page_probe.LATE) -> dict:
    """Give me a probe case of the tall frame, drawn in the quick way the layout checks use."""

    case = page_probe.make_case(tool, data, event_list, READ_STATE, time=time, resolution=page_probe.TALL)
    if data.get("src"):
        case["timeline"]["data"]["photo_faces"] = [{"src": data["src"], "faces": [FACE]}]
    case["timeline"]["layoutOnly"] = True

    return case


def _make_quote(**extra: bool) -> dict:
    return {"src": _write_picture(1200, 1600), "words": QUOTE, **extra}


def _make_clothes(*kinds: str, there: tuple[str, ...] = ()) -> dict:
    """Give me a rail of these garments, each named by its kind; those in `there` hang on it from the start."""

    return {"clothes": [{"id": kind, "kind": kind, **({"there": True} if kind in there else {})} for kind in kinds]}


def _list_ids(state: dict) -> list[str]:
    return [garment["id"] for garment in state["garmentList"]]


def _check_whole(name: str, state: dict) -> None:
    """Check that every garment that hangs there is whole in the picture."""

    for garment in state["garmentList"]:
        harness.check(f"{name}: {garment['id']} is whole in the picture",
                      garment["left"] >= 0 and garment["right"] <= 1080 and garment["top"] >= 0 and garment["bottom"] <= 1920, str(garment))


def test_each_wardrobe_contract_holds_and_every_list_knows_its_tool():
    contract_dict = web_template_contract_service.load_web_template_contracts()
    render = config.settings.render
    for tool in WARDROBE_TOOL_LIST:
        contract = contract_dict[tool]
        report = ValidationReport(subject=tool)
        web_template_contract_service.check_scene(template=tool, scene_data=contract.example["data"], events=contract.example["events"], report=report)
        harness.check(f"{tool}: the example passes its own contract", report.ok, str(report.as_dict()))
        harness.check(f"{tool}: it is offered in a tall video alone and with no headline",
                      tool in render.tall_templates and tool in render.tall_only_templates and tool in render.no_headline_templates)
    harness.check("the photo comes with the face found on it", "wardrobe_quote" in photo_face_service.FACE_READING_TOOLS)
    harness.check("the words on the label need no subtitles over them", "wardrobe_quote" in finalize_run_node.WORD_WRITING_TEMPLATES)
    harness.check("the rail writes no words, so the subtitles stay", "wardrobe_rail" not in finalize_run_node.WORD_WRITING_TEMPLATES)
    harness.check("the words follow the voice", "wardrobe_quote" in timeline_compile_service.SPOKEN_WORD_TEMPLATES)
    harness.check("the words change the picture all the while", "wardrobe_quote" in unchanged_picture_service.ALWAYS_CHANGING_TOOLS)
    harness.check("the words at the end are no second quotation", "wardrobe_quote" in quote_face_service.OPENING_QUOTATION_TOOLS)


def test_the_words_are_woven_into_the_label_while_they_are_spoken():
    [first, middle, last] = page_probe.probe([_make_case("wardrobe_quote", _make_quote(), [_event(1, "write")], time=time) for time in (0.0, 4.5, 8.9)])
    harness.check("the words come one after the other", first["writtenCount"] <= 1 < middle["writtenCount"] < last["writtenCount"] == last["wordCount"], str(middle)[:300])
    harness.check("the whole quotation stands on the label", " ".join(row["text"] for row in last["rowList"]) == f"“{QUOTE}”", str(last["rowList"]))
    for row in last["rowList"]:
        harness.check(f"\"{row['text']}\" stands clear of the edges and the subtitles",
                      row["x"] >= SAFE_SIDE and row["x"] + row["width"] <= 1080 - SAFE_SIDE and row["y"] - row["size"] > 0 and row["y"] <= SUBTITLE_TOP, str(row))
        harness.check("the letters are large enough to read", row["size"] >= 60, str(row))
    [face] = last["faceList"]
    harness.check("the face is whole on the print", face["left"] >= 0 and face["right"] <= 1080 and face["top"] >= 0 and face["bottom"] < min(row["y"] - row["size"] for row in last["rowList"]), str(face))


def test_the_label_at_the_end_holds_every_word_from_its_first_moment():
    [first] = page_probe.probe([_make_case("wardrobe_quote", _make_quote(still=True), [_event(1, "write")], time=0.0)])
    harness.check("all words stand there at once", first["writtenCount"] == first["wordCount"], str(first)[:300])


def test_coats_come_at_their_words_and_the_pins_go_into_the_first():
    data = _make_clothes("school_dress", "coat_1", "coat_2", "coat_3", "coat_4", "coat_5", "coat_6")
    event_list = [_event(1, "hang", "school_dress"), _event(1, "pin", "school_dress", at=0.6), _event(2, "hang", "coat_1", at=0.2),
                  _event(3, "hang", "coat_2", "coat_3", "coat_4", "coat_5", "coat_6")]
    [first, pinned, last] = page_probe.probe([_make_case("wardrobe_rail", data, event_list, time=time) for time in (1.4, 3.1, 9.9)])
    harness.check("only the dress hangs there first, with no pin", _list_ids(first) == ["school_dress"] and first["pinCount"] == 0, str(first)[:300])
    harness.check("three pins are in it before the coat", _list_ids(pinned) == ["school_dress"] and pinned["pinCount"] == 3, str(pinned)[:300])
    harness.check("the dress and all six coats hang there at the end", len(_list_ids(last)) == 7, str(last)[:300])
    _check_whole(name="the coats", state=last)


def test_what_is_given_up_leaves_the_rail_and_the_camera_goes_close_to_the_cloth():
    data = _make_clothes("jacket", "evening", "cloth", "gown", there=("jacket", "evening"))
    event_list = [_event(1, "hang", "cloth"), _event(1, "look", "cloth", at=0.5), _event(2, "take", "cloth", at=0.1), _event(2, "hang", "gown", at=0.2), _event(3, "take", "jacket", "evening")]
    [first, close, last] = page_probe.probe([_make_case("wardrobe_rail", data, event_list, time=time) for time in (0.0, 3.2, 9.9)])
    harness.check("the two garments hang there from the start", set(_list_ids(first)) >= {"jacket", "evening"} and "gown" not in _list_ids(first), str(first)[:300])
    harness.check("the camera is close to the cloth", close["look"]["id"] == "cloth" and close["look"]["part"] > 0.5, str(close)[:300])
    harness.check("only the gown is left", _list_ids(last) == ["gown"], str(last)[:300])
    _check_whole(name="the gown", state=last)


def test_a_plan_the_rail_cannot_follow_is_refused_by_name():
    refused_dict = {"a garment hung twice": (_make_clothes("gown"), [_event(1, "hang", "gown"), _event(2, "hang", "gown")], "hung a second time"),
                    "a pin in a coat that is not there": (_make_clothes("coat_1", "coat_2"), [_event(1, "hang", "coat_1"), _event(2, "pin", "coat_2")], "does not hang on the rail"),
                    "a garment taken as it comes": (_make_clothes("gown", "cloth"), [_event(1, "hang", "gown", "cloth"), _event(1, "take", "cloth", at=0.1)], "before it hangs still"),
                    "an empty rail at the end": (_make_clothes("gown"), [_event(1, "hang", "gown"), _event(3, "take", "gown")], "nothing hangs on the rail")}
    result_list = page_probe.probe_results([_make_case("wardrobe_rail", data, event_list) for data, event_list, _ in refused_dict.values()])
    for (name, (_, _, word)), result in zip(refused_dict.items(), result_list):
        harness.check(f"{name}: refused by name", word in result.get("error", ""), str(result)[:400])
