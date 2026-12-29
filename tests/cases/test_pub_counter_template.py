"""The pub counter look's web template (`pub_counter`), read off the drawn page: two drinks are served beside the disguise; seen from the side the glasses are
empty and the disguise is gone; and a plan the counter cannot follow is refused by name. The contract and list cases need no page."""

from support import harness
from support import page_probe

import config
from graph.nodes import finalize_run_node
from models.validation_report import ValidationReport
from services import web_template_contract_service

COUNTER = "pub_counter"
READ_STATE = "return window.pubCounterState;"
HIDING, LEAVING = {"view": "hiding"}, {"view": "leaving"}


def _event(animation: int, action: str, at: float = 0.0) -> tuple[int, dict]:
    return animation, {"action": action, "targets": [], "at": at}


def _make_case(data: dict, event_list: list[tuple[int, dict]], time: float = page_probe.LATE) -> dict:
    return page_probe.make_case(COUNTER, data, event_list, READ_STATE, time=time, resolution=page_probe.TALL)


def test_the_contract_holds_and_every_list_knows_the_tool():
    render = config.settings.render
    report = ValidationReport(subject=COUNTER)
    example = web_template_contract_service.load_web_template_contracts()[COUNTER].example
    web_template_contract_service.check_scene(template=COUNTER, scene_data=example["data"], events=example["events"], report=report)
    harness.check("the example passes its own contract", report.ok, str(report.as_dict()))
    harness.check("it is offered in a tall video alone and with no headline",
                  COUNTER in render.tall_templates and COUNTER in render.tall_only_templates and COUNTER in render.no_headline_templates)
    harness.check("the subtitles stay on", COUNTER not in finalize_run_node.WORD_WRITING_TEMPLATES)


def test_every_picture_of_the_counter_lies_in_the_assets():
    folder = config.WEB_TEMPLATES_DIR.parents[1] / "assets" / "pub-counter"
    found_list = sorted(path.stem for path in folder.glob("*.jpg"))
    harness.check("the four pictures are there", found_list == ["hiding", "side-gone", "side-there", "there"], str(found_list))


def test_each_view_shows_its_change_at_the_word_and_not_before():
    for data, action in ((HIDING, "served"), (LEAVING, "gone")):
        event_list = [_event(1, "look"), _event(2, action)]
        [before, after] = page_probe.probe([_make_case(data, event_list, time=time) for time in (1.0, 8.7)])
        harness.check(f"{action}: only the first picture at first", before["shown"] == [1, 0], str(before))
        harness.check(f"{action}: the second picture at the end", after["shown"] == [1, 1], str(after))
        harness.check(f"{action}: the camera goes nearer all the time", 1 <= before["near"] < after["near"] <= 1.1, str((before, after)))


def test_a_plan_the_counter_cannot_follow_is_refused_by_name():
    refused_dict = {"gone in the wrong view": (HIDING, [_event(1, "gone")], "belongs to the other view"),
                    "served twice": (HIDING, [_event(1, "served"), _event(2, "served")], "comes twice"),
                    "gone too late": (LEAVING, [_event(1, "look"), _event(3, "gone", 0.8)], "the scene ends before")}
    result_list = page_probe.probe_results([_make_case(data, event_list) for data, event_list, _ in refused_dict.values()])
    for (name, (_, _, word)), result in zip(refused_dict.items(), result_list):
        harness.check(f"{name}: refused by name", word in result.get("error", ""), str(result)[:400])
