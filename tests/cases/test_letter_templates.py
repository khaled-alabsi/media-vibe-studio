"""The flying letter look's web templates (`letter_desk`, `letter_flight`), read off the drawn page: the letter is written, folds itself into a paper aeroplane and
flies off; over the sea it takes ice, falls and is caught, or it leaves an empty sea; and a plan the letter cannot follow is refused by name. The contract and
list cases need no page."""

from support import harness
from support import page_probe

import config
from graph.nodes import finalize_run_node
from models.validation_report import ValidationReport
from services import highway_asset_files
from services import web_template_contract_service

DESK, FLIGHT = "letter_desk", "letter_flight"
READ_STATE = "return window.letterState;"
LINE_LIST = ["Dear Anna,", "the ship leaves tonight.", "Keep my chair by the window.", "Yours, Tom"]


def _event(animation: int, action: str, at: float = 0.0) -> tuple[int, dict]:
    return animation, {"action": action, "targets": [], "at": at}


def _make_case(tool: str, data: dict, event_list: list[tuple[int, dict]], time: float = page_probe.LATE) -> dict:
    """Give me a probe case of the tall frame, drawn in the quick way the layout checks use."""

    case = page_probe.make_case(tool, {"lines": LINE_LIST, **data}, event_list, READ_STATE, time=time, resolution=page_probe.TALL)
    case["timeline"]["layoutOnly"] = True

    return case


def test_the_contracts_hold_and_every_list_knows_the_tools():
    contract_dict = web_template_contract_service.load_web_template_contracts()
    render = config.settings.render
    for tool in (DESK, FLIGHT):
        report = ValidationReport(subject=tool)
        example = contract_dict[tool].example
        web_template_contract_service.check_scene(template=tool, scene_data=example["data"], events=example["events"], report=report)
        harness.check(f"{tool}: the example passes its own contract", report.ok, str(report.as_dict()))
        harness.check(f"{tool}: it is offered in a tall video alone and with no headline",
                      tool in render.tall_templates and tool in render.tall_only_templates and tool in render.no_headline_templates)
        harness.check(f"{tool}: the subtitles stay on", tool not in finalize_run_node.WORD_WRITING_TEMPLATES)


def test_every_sky_of_the_sea_is_fetched_with_the_assets():
    source = (config.WEB_TEMPLATES_DIR.parent / "kit" / "letter_kit.mjs").read_text(encoding="utf-8")
    target_list = [target for target, _, _ in highway_asset_files.HIGHWAY_FILES if target.startswith("highway/skies/") and f"downloaded/{target}" in source]
    harness.check("the three skies have a download address", len(target_list) == source.count("assets/downloaded/") == 3, str(target_list))


def test_the_letter_is_written_folds_and_flies_off():
    event_list = [_event(1, "write"), _event(2, "fold"), _event(3, "fly", 0.5)]
    case_list = [_make_case(DESK, {"already": 1}, event_list, time=time) for time in (0.1, 2.9, 5.0, 7.3, 9.2)]
    [begun, written, folding, folded, gone] = page_probe.probe(case_list)
    harness.check("only the first line stands there at the start", begun["written"] < 0.4 and begun["folded"] == 0, str(begun))
    harness.check("the whole letter is written before it folds", written["written"] == 1 and written["folded"] == 0, str(written))
    harness.check("it folds slowly", 0 < folding["folded"] < 1, str(folding))
    harness.check("it is an aeroplane before it flies", folded["folded"] == 1 and folded["gone"] == 0, str(folded))
    harness.check("it has left the picture at the end", gone["gone"] == 1 and gone["middle"]["y"] < 0, str(gone))


def test_the_aeroplane_takes_ice_falls_and_is_caught():
    event_list = [_event(1, "ice"), _event(2, "fall"), _event(3, "catch")]
    [iced, falling, caught] = page_probe.probe([_make_case(FLIGHT, {"sky": "storm"}, event_list, time=time) for time in (2.9, 5.5, 9.0)])
    harness.check("ice lies on the wings before it falls", iced["ice"] > 0.8 and iced["falling"] == 0, str(iced))
    harness.check("it falls towards the waves", 0 < falling["falling"] < 1 and falling["high"] < iced["high"], str(falling))
    harness.check("it is caught over the waves, never in them", caught["saved"] == 1 and 3 < caught["high"] < falling["high"], str(caught))
    for state in (iced, falling, caught):
        harness.check("the aeroplane stands in the picture", 120 < state["middle"]["x"] < 960 and 240 < state["middle"]["y"] < 1500, str(state))


def test_the_aeroplane_leaves_an_empty_sea():
    event_list = [_event(1, "glide"), _event(1, "leave", 0.5)]
    [here, away, empty] = page_probe.probe([_make_case(FLIGHT, {"sky": "evening"}, event_list, time=time) for time in (1.0, 5.0, 9.0)])
    harness.check("it is there at first", here["seen"] == 1 and here["gone"] == 0, str(here))
    harness.check("it grows small at the horizon", 0 < away["gone"] < 1 and away["seen"] > 0.5 and away["middle"]["y"] > 240, str(away))
    harness.check("only the sea is left", empty["seen"] == 0, str(empty))


def test_a_plan_the_letter_cannot_follow_is_refused_by_name():
    storm = {"sky": "storm"}
    refused_dict = {"lines nobody writes": (DESK, {"already": 1}, [_event(1, "fold")], "are never written"),
                    "a writing with nothing left": (DESK, {}, [_event(1, "write")], "no line left to write"),
                    "more lines than the letter has": (DESK, {"already": 9}, [_event(1, "near")], "lines stand at the start"),
                    "a flight before the folding": (DESK, {}, [_event(1, "fold"), _event(1, "fly", 0.5)], "before it is folded"),
                    "a folding with no time": (DESK, {}, [_event(1, "near"), _event(3, "fold", 0.5)], "the scene ends before"),
                    "a fall nobody catches": (FLIGHT, storm, [_event(1, "fall")], "nobody catches it"),
                    "a catch with no fall": (FLIGHT, storm, [_event(1, "catch")], "no `fall` before it"),
                    "a fall too short to see": (FLIGHT, storm, [_event(1, "fall"), _event(1, "catch", 0.3)], "too short to be seen"),
                    "a fall that hangs in the air": (FLIGHT, storm, [_event(1, "fall"), _event(3, "catch")], "hangs in the air"),
                    "a leaving too late": (FLIGHT, {"sky": "evening"}, [_event(1, "glide"), _event(3, "leave", 0.6)], "before the scene ends")}
    result_list = page_probe.probe_results([_make_case(tool, data, event_list) for tool, data, event_list, _ in refused_dict.values()])
    for (name, (_, _, _, word)), result in zip(refused_dict.items(), result_list):
        harness.check(f"{name}: refused by name", word in result.get("error", ""), str(result)[:400])
