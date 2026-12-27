"""The music box look's web templates (`musicbox_quote`, `musicbox_works`, `musicbox_rolls`), read off the drawn pages: a word is punched into the paper only once it is
said and stands clear of a phone's edges, the works leave the box, lie whole on the table and go back, both rolls light the same lamp, and a plan the box
cannot follow is refused by name. The contract and list cases need no page."""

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

MUSICBOX_TOOL_LIST = ["musicbox_quote", "musicbox_works", "musicbox_rolls"]
WORDS_BOTTOM = 1500                                            # the words of a tall video end over this line, where a phone's player lays its buttons
SAFE_SIDE = 120                                                # a phone's player can cut this much off each side
PART_COUNT = 6
SHUT_TRACK = 3
FACE = {"x": 0.25, "y": 0.2, "w": 0.45, "h": 0.4}
QUOTE = "When a girl is beautiful, a man does not try to find out what is inside; he does not try to scratch the surface."
READ_STATE = "return window.musicboxState;"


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
    return {"src": _write_picture(1200, 1600), "words": QUOTE, **extra}


def test_each_musicbox_contract_holds_and_every_list_knows_its_tool():
    contract_dict = web_template_contract_service.load_web_template_contracts()
    render = config.settings.render
    for tool in MUSICBOX_TOOL_LIST:
        contract = contract_dict[tool]
        report = ValidationReport(subject=tool)
        web_template_contract_service.check_scene(template=tool, scene_data=contract.example["data"], events=contract.example["events"], report=report)
        harness.check(f"{tool}: the example passes its own contract", report.ok, str(report.as_dict()))
        harness.check(f"{tool}: it is offered in a tall video alone and with no headline",
                      tool in render.tall_templates and tool in render.tall_only_templates and tool in render.no_headline_templates)
    harness.check("the photo comes with the face found on it", "musicbox_quote" in photo_face_service.FACE_READING_TOOLS)
    harness.check("the words on the paper need no subtitles over them", "musicbox_quote" in finalize_run_node.WORD_WRITING_TEMPLATES)
    harness.check("the other two leave the subtitles on", not {"musicbox_works", "musicbox_rolls"} & set(finalize_run_node.WORD_WRITING_TEMPLATES))
    harness.check("the words follow the voice", "musicbox_quote" in timeline_compile_service.SPOKEN_WORD_TEMPLATES)
    harness.check("the words change the picture all the while", "musicbox_quote" in unchanged_picture_service.ALWAYS_CHANGING_TOOLS)
    harness.check("the words at the end are no second quotation", "musicbox_quote" in quote_face_service.OPENING_QUOTATION_TOOLS)


def test_the_words_are_punched_into_the_paper_while_they_are_spoken():
    [first, middle, last] = page_probe.probe([_make_case("musicbox_quote", _make_quote(), [_event(1, "write")], time=time) for time in (0.0, 4.5, 8.9)])
    harness.check("the words come one after the other", first["writtenCount"] <= 1 < middle["writtenCount"] < last["writtenCount"] == last["wordCount"], str(middle)[:300])
    harness.check("the whole quotation stands on the paper", " ".join(row["text"] for row in last["rowList"]) == f"“{QUOTE}”", str(last["rowList"]))
    for row in last["rowList"]:
        harness.check(f"\"{row['text']}\" stands clear of the edges",
                      row["x"] >= SAFE_SIDE and row["x"] + row["width"] <= 1080 - SAFE_SIDE and row["y"] - row["size"] > 0 and row["y"] <= WORDS_BOTTOM + 40, str(row))
        harness.check("the letters are large enough to read", row["size"] >= 50, str(row))
    [face] = last["faceList"]
    harness.check("the face is whole in the lid", face["left"] >= 0 and face["right"] <= 1080 and face["top"] >= 0 and face["bottom"] < min(row["y"] - row["size"] for row in last["rowList"]), str(face))


def test_the_paper_at_the_end_holds_every_word_from_its_first_moment():
    [first] = page_probe.probe([_make_case("musicbox_quote", _make_quote(still=True), [_event(1, "write")], time=0.0)])
    harness.check("all words stand there at once", first["writtenCount"] == first["wordCount"], str(first)[:300])


def test_the_works_leave_the_box_lie_whole_on_the_table_and_play_again():
    event_list = [_event(1, "open"), _event(2, "apart"), _event(3, "together", at=0.2)]
    [shut, playing, apart, again] = page_probe.probe([_make_case("musicbox_works", {}, event_list, time=time) for time in (0.0, 2.0, 6.0, 9.9)])
    harness.check("the box is shut at first", shut["lid"] < 0.05 and not shut["isPlaying"], str(shut)[:200])
    harness.check("the works turn once the lid is up", playing["lid"] > 0.95 and playing["isPlaying"], str(playing)[:200])
    harness.check("every part lies on the table", apart["outCount"] == PART_COUNT and not apart["isPlaying"], str(apart)[:200])
    for part in apart["partList"]:
        harness.check(f"{part['id']} is whole in the picture", part["left"] >= 0 and part["right"] <= 1080 and part["top"] >= 0 and part["bottom"] <= 1920, str(part))
    harness.check("the works are back and turn", again["outCount"] == 0 and again["isPlaying"], str(again)[:200])


def test_both_rolls_light_one_lamp_and_a_shut_track_stays_dark():
    data = {"left": "Ship", "right": "Torpedo"}
    event_list = [_event(1, "start"), _event(1, "left", at=0.2), _event(1, "right", at=0.5), _event(2, "block")]
    state_list = page_probe.probe([_make_case("musicbox_rolls", data, event_list, time=0.4 * k) for k in range(25)])
    early_list = [state["track"] for state in state_list if state["shut"] == 0 and state["far"] > 0]
    late_list = [state["track"] for state in state_list if state["shut"] == 1]
    harness.check("the signal jumps from track to track", len({track for track in early_list + late_list if track is not None}) >= 4, str(early_list + late_list))
    harness.check("the shut track lights no lamp", bool(late_list) and SHUT_TRACK not in late_list, str(late_list))
    for name in state_list[-1]["nameList"]:
        harness.check(f"the name \"{name['text']}\" stands clear of the edges", name["x"] >= SAFE_SIDE and name["x"] + name["width"] <= 1080 - SAFE_SIDE and name["y"] - name["size"] > 0, str(name))
    harness.check("both names stand there", [name["text"] for name in state_list[-1]["nameList"]] == ["Ship", "Torpedo"], str(state_list[-1]["nameList"]))


def test_a_plan_the_box_cannot_follow_is_refused_by_name():
    refused_dict = {"works taken out of a shut box": ("musicbox_works", {}, [_event(1, "apart")], "shut box"),
                    "works put back that are not out": ("musicbox_works", {"open": True}, [_event(1, "together")], "none is out"),
                    "a lid shut over an empty box": ("musicbox_works", {"open": True}, [_event(1, "apart"), _event(3, "close")], "while the works lie on the table"),
                    "a track shut before the rolls run": ("musicbox_rolls", {}, [_event(1, "block"), _event(2, "start")], "before the rolls run"),
                    "a name that is not written": ("musicbox_rolls", {}, [_event(1, "start"), _event(1, "left", at=0.3)], "the scene has none")}
    result_list = page_probe.probe_results([_make_case(tool, data, event_list) for tool, data, event_list, _ in refused_dict.values()])
    for (name, (_, _, _, word)), result in zip(refused_dict.items(), result_list):
        harness.check(f"{name}: refused by name", word in result.get("error", ""), str(result)[:400])
