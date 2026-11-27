"""Round 17, finding C14 for the agenda, app screen, atom, chapter, clock, conveyor and cycle tools: an action that moves takes
`seconds` ("How long it takes") and, when it brings in parts one by one, `step` ("Gap between the parts"), checked on the drawn page.
None of the seven has a field that holds a colour, so finding C15 has nothing to check here.

Each case builds the scene a teacher's form would save, opens the tool's page in a browser, seeks to a second just after the action
starts and reads what the page drew; the same scene with the setting left out is read as well, so a setting is shown to change the
picture and a scene without it is shown to draw what the page drew before. The page probe (`support/web_page_probe.mjs`) runs every
job in one browser. Set `D2V_PAGES_UNDER_TEST` to a folder with the layout of `renderer_web/templates` to run the cases against
another copy of the pages (the pages as they were before the round, to see each case fail first)."""

import copy
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from support import harness

import config
from schemas.visual_spec import VisualSpec
from services import timeline_compile_service

sys.path.insert(0, str(config.PLAYBOOK_ROOT / "renderer"))
import event_timing  # noqa: E402  the renderer's own placing of each event's start second
import theme  # noqa: E402  the looks' colours

PAGES = Path(os.environ.get("D2V_PAGES_UNDER_TEST") or config.WEB_TEMPLATES_DIR)
PROBE = Path(__file__).resolve().parent.parent / "support" / "web_page_probe.mjs"
ANIMATION_S = 3.0
RESOLUTION = (1920, 1080)


def _read_example(template: str) -> dict:
    contract = json.loads((config.WEB_TEMPLATES_DIR / f"{template}.contract.json").read_text(encoding="utf-8"))

    return contract["example"]


def _build_job(template: str,
               data: dict,
               events: list[dict],
               expression: str,
               seek: float | None) -> dict | str:
    """Give me one job for the page probe: the timeline the program would build for this scene, or the words of the
    refusal when the program does not accept the scene."""

    animation_number_list = sorted({event["animation"] for event in events})
    animation_spec_list = [{"animation": number, "events": [{key: value for key, value in event.items() if key != "animation"}
                                                  for event in events if event["animation"] == number]}
                      for number in animation_number_list]
    spec = {"template": template, "header": template.replace("_", " ").capitalize(), "web_data": data, "animations": animation_spec_list}
    animation_list = [{"index": number, "start": ANIMATION_S * (number - 1), "end": ANIMATION_S * number} for number in animation_number_list]
    timeline, report = timeline_compile_service.compile_timeline(
        VisualSpec.model_validate(spec), {"slug": f"s01-{template}", "animations": animation_list, "duration": ANIMATION_S * len(animation_list) + 0.5},
        RESOLUTION, 15)
    if timeline is None or not report.ok:
        return f"the program refuses the scene: {report.render_summary()}"
    timeline = event_timing.place_event_starts(timeline=timeline)
    theme.apply_style("dark")
    style = dict(theme.STYLES["dark"])
    style["NAME"] = "dark"
    style["HEADER"] = theme.find_header_colour()

    return {"templatesDir": str(PAGES), "timeline": timeline, "style": style,
            "seek": ANIMATION_S * len(animation_list) - 0.1 if seek is None else seek, "expression": expression}


def _probe(job_list: list[dict]) -> list[dict]:
    """Give me what each job's page answered: {"value": ...} or {"error": ...}."""

    with tempfile.TemporaryDirectory() as folder:
        jobs_path = Path(folder) / "jobs.json"
        output_path = Path(folder) / "results.json"
        jobs_path.write_text(json.dumps(job_list), encoding="utf-8")
        run = subprocess.run(["node", str(PROBE), "--jobs", str(jobs_path), "--output", str(output_path)],
                             capture_output=True, text=True, timeout=900, cwd=str(config.PLAYBOOK_ROOT))
        if run.returncode != 0:
            return [{"error": f"the probe failed: {run.stderr[-300:]}"}] * len(job_list)

        return json.loads(output_path.read_text(encoding="utf-8"))


# ---- what each page is asked to answer ----

def _opacities_of(selector: str) -> str:
    return (f"() => [...document.querySelectorAll({json.dumps(selector)})].map((element) => "
            "parseFloat(getComputedStyle(element).opacity))")


def _attributes_of(selector: str, attribute: str) -> str:
    return (f"() => [...document.querySelectorAll({json.dumps(selector)})].map((element) => "
            f"parseFloat(element.getAttribute({json.dumps(attribute)})))")


