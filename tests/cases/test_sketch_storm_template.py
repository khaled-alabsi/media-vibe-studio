"""The `sketch_storm` web template: its contract and example hold together, every tool list knows it, and a scene compiles with its
sketches as files. On the page the storm shows several sketches at once, a pin leaves one named sketch large in the frame, the tape races
and then stands still on its named sketch, and a clear leaves the desk empty."""

import tempfile
from functools import lru_cache
from pathlib import Path

from PIL import Image

from support import harness
from support import page_probe

import config
from models.scene_plan_request import ScenePlanRequest
from models.validation_report import ValidationReport
from schemas.visual_spec import VisualSpec
from services import timeline_compile_service
from services import tool_index_service
from services import web_template_contract_service

SKETCH_ID_LIST = ["one", "two", "three", "four", "five", "six"]
READ_SCRIPT = "return window.stormState;"


@lru_cache(maxsize=None)
def _write_sketches() -> Path:
    """Give me a folder that holds one square picture per sketch id, each its own colour."""

    folder = Path(tempfile.mkdtemp())
    for number, sketch_id in enumerate(SKETCH_ID_LIST):
        Image.new(mode="RGB", size=(512, 512), color=(40 * number, 120, 200 - 30 * number)).save(folder / f"{sketch_id}.png")

    return folder


def _read_pages(time_list: list[float],
                look: str | None = None,
                script: str = READ_SCRIPT) -> list[dict | None]:
    """Compile a scene of four 4 second animations (storm, pin "two", tape on "four", clear), open the page, seek to each of
    `time_list` and give me what `script` reads there, the page's state by default; `look` is the data's look when given."""

    event_list = [("storm", []), ("pin", ["two"]), ("tape", ["four"]), ("clear", [])]
    animation_list = [{"index": number, "start": 4.0 * (number - 1), "end": 4.0 * number} for number in range(1, 5)]
    web_data = {"sketches": [{"id": sketch_id, "src": f"resource:{sketch_id}.png"} for sketch_id in SKETCH_ID_LIST]}
    if look:
        web_data["look"] = look
    spec = {"template": "sketch_storm", "header": "Roles",
            "web_data": web_data,
            "animations": [{"animation": number, "events": [{"action": action, "targets": targets}]}
                           for number, (action, targets) in enumerate(event_list, start=1)]}
    plan = ScenePlanRequest(template="sketch_storm", cast_dict={}, on_screen_dict={}, resource_dir=_write_sketches())
    timeline, report = timeline_compile_service.compile_timeline(VisualSpec.model_validate(spec),
                                                                 {"slug": "s01-roles", "duration": 16.6, "animations": animation_list},
                                                                 page_probe.TALL, 15, plan)
    harness.check("the storm scene compiles", report.ok, str([finding.as_dict() for finding in report.findings]))
    placed = page_probe.event_timing.place_event_starts(timeline=timeline)
    page_probe.theme.apply_style(page_probe.STYLE_NAME)
    page_look = dict(page_probe.theme.STYLES[page_probe.STYLE_NAME])
    page_look["NAME"] = page_probe.STYLE_NAME
    page_look["HEADER"] = page_probe.theme.find_header_colour()

    return page_probe.probe([{"templatesDir": str(page_probe.PAGES), "timeline": placed, "style": page_look, "seek": time,
                              "expression": f"async () => {{{script}}}"} for time in time_list])


READ_FILTERS = "return [...document.querySelectorAll('#room img')].map((image) => getComputedStyle(image).filter);"


def test_the_negative_look_shows_every_picture_as_film_held_to_the_light_and_paper_shows_it_as_it_is():
    # The owner asked for the opening tape's pictures "how they will look like if you put them to the light ... not too
    # much detail, but they have specific colours": the `negative` look turns light and dark around, tints with the film's
    # amber and softens each picture; `paper`, the default, leaves the picture as it is.
    negative_list, plain_list = _read_pages(time_list=[9.0], look="negative", script=READ_FILTERS) + _read_pages(time_list=[9.0], script=READ_FILTERS)
    harness.check("with the negative look every picture is turned around, tinted and softened",
                  bool(negative_list) and all("invert(1)" in one and "sepia" in one and "blur" in one for one in negative_list), str(negative_list[:2]))
    harness.check("with no look given every picture is shown as it is", bool(plain_list) and all(one == "none" for one in plain_list), str(plain_list[:2]))


READ_SHOWN_TAPES = "return [...document.querySelectorAll('#room .sheet .tape')].filter((tape) => getComputedStyle(tape).display !== 'none').length;"


def test_a_negative_frame_is_held_to_the_light_never_taped_to_a_wall():
    # The owner, of a pinned picture in the negative look: "Why it has this effect that is pinned on a wall or something
    # with a tape?" A film frame held up to the light has no tape strips; the paper look keeps them.
    negative_count, paper_count = _read_pages(time_list=[5.0], look="negative", script=READ_SHOWN_TAPES) + _read_pages(time_list=[5.0], script=READ_SHOWN_TAPES)
    harness.check("the pinned negative frame shows no tape strip", negative_count == 0, str(negative_count))
    harness.check("the pinned paper sketch keeps its tape strips", (paper_count or 0) >= 2, str(paper_count))


