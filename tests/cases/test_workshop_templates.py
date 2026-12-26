"""The web templates of the motorcycle in pieces (`workshop_quote`, `workshop_motorcycle`), read off the drawn pages: the person's words come up under their
photo while they are spoken, the motorcycle is whole until the word of the crash and lies in pieces after it, the helmet is crushed only at its word, a new
motorcycle grows round the engine, and a plan the workshop cannot follow is refused by name. The contract and list cases need no page."""

import tempfile
from functools import lru_cache
from pathlib import Path

from PIL import Image

from support import harness
from support import page_probe

import config
from graph.nodes import finalize_run_node
from models.validation_report import ValidationReport
from services import highway_asset_files
from services import photo_face_service
from services import quote_face_service
from services import timeline_compile_service
from services import unchanged_picture_service
from services import web_template_contract_service

WORKSHOP_TOOL_LIST = ["workshop_quote", "workshop_motorcycle"]
SUBTITLE_TOP = 1660                                            # the subtitles of a tall video stand under this line
SAFE_SIDE = 60                                                 # a tyre may stand in the band a phone's player can cut off, never on the edge
PART_COUNT = 13
FACE = {"x": 0.35, "y": 0.2, "w": 0.3, "h": 0.2}
QUOTE = "Now I know that if I want to take a demon ride and I don't want to die ... then I shouldn't take it."
READ_STATE = "return window.workshopState;"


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
    if "src" in data:
        case["timeline"]["data"]["photo_faces"] = [{"src": data["src"], "faces": [FACE]}]
    case["timeline"]["layoutOnly"] = True

    return case


def _make_quote(**extra: bool | str) -> dict:
    return {"src": _write_picture(1600, 1300), "words": QUOTE, **extra}


def _read_workshop(event_list: list[tuple[int, dict]], time_list: tuple[float, ...]) -> list[dict]:
    """Give me what a viewer sees in the workshop at each of these seconds."""

    return page_probe.probe([_make_case("workshop_motorcycle", {}, event_list, time=time) for time in time_list])


def _check_stands_in_the_frame(name: str, box: dict) -> None:
    harness.check(f"{name}: it stands whole in the picture and over the subtitles",
                  box["left"] >= SAFE_SIDE and box["right"] <= 1080 - SAFE_SIDE and box["top"] > 0 and box["bottom"] < SUBTITLE_TOP, str(box))


def test_each_workshop_contract_holds_and_every_list_knows_its_tool():
    contract_dict = web_template_contract_service.load_web_template_contracts()
    render = config.settings.render
    for tool in WORKSHOP_TOOL_LIST:
        contract = contract_dict[tool]
        report = ValidationReport(subject=tool)
        web_template_contract_service.check_scene(template=tool, scene_data=contract.example["data"], events=contract.example["events"], report=report)
        harness.check(f"{tool}: the example passes its own contract", report.ok, str(report.as_dict()))
        harness.check(f"{tool}: it is offered in a tall video alone and with no headline",
                      tool in render.tall_templates and tool in render.tall_only_templates and tool in render.no_headline_templates)
    harness.check("the photo comes with the face found on it", "workshop_quote" in photo_face_service.FACE_READING_TOOLS)
    harness.check("the words under the photo need no subtitles over them", "workshop_quote" in finalize_run_node.WORD_WRITING_TEMPLATES)
    harness.check("the motorcycle does not write what the voice says, so the subtitles stay", "workshop_motorcycle" not in finalize_run_node.WORD_WRITING_TEMPLATES)
    harness.check("the words follow the voice", "workshop_quote" in timeline_compile_service.SPOKEN_WORD_TEMPLATES)
    harness.check("the words change the picture all the while", "workshop_quote" in unchanged_picture_service.ALWAYS_CHANGING_TOOLS)
    harness.check("the words at the end are no second quotation", "workshop_quote" in quote_face_service.OPENING_QUOTATION_TOOLS)
    target_set = {target for target, _, _ in highway_asset_files.HIGHWAY_FILES}
    surface_set = {f"highway/surfaces/{name}_{kind}.jpg" for name in ("whitewashed_brick", "concrete_floor_worn_001", "weathered_brown_planks") for kind in ("Diffuse", "nor_gl", "Rough")}
    harness.check("a new machine fetches every surface of the workshop", surface_set <= target_set, str(surface_set - target_set))