def _colour_beside_accent(selector: str, property_name: str) -> str:
    """The colour one element has now and the look's highlight colour as the browser writes it, to tell how far a colour has gone."""

    return ("() => { const probe = document.createElement('div'); "
            "probe.style.color = getComputedStyle(document.documentElement).getPropertyValue('--accent').trim(); "
            "document.body.appendChild(probe); const accent = getComputedStyle(probe).color; probe.remove(); "
            f"return {{now: getComputedStyle(document.querySelector({json.dumps(selector)}))[{json.dumps(property_name)}], accent}}; }}")


def _distance_to_accent(value: dict) -> float:
    """How far the colour the page drew is from the highlight colour: 0 when it has got there."""

    now = [float(part) for part in re.findall(r"[\d.]+", value["now"])[:3]]
    accent = [float(part) for part in re.findall(r"[\d.]+", value["accent"])[:3]]

    return sum(abs(left - right) for left, right in zip(now, accent))


# ---- the scenes ----

def _agenda(**extra) -> dict:
    data = copy.deepcopy(_read_example("agenda")["data"])
    data.update(extra)

    return data


AGENDA_EVENTS = [{"animation": 1, "action": "show"}, {"animation": 2, "action": "light", "targets": [1]}]
TWO_STOPS = {"stops": [{"label": "Why it matters"}, {"label": "How it works"}]}


def _screen(**extra) -> dict:
    data = copy.deepcopy(_read_example("app_screen")["data"])
    data.update(extra)

    return data


SCREEN_SHOW = [{"animation": 1, "action": "show", "targets": ["h", "email", "go"]}]
SCREEN_TYPE = [{"animation": 1, "action": "show", "targets": ["h", "email", "go"]}, {"animation": 2, "action": "type", "targets": ["email"]}]
SCREEN_CLICK = [{"animation": 1, "action": "show", "targets": ["h", "email", "go"]}, {"animation": 2, "action": "click", "targets": ["go"]}]
SCREEN_RING = [{"animation": 1, "action": "show", "targets": ["h", "email", "go"]}, {"animation": 2, "action": "highlight", "targets": ["h"]}]


def _atom(**extra) -> dict:
    data = copy.deepcopy(_read_example("atom")["data"])
    data.update(extra)

    return data


ATOM_SHOW = [{"animation": 1, "action": "show"}]
ATOM_LIGHT = [{"animation": 1, "action": "show"}, {"animation": 2, "action": "highlight", "targets": [3]}]
ATOM_ADD = [{"animation": 1, "action": "show"}, {"animation": 2, "action": "add", "targets": [3]}]
ATOM_REMOVE = [{"animation": 1, "action": "show"}, {"animation": 2, "action": "remove", "targets": [3]}]
ATOM_NUCLEUS = [{"animation": 1, "action": "show"}, {"animation": 2, "action": "nucleus"}]


def _chapter(**extra) -> dict:
    data = copy.deepcopy(_read_example("chapter")["data"])
    data.update(extra)

    return data


CHAPTER_EVENTS = copy.deepcopy(_read_example("chapter")["events"])


def _clock(**extra) -> dict:
    data = copy.deepcopy(_read_example("clock")["data"])
    data.update(extra)

    return data


CLOCK_SHOW = [{"animation": 1, "action": "show"}]
CLOCK_MARK = [{"animation": 1, "action": "show"}, {"animation": 2, "action": "mark", "targets": ["logged out"]}]
CLOCK_RIM = [{"animation": 1, "action": "show"}, {"animation": 2, "action": "highlight"}]


def _conveyor(**extra) -> dict:
    data = copy.deepcopy(_read_example("conveyor")["data"])
    data.update(extra)

    return data


CONVEYOR_EVENTS = copy.deepcopy(_read_example("conveyor")["events"])


def _cycle(**extra) -> dict:
    data = copy.deepcopy(_read_example("cycle")["data"])
    data.update(extra)

    return data


CYCLE_SHOW = [{"animation": 1, "action": "show"}]
CYCLE_LIGHT = [{"animation": 1, "action": "show"}, {"animation": 2, "action": "highlight", "targets": ["plan"]}]
CYCLE_START = [{"animation": 1, "action": "show"}, {"animation": 2, "action": "start", "targets": ["plan"]}]


def _with(events: list[dict], action: str, **settings) -> list[dict]:
    """The same events with the settings put on every event of the action."""

    return [{**event, **settings} if event["action"] == action else event for event in events]


def _case(name: str, template: str, builder, events: list[dict], expression: str, check, action: str, settings: dict,
          seek: float, shared: dict | None = None) -> dict:
    """One case: the scene with `settings` on its `action` events, and the same scene without them, both read at `seek`;
    `check(with, without)` says whether the page drew what the setting asks for."""

    return {"name": name, "template": template, "data": builder(**(shared or {})), "events": _with(events, action, **settings),
            "base_events": events, "expression": expression, "check": check, "seek": seek}


