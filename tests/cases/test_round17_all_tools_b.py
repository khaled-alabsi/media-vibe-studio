"""Round 17, group b: how long an action takes, the gap between its parts, and a shirt colour of the teacher's own, on the
tools dialogue, gantt, git_history, globe, hosts, isometric and kinetic_text, checked on the drawn page.

Each case builds the scene a teacher's form would save, opens the tool's page in a browser, seeks to a second just after the
action starts and reads what the page drew. The same scene with the setting left out is read as well, so a setting is shown to
change the picture (a slower action is caught earlier on its way, a gap puts the next part later), and a scene without the
new keys is shown to draw what the page drew before. The page probe (`support/web_page_probe.mjs`) runs every job in one browser.
Set `D2V_PAGES_UNDER_TEST` to a folder with the layout of `renderer_web/templates` to run the cases against another copy of the
pages (the pages as they were before the round, to see each case fail first)."""

import copy
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from support import harness

import config
from models.scene_plan_request import ScenePlanRequest
from schemas.visual_spec import VisualSpec
from services import timeline_compile_service

sys.path.insert(0, str(config.PLAYBOOK_ROOT / "renderer"))
import event_timing  # noqa: E402  the renderer's own placing of each event's start second
import theme  # noqa: E402  the looks' colours

PAGES = Path(os.environ.get("D2V_PAGES_UNDER_TEST") or config.WEB_TEMPLATES_DIR)
PROBE = Path(__file__).resolve().parent.parent / "support" / "web_page_probe.mjs"
ANIMATION_S = 3.0
RESOLUTION = (1920, 1080)
RED = "#ff0000"
SLOW = 3                     # seconds a teacher asks for where today's action takes well under that
GAP = 2                      # the longest gap a teacher may ask for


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
    plan = None
    if template == "hosts":
        for position, animation in enumerate(animation_list):
            animation["speaker"] = ["ada", "milo"][position % 2]
        plan = ScenePlanRequest(template="hosts", cast_dict={}, on_screen_dict={}, run_dir=None)
    timeline, report = timeline_compile_service.compile_timeline(
        VisualSpec.model_validate(spec), {"slug": f"s01-{template}", "animations": animation_list, "duration": ANIMATION_S * len(animation_list) + 0.5},
        RESOLUTION, 15, plan=plan)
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

# Everything the stage holds as the page wrote it at that second: its elements with their inline styles and numbers.
DRAWN = "() => document.getElementById('stage').innerHTML"

# One number for each element of the stage: how see-through it is. A slower fade-in has the smaller sum.
OPACITIES = "() => [...document.querySelectorAll('#stage *')].map((element) => parseFloat(getComputedStyle(element).opacity) || 0)"


def _rotations_of(selector: str) -> str:
    return f"() => [...document.querySelectorAll({json.dumps(selector)})].map((element) => gsap.getProperty(element, 'rotation'))"


def _opacities_of(selector: str) -> str:
    return f"() => [...document.querySelectorAll({json.dumps(selector)})].map((element) => parseFloat(getComputedStyle(element).opacity))"


def _count_of(selector: str) -> str:
    return f"() => document.querySelectorAll({json.dumps(selector)}).length"


def _canvas_light(second: float) -> str:
    """The sum of the colour of every pixel of the 3D picture, drawn again at `second` and read in the same step (the drawing
    buffer of the 3D picture is only readable then)."""

    return ("() => { window.D2V.seek(%s); const source = document.getElementById('scene3d'); const copy = document.createElement('canvas'); "
            "copy.width = source.width; copy.height = source.height; const context = copy.getContext('2d'); context.drawImage(source, 0, 0); "
            "const pixels = context.getImageData(0, 0, copy.width, copy.height).data; let sum = 0; "
            "for (let index = 0; index < pixels.length; index += 4) { sum += pixels[index] + pixels[index + 1] + pixels[index + 2]; } return sum; }" % second)


def _is_less(value, base) -> bool:
    return sum(value) < sum(base) - 0.01


def _is_more(value, base) -> bool:
    return sum(value) > sum(base) + 0.01


def _differs(value, base) -> bool:
    return value != base


def _set(events: list[dict], action: str, **settings) -> list[dict]:
    """The events with `settings` on every event of `action`."""

    return [{**event, **settings} if event["action"] == action else event for event in events]


