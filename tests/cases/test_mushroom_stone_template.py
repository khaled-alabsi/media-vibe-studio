"""The mushroom look's web template (`mushroom_stone`), read off the drawn page: the stone's edge stirs, the mushroom lifts it and opens, and a meadow follows; and
an order the mushroom cannot follow is refused by name. The contract and picture cases need no page."""

from support import harness
from support import page_probe

import config
from graph.nodes import finalize_run_node
from models.validation_report import ValidationReport
from services import web_template_contract_service

STONE = "mushroom_stone"
READ_STATE = "return window.mushroomStoneState;"
CLOSED, STIRRED = {"start": "closed"}, {"start": "stirred"}


def _event(animation: int, action: str, at: float = 0.0) -> tuple[int, dict]:
    return animation, {"action": action, "targets": [], "at": at}


def _make_case(data: dict, event_list: list[tuple[int, dict]], time: float = page_probe.LATE) -> dict:
    return page_probe.make_case(STONE, data, event_list, READ_STATE, time=time, resolution=page_probe.TALL)


def test_the_contract_holds_and_every_list_knows_the_tool():
    render = config.settings.render
    report = ValidationReport(subject=STONE)
    example = web_template_contract_service.load_web_template_contracts()[STONE].example
    web_template_contract_service.check_scene(template=STONE, scene_data=example["data"], events=example["events"], report=report)
    harness.check("the example passes its own contract", report.ok, str(report.as_dict()))
    harness.check("it is offered in a tall video alone and with no headline",
                  STONE in render.tall_templates and STONE in render.tall_only_templates and STONE in render.no_headline_templates)
    harness.check("the subtitles stay on", STONE not in finalize_run_node.WORD_WRITING_TEMPLATES)


def test_every_picture_of_the_growth_lies_in_the_assets():
    folder = config.WEB_TEMPLATES_DIR.parents[1] / "assets" / "mushroom-stone"
    found_list = sorted(path.stem for path in folder.glob("*.jpg"))
    wanted_list = ["meadow", *(f"yard-{grown:03d}" for grown in range(0, 101, 5))]
    harness.check("the meadow and the 21 heights are there", found_list == wanted_list, str(found_list))


def test_the_stone_stirs_and_then_waits():
    event_list = [_event(1, "look"), _event(2, "stir")]
    [flat, stirring, waiting] = page_probe.probe([_make_case(CLOSED, event_list, time=time) for time in (1.0, 4.3, 8.7)])
    harness.check("the stone lies flat at first", flat["grown"] == 0 and flat["shown"] == ["yard-000.jpg"], str(flat))
    harness.check("its edge comes up slowly", 0 < stirring["grown"] < 20, str(stirring))
    harness.check("it stays a little up, with no meadow", waiting["grown"] == 20 and waiting["shown"] == ["yard-020.jpg"], str(waiting))
    harness.check("the camera goes nearer all the time", flat["near"] < stirring["near"] < waiting["near"] <= 1.08, str((flat, stirring, waiting)))


def test_the_mushroom_lifts_the_stone_and_opens_in_step_with_the_words():
    event_list = [_event(1, "rise"), _event(3, "open")]
    [start, rising, lifted, opened] = page_probe.probe([_make_case(STIRRED, event_list, time=time) for time in (0.0, 1.6, 5.0, 8.95)])
    harness.check("the scene starts where the first one ended", start["grown"] == 20, str(start))
    harness.check("two neighbouring pictures lie over each other while it grows", 20 < rising["grown"] < 60 and len(rising["shown"]) == 2, str(rising))
    harness.check("the stone is lifted and waits", lifted["grown"] == 60, str(lifted))
    harness.check("the cap opens at the end", opened["grown"] > 95 and opened["meadow"] == 0, str(opened))


def test_an_order_the_mushroom_cannot_follow_is_refused_by_name():
    refused_dict = {"growing backwards": (CLOSED, [_event(1, "rise"), _event(3, "stir")], "only grows"),
                    "the same step twice": (CLOSED, [_event(1, "stir"), _event(3, "stir")], "only grows"),
                    "stirring twice over two scenes": (STIRRED, [_event(1, "stir")], "is over when the scene starts"),
                    "a meadow from nothing": (CLOSED, [_event(1, "rise"), _event(3, "meadow")], "put `open` before it"),
                    "two steps at once": (CLOSED, [_event(1, "stir"), _event(1, "rise", 0.3)], "is over: put it at least 2.6 seconds"),
                    "a step too late": (CLOSED, [_event(1, "look"), _event(3, "rise", 0.6)], "the scene ends before")}
    result_list = page_probe.probe_results([_make_case(data, event_list) for data, event_list, _ in refused_dict.values()])
    for (name, (_, _, word)), result in zip(refused_dict.items(), result_list):
        harness.check(f"{name}: refused by name", word in result.get("error", ""), str(result)[:400])