# a second just after an action starts (animation 1 starts at 0, animation 2 at 3), where a slowed or delayed action is still on its way
FIRST = 0.3
SECOND = 3.3

CASE_LIST = [
    # agenda: a route of three stops
    _case("agenda: seconds slows the drawing of the route", "agenda", _agenda, AGENDA_EVENTS, _attributes_of("#reveal rect", "width"),
          lambda value, base: value[0] < base[0] - 300, "show", {"seconds": 4}, 0.8),
    _case("agenda: step spaces the stops further apart", "agenda", _agenda, AGENDA_EVENTS, _opacities_of(".stop-label"),
          lambda value, base: value[1] == 0 and base[1] == 1, "show", {"step": 1.5}, 1.3),
    _case("agenda: seconds slows the lighting of a stop", "agenda", _agenda, AGENDA_EVENTS, _colour_beside_accent(".stop-label", "color"),
          lambda value, base: _distance_to_accent(value) > _distance_to_accent(base) + 30, "light", {"seconds": 5}, SECOND),
    # agenda: two stops are two cards
    _case("agenda: seconds slows two cards coming in", "agenda", _agenda, AGENDA_EVENTS, _opacities_of(".part"),
          lambda value, base: value[0] < base[0] - 0.2, "show", {"seconds": 3}, 0.1, shared=TWO_STOPS),
    _case("agenda: step delays the second card", "agenda", _agenda, AGENDA_EVENTS, _opacities_of(".part"),
          lambda value, base: value[1] == 0 and base[1] > 0.5, "show", {"step": 2}, 0.5, shared=TWO_STOPS),
    _case("agenda: seconds slows the lighting of a card", "agenda", _agenda, AGENDA_EVENTS, _colour_beside_accent(".part-label", "color"),
          lambda value, base: _distance_to_accent(value) > _distance_to_accent(base) + 30, "light", {"seconds": 5}, SECOND,
          shared=TWO_STOPS),
    # app screen
    _case("app_screen: seconds slows an element coming in", "app_screen", _screen, SCREEN_SHOW, _opacities_of(".el-heading"),
          lambda value, base: value[0] < base[0] - 0.3, "show", {"seconds": 3}, FIRST),
    _case("app_screen: step delays the next element", "app_screen", _screen, SCREEN_SHOW, _opacities_of(".el-input"),
          lambda value, base: value[0] == 0 and base[0] > 0.5, "show", {"step": 2}, 0.9),
    _case("app_screen: seconds slows the pointer reaching a field", "app_screen", _screen, SCREEN_TYPE,
          "() => gsap.getProperty(document.querySelector('.pointer'), 'x')",
          lambda value, base: value > base + 50, "type", {"seconds": 3}, SECOND + 0.2),
    _case("app_screen: seconds slows the pointer reaching a button", "app_screen", _screen, SCREEN_CLICK,
          "() => gsap.getProperty(document.querySelector('.pointer'), 'x')",
          lambda value, base: value > base + 100, "click", {"seconds": 3}, SECOND + 0.2),
    _case("app_screen: seconds slows the ring round an element", "app_screen", _screen, SCREEN_RING,
          "() => parseFloat((getComputedStyle(document.querySelector('.el-heading')).boxShadow.match(/([\\d.]+)px\\s*$/) || [0, 0])[1])",
          lambda value, base: value < base - 1, "highlight", {"seconds": 3}, SECOND),
    # atom
    _case("atom: seconds slows the nucleus coming in", "atom", _atom, ATOM_SHOW, _opacities_of("#atom g"),
          lambda value, base: value[0] < base[0] - 0.3, "show", {"seconds": 3}, FIRST),
    _case("atom: step delays the second shell", "atom", _atom, ATOM_SHOW, _opacities_of("#atom circle[stroke-dasharray]"),
          lambda value, base: value[1] == 0 and base[1] > 0.1, "show", {"step": 2}, 1.0),
    _case("atom: seconds slows the lighting of a shell", "atom", _atom, ATOM_LIGHT,
          "() => parseFloat(getComputedStyle(document.querySelectorAll('#atom circle[stroke-dasharray]')[2]).strokeWidth)",
          lambda value, base: value < base - 0.5, "highlight", {"seconds": 3}, SECOND),
    _case("atom: seconds slows an electron flying in", "atom", _atom, ATOM_ADD, _attributes_of("#atom circle", "opacity"),
          lambda value, base: value[-1] < base[-1] - 0.3, "add", {"seconds": 3}, SECOND),
    _case("atom: seconds slows an electron flying away", "atom", _atom, ATOM_REMOVE, _attributes_of("#atom circle", "opacity"),
          lambda value, base: value[-1] > base[-1] + 0.1, "remove", {"seconds": 3}, SECOND),
    _case("atom: seconds slows the pulse of the nucleus", "atom", _atom, ATOM_NUCLEUS,
          "() => gsap.getProperty(document.querySelector('#atom g'), 'scale')",
          lambda value, base: value < base - 0.05, "nucleus", {"seconds": 3}, SECOND),
    # chapter
    _case("chapter: seconds slows the title coming in", "chapter", _chapter, CHAPTER_EVENTS, _opacities_of(".chapter-title"),
          lambda value, base: value[0] < base[0] - 0.3, "show", {"seconds": 3}, 0.5),
    _case("chapter: step delays the title behind the label", "chapter", _chapter, CHAPTER_EVENTS, _opacities_of(".chapter-title"),
          lambda value, base: value[0] == 0 and base[0] > 0.3, "show", {"step": 1.5}, 0.5),
    _case("chapter: seconds slows the subtitle coming in", "chapter", _chapter, CHAPTER_EVENTS, _opacities_of(".chapter-subtitle"),
          lambda value, base: value[0] < base[0] - 0.3, "show", {"seconds": 3}, SECOND),
    # clock
    _case("clock: seconds slows the face coming in", "clock", _clock, CLOCK_SHOW, _opacities_of(".readout"),
          lambda value, base: value[0] < base[0] - 0.3, "show", {"seconds": 3}, FIRST),
    _case("clock: seconds slows a label popping up", "clock", _clock, CLOCK_MARK, _opacities_of(".mark"),
          lambda value, base: value[0] < base[0] - 0.3, "mark", {"seconds": 3}, SECOND),
    _case("clock: seconds slows the lighting of the rim", "clock", _clock, CLOCK_RIM, _colour_beside_accent("#face circle", "stroke"),
          lambda value, base: _distance_to_accent(value) > _distance_to_accent(base) + 30, "highlight", {"seconds": 5}, SECOND),
    # conveyor
    _case("conveyor: seconds slows the glow of a station", "conveyor", _conveyor, CONVEYOR_EVENTS,
          "() => [...document.querySelectorAll('#stage svg rect')].filter((rect) => rect.getAttribute('rx') === '18').map((rect) => rect.getAttribute('stroke-width'))",
          lambda value, base: base[1] == "8" and value[1] == "4", "highlight", {"seconds": 3}, SECOND),
    # cycle
    _case("cycle: seconds slows a stage coming in", "cycle", _cycle, CYCLE_SHOW, _opacities_of(".stage"),
          lambda value, base: value[0] < base[0] - 0.3, "show", {"seconds": 3}, FIRST),
    _case("cycle: step delays the next stage", "cycle", _cycle, CYCLE_SHOW, _opacities_of(".stage"),
          lambda value, base: value[1] == 0 and base[1] > 0.1, "show", {"step": 2}, 0.5),
    _case("cycle: seconds slows the lighting of a stage", "cycle", _cycle, CYCLE_LIGHT, _colour_beside_accent(".stage", "borderTopColor"),
          lambda value, base: _distance_to_accent(value) > _distance_to_accent(base) + 30, "highlight", {"seconds": 5}, SECOND),
    _case("cycle: seconds slows the token appearing", "cycle", _cycle, CYCLE_START, _attributes_of("#ring circle", "opacity"),
          lambda value, base: value[0] < base[0] - 0.3, "start", {"seconds": 3}, SECOND),
]