def _case(name: str, template: str, data: dict, events: list[dict], action: str, settings: dict, expression: str, check,
          seek: float | None = None) -> dict:
    return {"name": name, "template": template, "with_data": data, "base_data": data, "events": _set(events, action, **settings),
            "base_events": events, "expression": expression, "check": check, "seek": seek}


# ---- the scenes ----

DIALOGUE = _read_example("dialogue")["data"]
DIALOGUE_ENTER = [{"animation": 1, "action": "enter", "targets": ["mia", "sam"]}]
DIALOGUE_SAY = DIALOGUE_ENTER + [{"animation": 2, "action": "say", "targets": ["q"]}]
DIALOGUE_WAVE = DIALOGUE_ENTER + [{"animation": 2, "action": "wave", "targets": ["mia"]}]
DIALOGUE_POINT = DIALOGUE_ENTER + [{"animation": 2, "action": "point", "targets": ["mia"]}]
DIALOGUE_NOD = DIALOGUE_ENTER + [{"animation": 2, "action": "nod", "targets": ["mia"]}]

GANTT = _read_example("gantt")["data"]
GANTT_SHOW = [{"animation": 1, "action": "show"}]
GANTT_GROW = GANTT_SHOW + [{"animation": 2, "action": "grow"}]
GANTT_LIGHT = GANTT_GROW + [{"animation": 3, "action": "highlight", "targets": ["plan", "build"]}]
GANTT_TODAY = GANTT_GROW + [{"animation": 3, "action": "today", "targets": [4]}]
GANTT_PROGRESS = GANTT_GROW + [{"animation": 3, "action": "progress", "targets": ["build", 0.4]}]
GANTT_DELAY = GANTT_GROW + [{"animation": 3, "action": "delay", "targets": ["build", 1]}]

GIT = _read_example("git_history")["data"]
GIT_EVENTS = _read_example("git_history")["events"]
GIT_SHOW_THREE = [{"animation": 1, "action": "show", "targets": ["c1", "c2", "c3"]}]
GIT_LIGHT = [{"animation": 1, "action": "show"}, {"animation": 2, "action": "highlight", "targets": ["c1", "c2"]}]
GIT_DONE = [{"animation": 1, "action": "show"}, {"animation": 2, "action": "done", "targets": ["c1", "c2"]}]

GLOBE = _read_example("globe")["data"]
GLOBE_MARK = [{"animation": 1, "action": "mark", "targets": ["fra", "tyo"]}]
GLOBE_TURN = GLOBE_MARK + [{"animation": 2, "action": "turn", "targets": ["tyo"]}]
GLOBE_ARC = GLOBE_MARK + [{"animation": 2, "action": "arc", "targets": ["flight"]}]

HOSTS = {"cast": ["ada", "milo"]}
HOSTS_SHOW = [{"animation": 1, "action": "show"}]
HOSTS_OPEN = HOSTS_SHOW + [{"animation": 2, "action": "hologram", "targets": ["rocket_launch"], "from": "ada", "text": "Starship"}]
HOSTS_MOVE = HOSTS_OPEN + [{"animation": 3, "action": "hologram_move", "to": "middle"}]
HOSTS_OFF = HOSTS_OPEN + [{"animation": 3, "action": "hologram_off", "at": 0}]

ISOMETRIC = {"tiles": [{"id": "laptop", "label": "Your laptop", "object": "laptop"}, {"id": "router", "label": "Router", "object": "router"},
                       {"id": "server", "label": "Web server", "object": "server"}],
             "links": [{"from": "laptop", "to": "router"}, {"from": "router", "to": "server"}]}
ISO_SHOW = [{"animation": 1, "action": "show", "targets": ["laptop", "laptop->router", "router", "router->server", "server"]}]
ISO_SEND = ISO_SHOW + [{"animation": 2, "action": "send", "targets": ["laptop->router", "router->server"]}]
ISO_LIGHT = ISO_SHOW + [{"animation": 2, "action": "highlight", "targets": ["router"]}]
ISO_ALERT = ISO_SHOW + [{"animation": 2, "action": "alert", "targets": ["router"]}]
ISO_RECOVER = ISO_SHOW + [{"animation": 2, "action": "alert", "targets": ["router"]}, {"animation": 3, "action": "recover", "targets": ["router"]}]

KINETIC = _read_example("kinetic_text")["data"]
KINETIC_SAY = [{"animation": 1, "action": "say", "targets": ["p1"]}]