def test_the_words_come_up_on_the_print_while_they_are_spoken():
    [first, middle, last] = page_probe.probe([_make_case("workshop_quote", _make_quote(), [_event(1, "write")], time=time) for time in (0.0, 4.5, 8.9)])
    harness.check("the words come up one after the other", first["writtenCount"] <= 1 < middle["writtenCount"] < last["writtenCount"] == last["wordCount"], str(middle)[:300])
    harness.check("the whole quotation stands under the photo", " ".join(row["text"] for row in last["rowList"]) == f"“{QUOTE.replace(chr(39), '’')}”", str(last["rowList"]))
    harness.check("every line stands inside a phone's picture",
                  all(row["x"] >= 120 and row["x"] + row["width"] <= 1080 - 120 and row["y"] <= 1500 for row in last["rowList"]), str(last["rowList"]))
    harness.check("the letters are large enough to read", all(row["size"] >= 40 for row in last["rowList"]), str(last["rowList"]))
    harness.check("the face is whole on the print", last["photo"]["top"] <= FACE["y"] and last["photo"]["bottom"] >= FACE["y"] + FACE["h"], str(last["photo"]))
    harness.check("the motorcycle stands whole under it, the helmet on its seat", len(last["standing"]) == PART_COUNT and last["helmet"] == "seat" and not last["isNew"], str(last)[-600:])


def test_the_print_at_the_end_holds_every_word_over_the_new_motorcycle():
    [first] = page_probe.probe([_make_case("workshop_quote", _make_quote(still=True, motorcycle="anew"), [_event(1, "write")], time=0.0)])
    harness.check("all words stand there at once", first["writtenCount"] == first["wordCount"], str(first)[:300])
    harness.check("the motorcycle under them is the new one", first["isNew"] and len(first["standing"]) == PART_COUNT, str(first)[-400:])


def test_the_motorcycle_is_whole_until_the_crash_and_lies_in_pieces_after_it():
    event_list = [_event(1, "stand"), _event(1, "crash", at=0.6), _event(2, "helmet"), _event(3, "crush", at=0.1), _event(3, "pieces", at=0.6)]
    state_list = _read_workshop(event_list=event_list, time_list=(0.5, 5.5, 9.9))
    harness.check("first it stands whole, the helmet on its seat", len(state_list[0]["standing"]) == PART_COUNT and state_list[0]["helmet"] == "seat", str(state_list[0]))
    _check_stands_in_the_frame("the motorcycle", state_list[0]["box"])
    harness.check("then every part lies on the floor, and the helmet is still whole", len(state_list[1]["lying"]) == PART_COUNT and not state_list[1]["standing"] and state_list[1]["helmet"] == "floor", str(state_list[1]))
    harness.check("the viewer sees the whole helmet", state_list[1]["helmetBox"]["left"] > 120 and state_list[1]["helmetBox"]["right"] < 960, str(state_list[1]["helmetBox"]))
    harness.check("only at its word the helmet is crushed", state_list[2]["helmet"] == "crushed", str(state_list[2]))


def test_a_new_motorcycle_grows_round_the_engine():
    event_list = [_event(1, "strip"), _event(2, "build"), _event(3, "done", at=0.8)]
    state_list = _read_workshop(event_list=event_list, time_list=(0.0, 3.3, 5.5, 9.9))
    harness.check("first the old one stands there", len(state_list[0]["standing"]) == PART_COUNT and not state_list[0]["isNew"], str(state_list[0]))
    harness.check("then the engine is alone", state_list[1]["standing"] == ["engine"], str(state_list[1]))
    harness.check("then new parts come one by one", 1 < len(state_list[2]["standing"]) < PART_COUNT and state_list[2]["isNew"], str(state_list[2]))
    harness.check("at the end the new one stands whole", len(state_list[3]["standing"]) == PART_COUNT and state_list[3]["isNew"], str(state_list[3]))
    _check_stands_in_the_frame("the new motorcycle", state_list[3]["box"])
    harness.check("no helmet lies there where nobody speaks of one", all(state["helmet"] == "none" for state in state_list), str(state_list[3]))


def test_a_scene_can_open_on_the_engine_alone():
    [first] = _read_workshop(event_list=[_event(1, "build", at=0.2)], time_list=(0.0,))
    harness.check("the engine is there alone before the first part comes", first["standing"] == ["engine"], str(first))


def test_a_plan_the_workshop_cannot_follow_is_refused_by_name():
    refused_dict = {"a helmet on the floor before the crash": ([_event(1, "stand"), _event(2, "helmet")], "after the \"crash\""),
                    "a truck while the parts still fall": ([_event(1, "crash"), _event(1, "crush", at=0.2)], "parts still fall"),
                    "a new motorcycle out of the crash": ([_event(1, "crash"), _event(2, "build")], "engine alone"),
                    "twelve parts in one second": ([_event(1, "build"), _event(1, "done", at=0.3)], "too short"),
                    "a second crash": ([_event(1, "crash"), _event(2, "crash")], "one crash")}
    result_list = page_probe.probe_results([_make_case("workshop_motorcycle", {}, events) for events, _ in refused_dict.values()])
    for (name, (_, word)), result in zip(refused_dict.items(), result_list):
        harness.check(f"{name}: refused by name", word in result.get("error", ""), str(result)[:400])