def test_the_storm_contract_and_example_hold_together_and_every_tool_list_knows_it():
    contract = web_template_contract_service.load_web_template_contracts()["sketch_storm"]
    report = ValidationReport(subject="sketch_storm")
    web_template_contract_service.check_scene(template="sketch_storm", scene_data=contract.example["data"], events=contract.example["events"], report=report)
    harness.check("the example passes the contract", report.ok, str([finding.as_dict() for finding in report.findings]))
    harness.check("the actions are storm, pin, tape and clear", sorted(contract.actions) == ["clear", "pin", "storm", "tape"], str(sorted(contract.actions)))
    page_text = (config.PLAYBOOK_ROOT / "renderer_web" / "templates" / "sketch_storm.html").read_text(encoding="utf-8")
    harness.check("the page has a branch for each action", all(f'"{action}"' in page_text for action in contract.actions))
    use_case_list = tool_index_service.load_use_cases()
    harness.check("sketch_storm is the home of one use case", tool_index_service.find_tools_with_two_homes(use_case_list) == []
                  and "sketch_storm" not in tool_index_service.find_tools_without_home(use_case_list))
    harness.check("sketch_storm is offered in a tall video", "sketch_storm" in config.settings.render.tall_templates)
    harness.check("the tool index names sketch_storm", "- `sketch_storm`:" in tool_index_service.TOOL_INDEX_FILE.read_text(encoding="utf-8"))


def test_a_slowed_storm_keeps_the_desk_full_until_the_next_event():
    # a storm slowed by `step` over a long first animation ran out of sketches seconds before the pin, leaving an empty desk
    animation_list = [{"index": 1, "start": 0.0, "end": 9.0}, {"index": 2, "start": 9.0, "end": 12.0}]
    spec = {"template": "sketch_storm", "header": "Roles",
            "web_data": {"sketches": [{"id": sketch_id, "src": f"resource:{sketch_id}.png"} for sketch_id in SKETCH_ID_LIST]},
            "animations": [{"animation": 1, "events": [{"action": "storm", "targets": [], "seconds": 4, "step": 0.42}]},
                           {"animation": 2, "events": [{"action": "pin", "targets": ["two"]}]}]}
    plan = ScenePlanRequest(template="sketch_storm", cast_dict={}, on_screen_dict={}, resource_dir=_write_sketches())
    timeline, report = timeline_compile_service.compile_timeline(VisualSpec.model_validate(spec),
                                                                 {"slug": "s01-roles", "duration": 12.6, "animations": animation_list},
                                                                 page_probe.TALL, 15, plan)
    harness.check("the slowed storm scene compiles", report.ok, str([finding.as_dict() for finding in report.findings]))
    placed = page_probe.event_timing.place_event_starts(timeline=timeline)
    page_probe.theme.apply_style(page_probe.STYLE_NAME)
    look = dict(page_probe.theme.STYLES[page_probe.STYLE_NAME])
    look["NAME"] = page_probe.STYLE_NAME
    look["HEADER"] = page_probe.theme.find_header_colour()
    state_list = page_probe.probe([{"templatesDir": str(page_probe.PAGES), "timeline": placed, "style": look, "seek": time,
                                    "expression": f"async () => {{{READ_SCRIPT}}}"} for time in (2.0, 5.0, 7.5, 8.7)])
    for time, state in zip((2.0, 5.0, 7.5, 8.7), state_list):
        harness.check(f"at {time} s the desk holds a sketch", state["onScreen"] >= 1, str(state))


def test_the_storm_fills_the_desk_then_one_sketch_stays_then_the_tape_stops_on_its_sketch():
    storm, pinned, racing, stopped, cleared = _read_pages(time_list=[2.0, 6.5, 8.6, 11.8, 15.5])
    harness.check("in the storm several sketches are on the screen at once", storm["onScreen"] >= 2, str(storm))
    harness.check("after the pin the named sketch stays", pinned["pinned"] == "two", str(pinned))
    harness.check("the tape races at its start", racing["tapeSpeed"] > 0, str(racing))
    # a tape of four rounds of eight sketches ran past at up to 27 sketches a second, "too fast" for the owner: now it passes
    # 1.8 a second on average, so at most about 4 at its fastest
    frame_pitch = racing["frame"]["width"] * 0.72 + 26
    harness.check("the tape never passes more than 4 sketches a second", racing["tapeSpeed"] <= 4.0 * frame_pitch,
                  f"{racing['tapeSpeed'] / frame_pitch:.1f} sketches a second")
    harness.check("the tape shows sketches from its first moment, never an empty frame", racing["tapeVisible"] > 0, str(racing))
    harness.check("the tape stands still on its named sketch at its end", stopped["tapeSpeed"] == 0 and stopped["pinned"] == "four", str(stopped))
    harness.check("after the clear the desk is empty", cleared["onScreen"] == 0 and cleared["pinned"] is None, str(cleared))