def _shirt_case() -> dict:
    data = copy.deepcopy(DIALOGUE)
    data["characters"][0]["shirt"] = RED

    return {"name": "dialogue: shirt #ff0000 dresses the person in that colour", "template": "dialogue", "with_data": data,
            "base_data": DIALOGUE, "events": DIALOGUE_ENTER, "base_events": DIALOGUE_ENTER, "seek": None,
            "expression": _count_of(f'#stage svg [fill="{RED}"]'), "check": lambda value, base: value > 0 and base == 0}


MOVING = 3.5          # a second just after the start of animation 2, where a slowed action is still on its way

CASE_LIST = [
    # ---- dialogue ----
    _case("dialogue enter: seconds slows the walk and step delays the next person", "dialogue", DIALOGUE, DIALOGUE_ENTER, "enter",
          {"seconds": SLOW, "step": GAP}, "() => [...document.querySelectorAll('#stage .head')].map((head) => head.getBoundingClientRect().left)",
          lambda value, base: value[0] < base[0] - 20 and value[1] > base[1] + 20, seek=1.0),
    _case("dialogue say: seconds slows the bubble coming in", "dialogue", DIALOGUE, DIALOGUE_SAY, "say", {"seconds": SLOW},
          _opacities_of(".bubble"), lambda value, base: value[0] < base[0] - 0.05, seek=MOVING),
    _case("dialogue wave: seconds slows the whole wave", "dialogue", DIALOGUE, DIALOGUE_WAVE, "wave", {"seconds": 4},
          _rotations_of(".arm.front"), lambda value, base: abs(base[0]) < 0.5 and abs(value[0]) > 20, seek=5.0),
    _case("dialogue point: seconds slows the arm", "dialogue", DIALOGUE, DIALOGUE_POINT, "point", {"seconds": SLOW},
          _rotations_of(".arm.front"), lambda value, base: value[0] > base[0] + 20, seek=MOVING),
    _case("dialogue nod: seconds slows the nod", "dialogue", DIALOGUE, DIALOGUE_NOD, "nod", {"seconds": SLOW},
          _rotations_of(".head"), lambda value, base: abs(base[0]) < 0.5 and abs(value[0]) > 0.5, seek=4.0),
    _shirt_case(),
    # ---- gantt ----
    _case("gantt show: seconds slows the day scale and names coming in", "gantt", GANTT, GANTT_SHOW, "show", {"seconds": SLOW}, OPACITIES, _is_less, seek=0.4),
    _case("gantt show: step puts the next name later", "gantt", GANTT, GANTT_SHOW, "show", {"step": GAP}, OPACITIES, _is_less, seek=1.0),
    _case("gantt grow: seconds slows a bar's growth", "gantt", GANTT, GANTT_GROW, "grow", {"seconds": SLOW}, DRAWN, _differs, seek=MOVING),
    _case("gantt grow: step puts the next bar later", "gantt", GANTT, GANTT_GROW, "grow", {"step": GAP}, DRAWN, _differs, seek=4.0),
    _case("gantt highlight: seconds slows the dimming", "gantt", GANTT, GANTT_LIGHT, "highlight", {"seconds": SLOW}, DRAWN, _differs, seek=MOVING + 3),
    _case("gantt today: seconds slows the line", "gantt", GANTT, GANTT_TODAY, "today", {"seconds": SLOW}, DRAWN, _differs, seek=MOVING + 3),
    _case("gantt progress: seconds slows the darkening", "gantt", GANTT, GANTT_PROGRESS, "progress", {"seconds": SLOW}, DRAWN, _differs, seek=MOVING + 3),
    _case("gantt delay: seconds slows the longer bar", "gantt", GANTT, GANTT_DELAY, "delay", {"seconds": SLOW}, DRAWN, _differs, seek=MOVING + 3),
    # ---- git_history ----
    _case("git_history show: seconds slows each commit coming in", "git_history", GIT, GIT_EVENTS, "show", {"seconds": SLOW}, OPACITIES, _is_less, seek=0.4),
    _case("git_history show: step puts the next commit later", "git_history", GIT, GIT_SHOW_THREE, "show", {"step": GAP}, OPACITIES, _is_less, seek=1.0),
    _case("git_history head: seconds slows the HEAD label", "git_history", GIT, GIT_EVENTS, "head", {"seconds": SLOW}, DRAWN, _differs, seek=10.8),
    _case("git_history branch: seconds slows a branch's tag coming in", "git_history", GIT, GIT_EVENTS, "branch", {"seconds": SLOW}, OPACITIES, _is_less,
          seek=0.85),
    _case("git_history fast_forward: seconds slows the tag's slide", "git_history", GIT, GIT_EVENTS, "fast_forward", {"seconds": SLOW}, DRAWN, _differs, seek=4.8),
    _case("git_history conflict: seconds slows the red marks", "git_history", GIT, GIT_EVENTS, "conflict", {"seconds": SLOW}, DRAWN, _differs, seek=7.8),
    _case("git_history highlight: seconds slows the lighting", "git_history", GIT, GIT_LIGHT, "highlight", {"seconds": SLOW}, DRAWN, _differs, seek=3.2),
    _case("git_history done: seconds slows the turn to green", "git_history", GIT, GIT_DONE, "done", {"seconds": SLOW}, DRAWN, _differs, seek=3.2),
    # ---- globe ----
    _case("globe turn: seconds slows the turn", "globe", GLOBE, GLOBE_TURN, "turn", {"seconds": SLOW}, DRAWN, _differs, seek=MOVING),
    _case("globe mark: seconds slows a pin and step delays the next", "globe", GLOBE, GLOBE_MARK, "mark", {"seconds": SLOW, "step": GAP}, DRAWN, _differs, seek=0.3),
    _case("globe arc: seconds slows the arc", "globe", GLOBE, GLOBE_ARC, "arc", {"seconds": SLOW}, DRAWN, _differs, seek=MOVING),
    # ---- hosts ----
    _case("hosts show: seconds slows the lights coming up", "hosts", HOSTS, HOSTS_SHOW, "show", {"seconds": SLOW}, _canvas_light(0.4), _differs, seek=0.4),
    _case("hosts hologram: seconds slows the picture opening", "hosts", HOSTS, HOSTS_OPEN, "hologram", {"seconds": SLOW}, _opacities_of(".hologram-label"),
          lambda value, base: value[0] < base[0] - 0.05, seek=3.3),
    _case("hosts hologram_move: seconds slows the float", "hosts", HOSTS, HOSTS_MOVE, "hologram_move", {"seconds": SLOW},
          "() => parseFloat(document.querySelector('.hologram-label').style.left)", lambda value, base: abs(value - base) > 5, seek=6.3),
    _case("hosts hologram_off: seconds slows the folding away", "hosts", HOSTS, HOSTS_OFF, "hologram_off", {"seconds": SLOW}, _opacities_of(".hologram-label"),
          lambda value, base: value[0] > base[0] + 0.05, seek=6.2),
    # ---- isometric ----
    _case("isometric show: seconds slows a tile and step delays the next part", "isometric", ISOMETRIC, ISO_SHOW, "show", {"seconds": SLOW, "step": GAP}, _canvas_light(0.6),
          _differs, seek=0.6),
    _case("isometric send: seconds slows the packet on each link", "isometric", ISOMETRIC, ISO_SEND, "send", {"seconds": 2}, _canvas_light(4.5), _differs, seek=4.5),
    _case("isometric highlight: seconds slows the glow", "isometric", ISOMETRIC, ISO_LIGHT, "highlight", {"seconds": SLOW}, _canvas_light(3.3), _differs, seek=3.3),
    _case("isometric alert: seconds slows the turn to red", "isometric", ISOMETRIC, ISO_ALERT, "alert", {"seconds": SLOW}, _canvas_light(3.3), _differs, seek=3.3),
    _case("isometric recover: seconds slows the return", "isometric", ISOMETRIC, ISO_RECOVER, "recover", {"seconds": SLOW}, _canvas_light(6.3), _differs, seek=6.3),
    # ---- kinetic_text ----
    _case("kinetic_text say: seconds slows each word and step delays the next", "kinetic_text", KINETIC, KINETIC_SAY, "say", {"seconds": SLOW, "step": 1}, OPACITIES,
          _is_less, seek=0.8),
]


def test_every_setting_of_the_seven_tools_changes_the_drawn_page():
    job_list = []
    for case in CASE_LIST:
        job_list.append(_build_job(case["template"], case["with_data"], case["events"], case["expression"], case["seek"]))
        job_list.append(_build_job(case["template"], case["base_data"], case["base_events"], case["expression"], case["seek"]))
    refusals = [job for job in job_list if isinstance(job, str)]
    harness.check("the program accepts every scene of the cases", not refusals, str(refusals[:3]))
    answers = iter(_probe([job for job in job_list if not isinstance(job, str)]))
    for index, case in enumerate(CASE_LIST):
        title = case["name"]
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
