"""The hidden globe's web template (`hidden_globe`), read off the drawn page: the closet's door opens, the camera goes to the globe, the name flags leave
one after the other; and an order the globe cannot follow is refused by name. The contract and picture cases need no page."""

from support import harness
from support import page_probe

import config
from graph.nodes import finalize_run_node
from models.validation_report import ValidationReport
from services import web_template_contract_service

GLOBE = "hidden_globe"
READ_STATE = "return window.hiddenGlobeState;"
CLOSET, FLAGS = {"set": "mark-twain", "start": "closet"}, {"set": "mark-twain", "start": "flags"}
ROOT = config.WEB_TEMPLATES_DIR.parents[1]


def _event(animation: int, action: str, at: float = 0.0) -> tuple[int, dict]:
    return animation, {"action": action, "targets": [], "at": at}


def _make_case(data: dict, event_list: list[tuple[int, dict]], time: float = page_probe.LATE) -> dict:
    return page_probe.make_case(GLOBE, data, event_list, READ_STATE, time=time, resolution=page_probe.TALL)


def test_the_contract_holds_and_every_list_knows_the_tool():
    render = config.settings.render
    report = ValidationReport(subject=GLOBE)
    example = web_template_contract_service.load_web_template_contracts()[GLOBE].example
    web_template_contract_service.check_scene(template=GLOBE, scene_data=example["data"], events=example["events"], report=report)
    harness.check("the example passes its own contract", report.ok, str(report.as_dict()))
    harness.check("it is offered in a tall video alone and with no headline",
                  GLOBE in render.tall_templates and GLOBE in render.tall_only_templates and GLOBE in render.no_headline_templates)
    harness.check("the subtitles stay on", GLOBE not in finalize_run_node.WORD_WRITING_TEMPLATES)


def test_every_set_of_pictures_is_whole():
    set_list = web_template_contract_service.load_web_template_contracts()[GLOBE].data_schema["properties"]["set"]["enum"]
    wanted_list = sorted([f"door-{opened:03d}" for opened in range(0, 101, 4)] + [f"flags-{gone:03d}" for gone in range(0, 401, 5)])
    for name in set_list:
        found_list = sorted(path.stem for path in (ROOT / "assets" / "hidden-globe" / name).glob("*.webp"))
        harness.check(f"{name}: 26 pictures of the door and 81 of the flags are there", found_list == wanted_list, str(found_list))


def test_the_door_opens_and_the_camera_goes_to_the_globe():
    event_list = [_event(1, "open"), _event(2, "near", 0.2)]          # they begin at 0 and 3.6 seconds of a scene of 9.6
    [shut, opening, wide, near] = page_probe.probe([_make_case(CLOSET, event_list, time=time) for time in (0.0, 1.25, 3.4, 9.4)])
    harness.check("the closet is shut at first", shut["done"] == 0 and shut["shown"] == ["door-000.webp"], str(shut))
    harness.check("two neighbouring pictures lie over each other while it opens", 40 < opening["done"] < 60 and len(opening["shown"]) == 2, str(opening))
    harness.check("then the whole closet is open", wide["shown"] == ["door-100.webp"] and wide["camera"]["near"] < 1.05, str(wide))
    harness.check("the camera ends near the globe", near["camera"]["near"] > 1.35 and near["camera"]["y"] < 0.47, str(near))


def test_the_flags_leave_one_after_the_other():
    event_list = [_event(1, "next"), _event(1, "next", 0.6), _event(2, "next", 0.2), _event(3, "next", 0.2)]          # at 0, 1.8, 3.6 and 6.6 seconds
    [home, one, two, three, all_gone] = page_probe.probe([_make_case(FLAGS, event_list, time=time) for time in (0.0, 1.6, 3.4, 6.0, 9.4)])
    harness.check("all four flags stand at home at first", home["shown"] == ["flags-000.webp"], str(home))
    done_list = [state["done"] for state in (one, two, three, all_gone)]
    harness.check("one more has gone after each step, the last ones too", done_list == [100, 200, 300, 400], str(done_list))
    harness.check("the camera stays on the whole table", all_gone["camera"]["near"] < 1.05, str(all_gone))


def test_the_camera_passes_along_the_fallen_flags_once_all_have_gone_defect():
    # Defect: after the last flag nothing could move any more, and a scene of 16 seconds was refused as a picture that hardly changes.
    # Fix: `near` on the table goes down to the fallen flags and passes along them, from the first name to the last.
    event_list = [_event(1, "next"), _event(1, "next", 0.45), _event(1, "next", 0.9), _event(2, "next", 0.6), _event(3, "near", 0.2)]     # near at 6.6 s
    case_list = [_make_case(FLAGS, event_list, time=time) for time in (6.5, 8.7, 12.5)]
    for case in case_list:
        case["timeline"]["duration"] = 14.0
    [before, first, last] = page_probe.probe(case_list)
    harness.check("the whole table shows until the last flag lies there", before["camera"]["near"] < 1.05 and before["done"] == 400, str(before))
    harness.check("then the camera is near the first fallen flag", first["camera"]["near"] > 1.55 and first["camera"]["x"] < 0.35, str(first))
    harness.check("and ends at the last one, as near, never back the other way", last["camera"]["near"] > 1.55 and last["camera"]["x"] > 0.65, str(last))


def test_an_order_the_globe_cannot_follow_is_refused_by_name():
    refused_dict = {"a flag in the closet": (CLOSET, [_event(1, "open"), _event(3, "next")], "in the closet there is none"),
                    "a door on the table": (FLAGS, [_event(1, "open")], "belongs to the closet"),
                    "a door that opens twice": (CLOSET, [_event(1, "open"), _event(3, "open")], "comes twice"),
                    "going near a shut door": (CLOSET, [_event(1, "near")], "put `open` before it"),
                    "going down before the last flag has gone": (FLAGS, [_event(1, "next"), _event(2, "near")], "put it after the last `next`"),
                    "a fifth flag": (FLAGS, [_event(1, "next"), _event(1, "next", 0.5), _event(2, "next"), _event(2, "next", 0.8), _event(3, "next", 0.4)], "all of them have gone"),
                    "two steps at once": (CLOSET, [_event(1, "open"), _event(1, "near", 0.3)], "is over: put it at least 2.4 seconds"),
                    "a step too late": (CLOSET, [_event(1, "look"), _event(3, "open", 0.6)], "the scene ends before")}
    result_list = page_probe.probe_results([_make_case(data, event_list) for data, event_list, _ in refused_dict.values()])
    for (name, (_, _, word)), result in zip(refused_dict.items(), result_list):
        harness.check(f"{name}: refused by name", word in result.get("error", ""), str(result)[:400])