def test_every_timing_setting_of_the_seven_tools_changes_the_drawn_page():
    job_list = []
    for case in CASE_LIST:
        job_list.append(_build_job(case["template"], case["data"], case["events"], case["expression"], case["seek"]))
        job_list.append(_build_job(case["template"], case["data"], case["base_events"], case["expression"], case["seek"]))
    refusals = [job for job in job_list if isinstance(job, str)]
    harness.check("the program accepts every scene of the cases", not refusals, str(refusals[:3]))
    answers = iter(_probe([job for job in job_list if not isinstance(job, str)]))
    for index, case in enumerate(CASE_LIST):
        title = f"C14: {case['name']}"
        if isinstance(job_list[2 * index], str) or isinstance(job_list[2 * index + 1], str):
            harness.check(title, False, "the scene was refused")
            continue
        with_answer, base_answer = next(answers), next(answers)
        if "error" in with_answer or "error" in base_answer:
            harness.check(title, False, str(with_answer.get("error") or base_answer.get("error"))[:300])
            continue
        try:
            is_right = bool(case["check"](with_answer["value"], base_answer["value"]))
        except (KeyError, IndexError, TypeError, ValueError) as error:
            is_right = False
            with_answer = {"value": f"the check could not read the answer ({error!r}): {str(with_answer['value'])[:160]}"}
        harness.check(title, is_right, f"with: {str(with_answer['value'])[:240]} | without: {str(base_answer['value'])[:240]}")
