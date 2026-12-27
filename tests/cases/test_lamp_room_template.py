"""The lamplight look's web template (`lamp_room`), read off the drawn page: by day the furniture is taken until only the lamp is left; seen from the child's bed
the eyes open, one dress hangs there and in the morning two; and a plan the room cannot follow is refused by name. The contract and list cases need no page."""

from support import harness
from support import page_probe

import config
from graph.nodes import finalize_run_node
from models.validation_report import ValidationReport
from services import web_template_contract_service

ROOM = "lamp_room"
READ_STATE = "return window.lampRoomState;"
DAY, BED = {"view": "day"}, {"view": "bed"}


def _event(animation: int, action: str, at: float = 0.0) -> tuple[int, dict]:
    return animation, {"action": action, "targets": [], "at": at}


def _make_case(data: dict, event_list: list[tuple[int, dict]], time: float = page_probe.LATE) -> dict:
    return page_probe.make_case(ROOM, data, event_list, READ_STATE, time=time, resolution=page_probe.TALL)


def test_the_contract_holds_and_every_list_knows_the_tool():
    render = config.settings.render
    report = ValidationReport(subject=ROOM)
    example = web_template_contract_service.load_web_template_contracts()[ROOM].example
    web_template_contract_service.check_scene(template=ROOM, scene_data=example["data"], events=example["events"], report=report)
    harness.check("the example passes its own contract", report.ok, str(report.as_dict()))
    harness.check("it is offered in a tall video alone and with no headline",
                  ROOM in render.tall_templates and ROOM in render.tall_only_templates and ROOM in render.no_headline_templates)
    harness.check("the subtitles stay on", ROOM not in finalize_run_node.WORD_WRITING_TEMPLATES)


def test_every_picture_of_the_room_lies_in_the_assets():
    folder = config.WEB_TEMPLATES_DIR.parents[1] / "assets" / "lamp-room"
    found_list = sorted(path.stem for path in folder.glob("*.jpg"))
    harness.check("the seven pictures are there", found_list == ["chairs", "empty", "first", "home", "morning", "night", "table"], str(found_list))


def test_the_furniture_is_taken_until_only_the_lamp_is_left():
    event_list = [_event(1, "look"), _event(2, "taken")]
    [full, taking, bare] = page_probe.probe([_make_case(DAY, event_list, time=time) for time in (1.0, 4.6, 8.7)])
    harness.check("the furnished room stands there at first", full["shown"] == [1, 0, 0, 0] and full["open"] == 1, str(full))
    harness.check("the cabinet goes first and the table last", taking["shown"][1] == 1 and taking["shown"][3] == 0, str(taking))
    harness.check("only the lamp is left at the end", bare["shown"][3] == 1, str(bare))
    harness.check("the camera goes nearer all the time", full["near"] < taking["near"] < bare["near"] <= 1.07, str((full, taking, bare)))


def test_the_child_wakes_and_the_cloth_becomes_two_dresses():
    event_list = [_event(1, "wake"), _event(2, "first"), _event(3, "morning")]
    [shut, awake, one, two] = page_probe.probe([_make_case(BED, event_list, time=time) for time in (0.0, 2.5, 5.0, 8.7)])
    harness.check("the eyes are shut at the start", shut["open"] == 0, str(shut))
    harness.check("the eyes are open and the cloth lies on the table", awake["open"] == 1 and awake["shown"] == [1, 0, 0], str(awake))
    harness.check("the first dress hangs there on its own", one["shown"] == [1, 1, 0], str(one))
    harness.check("two dresses hang there in the morning", two["shown"] == [1, 1, 1], str(two))


def test_a_plan_the_room_cannot_follow_is_refused_by_name():
    refused_dict = {"sewing by day": (DAY, [_event(1, "first")], "belongs to the other view"),
                    "taken twice": (DAY, [_event(1, "taken"), _event(2, "taken")], "comes twice"),
                    "taken too late": (DAY, [_event(1, "look"), _event(3, "taken", 0.6)], "the scene ends before"),
                    "a waking in the middle": (BED, [_event(1, "look"), _event(2, "wake")], "`wake` opens the scene"),
                    "a morning with no first dress": (BED, [_event(1, "wake"), _event(2, "morning")], "put `first` before it"),
                    "a morning too soon": (BED, [_event(1, "first"), _event(1, "morning", 0.1)], "before the first dress hangs there")}
    result_list = page_probe.probe_results([_make_case(data, event_list) for data, event_list, _ in refused_dict.values()])
    for (name, (_, _, word)), result in zip(refused_dict.items(), result_list):
        harness.check(f"{name}: refused by name", word in result.get("error", ""), str(result)[:400])
