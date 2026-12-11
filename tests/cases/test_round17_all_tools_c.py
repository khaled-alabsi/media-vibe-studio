"""Round 17, group c: what a teacher can set on eight more web tools (layer_stack, map, mind_map, motion, request_response,
scene_3d, terminal, text_card), checked on the drawn page. Each case builds the scene a teacher's form would save, opens the
tool's page in a browser, seeks to a second of the scene and reads what the page drew; the same scene with the setting left
out is read as well, so a setting is shown to change the picture.

An action that moves takes `seconds` ("How long it takes") and, when it brings parts in one by one, `step` ("Gap between the
parts"); the map's shaded country takes a colour of the teacher's own (#rrggbb). Set `D2V_PAGES_UNDER_TEST` to a folder with the
layout of `renderer_web/templates` to run the cases against another copy of the pages (the pages as they were before the round,
to see each case fail first)."""

import copy
import json
import os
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
RED = "#ff0000"
RED_RGB = "rgb(255, 0, 0)"
MOVING = 3.5          # a second just after the start of animation 2, where a slowed or a delayed action is still on its way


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
                             capture_output=True, text=True, timeout=1500, cwd=str(config.PLAYBOOK_ROOT))
        if run.returncode != 0:
            return [{"error": f"the probe failed: {run.stderr[-300:]}"}] * len(job_list)

        return json.loads(output_path.read_text(encoding="utf-8"))


# ---- what each page is asked to answer ----

def _opacities_of(selector: str) -> str:
    return (f"() => [...document.querySelectorAll({json.dumps(selector)})].map((element) => "
            "parseFloat(getComputedStyle(element).opacity))")


def _styles_of(selector: str, property_name: str) -> str:
    return (f"() => [...document.querySelectorAll({json.dumps(selector)})].map((element) => "
            f"getComputedStyle(element)[{json.dumps(property_name)}])")


def _gsap_of(selector: str, property_name: str) -> str:
    return (f"() => [...document.querySelectorAll({json.dumps(selector)})].map((element) => "
            f"Number(gsap.getProperty(element, {json.dumps(property_name)})))")


def _texts_of(selector: str) -> str:
    return f"() => [...document.querySelectorAll({json.dumps(selector)})].map((element) => element.textContent)"


PINS = "() => [...document.querySelectorAll('#stage svg circle')].filter((circle) => circle.getAttribute('r') === '13').map((circle) => parseFloat(getComputedStyle(circle.parentNode).opacity))"
PIN_SCALES = "() => [...document.querySelectorAll('#stage svg circle')].filter((circle) => circle.getAttribute('r') === '13').map((circle) => Number(gsap.getProperty(circle.parentNode, 'scale')))"
ROUTE_OFFSETS = "() => [...document.querySelectorAll('#stage svg path')].filter((path) => path.style.strokeDasharray).map((path) => parseFloat(path.style.strokeDashoffset) || 0)"
FILLS = "() => [...document.querySelectorAll('#stage svg path')].map((path) => getComputedStyle(path).fill)"
# the colours the countries have taken on, each with how much of it shows (a country fades into its colour): every fill
# but the one most paths rest at
SHADED_FILLS = """() => {
  const paths = [...document.querySelectorAll('#stage svg path')].map((path) => getComputedStyle(path));
  const counts = {};
  paths.forEach(({fill}) => { counts[fill] = (counts[fill] || 0) + 1; });
  const resting = Object.keys(counts).sort((first, second) => counts[second] - counts[first])[0];
  return paths.filter(({fill, fillOpacity}) => fill !== resting && Number(fillOpacity) > 0)
    .map(({fill, fillOpacity}) => `${fill} at ${Number(fillOpacity).toFixed(2)}`);
}"""
MIND_JS_SCALE = ("() => { const label = [...document.querySelectorAll('.mind-label')].find((element) => element.textContent.includes('JavaScript'));"
                 " return Number(gsap.getProperty(label, 'scale')); }")
# the 3D page draws on a canvas that is cleared after each frame: seek again and read it in the same moment; the score counts
# how much of the picture is the look's accent colour (the ring that glows under a lit person)
RING_SCORE = """() => {
  window.D2V.seek(__SEEK__);
  const source = document.querySelector('canvas');
  const copy = document.createElement('canvas');
  copy.width = source.width;
  copy.height = source.height;
  const context = copy.getContext('2d');
  context.drawImage(source, 0, 0);
  const pixels = context.getImageData(0, 0, copy.width, copy.height).data;
  const accent = getComputedStyle(document.documentElement).getPropertyValue('--accent').trim();
  const hex = accent.replace('#', '');
  const target = [0, 2, 4].map((from) => parseInt(hex.slice(from, from + 2), 16));
  let score = 0;
  for (let index = 0; index < pixels.length; index += 4) {
    const distance = Math.abs(pixels[index] - target[0]) + Math.abs(pixels[index + 1] - target[1]) + Math.abs(pixels[index + 2] - target[2]);
    score += Math.max(0, 1 - distance / 200);
  }
  return Math.round(score);
}"""


def _with(events: list[dict],
          action: str,
          **keys) -> list[dict]:
    """The events with `keys` added to each event of the action `action`."""

    return [{**event, **keys} if event["action"] == action else event for event in events]


# ---- the scenes: each builder gives the data of a scene, the settings under test given as keyword arguments ----

def _layer_stack(**extra) -> dict:
    return {**copy.deepcopy(_read_example("layer_stack")["data"]), **extra}


LAYER_EVENTS = [{"animation": 1, "action": "show"}, {"animation": 2, "action": "highlight", "targets": ["app"]}]


def _map(**extra) -> dict:
    data = copy.deepcopy(_read_example("map")["data"])
    data["places"] = [{"id": "fra", "label": "Frankfurt", "lon": 8.68, "lat": 50.11}, {"id": "nyc", "label": "New York", "lon": -74.0, "lat": 40.71}]
    data["shades"] = [{"country": "Germany", "style": "primary"}, {"country": "France", "style": "primary"}]
    data.update(extra)

    return data


MARK_EVENTS = [{"animation": 1, "action": "mark", "targets": ["fra", "nyc"]}]
ROUTE_EVENTS = [{"animation": 1, "action": "mark", "targets": ["fra", "nyc"]}, {"animation": 2, "action": "route", "targets": ["atlantic"]}]
SHADE_EVENTS = [{"animation": 1, "action": "mark", "targets": ["fra"]}, {"animation": 2, "action": "shade", "targets": ["Germany"]}]
SHADE_BOTH_EVENTS = [{"animation": 1, "action": "shade", "targets": ["Germany", "France"]}]
MAP_LIGHT_EVENTS = [{"animation": 1, "action": "mark", "targets": ["fra"]}, {"animation": 2, "action": "highlight", "targets": ["fra"]}]


def _mind_map(**extra) -> dict:
    return {**copy.deepcopy(_read_example("mind_map")["data"]), **extra}


MIND_SHOW_EVENTS = [{"animation": 1, "action": "show", "targets": ["web", "html", "css", "js"]}]
MIND_LIGHT_EVENTS = [{"animation": 1, "action": "show", "targets": ["web", "html", "css", "js"]}, {"animation": 2, "action": "highlight", "targets": ["js"]}]


def _motion(**extra) -> dict:
    data = {"look": "paper",
            "objects": [{"id": "cup", "src": "object:hot beverage", "width": 160, "height": 160, "x": 700, "y": 640, "visible": False},
                        {"id": "umbrella", "src": "object:umbrella", "width": 160, "height": 160, "x": 1000, "y": 640, "visible": False},
                        {"id": "bell", "src": "object:bell", "width": 160, "height": 160, "x": 1300, "y": 640, "visible": False}],
            "moves": []}
    data.update(extra)

    return data


MOTION_SHOW_EVENTS = [{"animation": 1, "action": "show", "targets": ["cup", "umbrella", "bell"]}]
MOTION_LIGHT_EVENTS = [{"animation": 1, "action": "show", "targets": ["cup", "umbrella"]}, {"animation": 2, "action": "highlight", "targets": ["cup"]}]


def _request(**extra) -> dict:
    return {**copy.deepcopy(_read_example("request_response")["data"]), **extra}


SEND_EVENTS = [{"animation": 1, "action": "send", "targets": ["order"]}]
REPLY_EVENTS = [{"animation": 1, "action": "send", "targets": ["order"]}, {"animation": 2, "action": "reply", "targets": ["order"]}]
REQUEST_LIGHT_EVENTS = [{"animation": 1, "action": "send", "targets": ["order"]}, {"animation": 2, "action": "highlight", "targets": ["order.request"]}]


def _scene_3d(**extra) -> dict:
    data = {"place": "park", "light": "day",
            "people": [{"id": "lena", "model": "woman-d", "name": "Lena", "x": 2, "z": 1, "facing": -30},
                       {"id": "omar", "model": "man-a", "name": "Omar", "x": -2, "z": 2, "facing": 30}],
            "objects": [], "moves": []}
    data.update(extra)

    return data


def _hidden_people() -> list[dict]:
    return [{"id": "lena", "model": "woman-d", "name": "Lena", "x": 2, "z": 1, "facing": -30, "visible": False},
            {"id": "omar", "model": "man-a", "name": "Omar", "x": -2, "z": 2, "facing": 30, "visible": False}]


SCENE_SHOW_EVENTS = [{"animation": 1, "action": "show", "targets": ["lena", "omar"]}]
SCENE_LIGHT_EVENTS = [{"animation": 1, "action": "highlight", "targets": ["lena"]}]
SCENE_TWO_LIGHT_EVENTS = [{"animation": 1, "action": "highlight", "targets": ["lena"]}, {"animation": 2, "action": "highlight", "targets": []}]


def _terminal(**extra) -> dict:
    return {**copy.deepcopy(_read_example("terminal")["data"]), **extra}


TYPE_EVENTS = [{"animation": 1, "action": "type", "targets": ["c1", "o1"]}]
TYPE_OUTPUT_EVENTS = [{"animation": 1, "action": "type", "targets": ["o1"]}]
TERMINAL_LIGHT_EVENTS = [{"animation": 1, "action": "type", "targets": ["c1", "o1"]}, {"animation": 2, "action": "highlight", "targets": ["o1"]}]
TERMINAL_LINES = [{"id": "c1", "kind": "command", "text": "git status"}, {"id": "o1", "kind": "output", "text": "modified:   index.html"}]


def _quote(**extra) -> dict:
    return {"kind": "quote", "text": "Well begun is half done.", "author": "Aristotle", **extra}


def _definition(**extra) -> dict:
    return {"kind": "definition", "term": "Cache", "word_kind": "noun", "meaning": "A fast store for what was used lately.",
            "example": "A browser keeps pictures it has loaded.", **extra}


def _myth(**extra) -> dict:
    return {"kind": "myth_fact", "claim": "Incognito mode hides you from your internet provider.", "fact": "It only keeps history off your own device.", **extra}


def _quiz(**extra) -> dict:
    return {"kind": "quiz", "question": "Which number is even?", "choices": ["A) 3", "B) 4", "C) 7"], "answer": 1, **extra}


def _case(finding: str, name: str, template: str, builder, events: list[dict], expression: str, check, extra: dict | None = None,
          shared: dict | None = None, base_extra: dict | None = None, seek: float | None = None, events_with: list[dict] | None = None) -> dict:
    """One case: `builder(**shared, **extra)` is the scene with the setting, `builder(**shared, **base_extra)` the same scene without it;
    `events_with` are the events carrying the setting, `events` the same events without it; `check(with, without)` says whether the
    page drew what the setting asks for."""

    return {"finding": finding, "name": name, "template": template, "events": events_with or events, "base_events": events,
            "with_data": builder(**(shared or {}), **(extra or {})), "base_data": builder(**(shared or {}), **(base_extra or {})),
            "expression": expression, "check": check, "seek": seek}


def _sum(value: list) -> float:
    return sum(value)


CASE_LIST = [
    # layer_stack
    _case("C14", "layer_stack: show seconds slows the layers coming in", "layer_stack", _layer_stack, LAYER_EVENTS, _opacities_of(".layer"),
          lambda value, base: _sum(value) < _sum(base) - 0.5, events_with=_with(LAYER_EVENTS, "show", seconds=3), seek=0.3),
    _case("C14", "layer_stack: show step delays the next layer", "layer_stack", _layer_stack, LAYER_EVENTS, _opacities_of(".layer"),
          lambda value, base: _sum(value) < _sum(base) - 0.5, events_with=_with(LAYER_EVENTS, "show", step=1), seek=0.6),
    _case("C14", "layer_stack: highlight seconds slows the glow of a layer", "layer_stack", _layer_stack, LAYER_EVENTS,
          _styles_of(".layer", "borderTopColor"), lambda value, base: value[0] != base[0],
          events_with=_with(LAYER_EVENTS, "highlight", seconds=3), seek=MOVING),
    # map
    _case("C14", "map: mark seconds slows a pin's drop", "map", _map, MARK_EVENTS, PINS,
          lambda value, base: value[0] < base[0] - 0.3, events_with=_with(MARK_EVENTS, "mark", seconds=3), seek=0.2),
    _case("C14", "map: mark step delays the next pin", "map", _map, MARK_EVENTS, PINS,
          lambda value, base: value[1] == 0 and base[1] > 0, events_with=_with(MARK_EVENTS, "mark", step=2), seek=0.5),
    _case("C14", "map: route seconds slows the line being drawn", "map", _map, ROUTE_EVENTS, ROUTE_OFFSETS,
          lambda value, base: max(value) > max(base) + 50, events_with=_with(ROUTE_EVENTS, "route", seconds=5), seek=MOVING),
    _case("C14", "map: shade seconds slows a country taking its colour", "map", _map, SHADE_EVENTS, SHADED_FILLS,
          lambda value, base: value != base and len(value) > 0, events_with=_with(SHADE_EVENTS, "shade", seconds=3), seek=MOVING),
    _case("C14", "map: shade step delays the next country", "map", _map, SHADE_BOTH_EVENTS, SHADED_FILLS,
          lambda value, base: len(value) < len(base), events_with=_with(SHADE_BOTH_EVENTS, "shade", step=2), seek=0.5),
    _case("C14", "map: highlight seconds slows the pin's pulse", "map", _map, MAP_LIGHT_EVENTS, PIN_SCALES,
          lambda value, base: value[0] < base[0] - 0.3, events_with=_with(MAP_LIGHT_EVENTS, "highlight", seconds=3), seek=3.3),
    _case("C15", "map: a colour of the teacher's own is drawn as written", "map", _map, SHADE_EVENTS, FILLS,
          lambda value, base: RED_RGB in value and RED_RGB not in base,
          extra={"shades": [{"country": "Germany", "style": RED}, {"country": "France", "style": "primary"}]}),
    _case("C15", "map: a name of the look still colours a shaded country", "map", _map, SHADE_EVENTS, FILLS,
          lambda value, base: value != base and RED_RGB not in value,
          extra={"shades": [{"country": "Germany", "style": "success"}, {"country": "France", "style": "primary"}]}),
    # mind_map
    _case("C14", "mind_map: show seconds slows the ideas growing", "mind_map", _mind_map, MIND_SHOW_EVENTS, _opacities_of(".mind-label"),
          lambda value, base: _sum(value) < _sum(base) - 0.5, events_with=_with(MIND_SHOW_EVENTS, "show", seconds=3), seek=1.0),
    _case("C14", "mind_map: show step delays the next idea", "mind_map", _mind_map, MIND_SHOW_EVENTS, _opacities_of(".mind-label"),
          lambda value, base: _sum(value) < _sum(base) - 0.5, events_with=_with(MIND_SHOW_EVENTS, "show", step=2), seek=1.5),
    _case("C14", "mind_map: highlight seconds slows the lit idea's growth", "mind_map", _mind_map, MIND_LIGHT_EVENTS, MIND_JS_SCALE,
          lambda value, base: value < base - 0.03, events_with=_with(MIND_LIGHT_EVENTS, "highlight", seconds=3), seek=MOVING),
    # motion
    _case("C14", "motion: show seconds slows the things coming in", "motion", _motion, MOTION_SHOW_EVENTS, _opacities_of(".object"),
          lambda value, base: _sum(value) < _sum(base) - 0.5, events_with=_with(MOTION_SHOW_EVENTS, "show", seconds=3), seek=0.3),
    _case("C14", "motion: show step delays the next thing", "motion", _motion, MOTION_SHOW_EVENTS, _opacities_of(".object"),
          lambda value, base: _sum(value) < _sum(base) - 0.5, events_with=_with(MOTION_SHOW_EVENTS, "show", step=1), seek=0.6),
    _case("C14", "motion: highlight seconds slows the glow of a thing", "motion", _motion, MOTION_LIGHT_EVENTS, _styles_of(".object", "filter"),
          lambda value, base: value[0] != base[0], events_with=_with(MOTION_LIGHT_EVENTS, "highlight", seconds=3), seek=MOVING),
    # request_response
    _case("C14", "request_response: send seconds slows the request on its way", "request_response", _request, SEND_EVENTS,
          _gsap_of(".message-card", "x"), lambda value, base: abs(value[0] - base[0]) > 50,
          events_with=_with(SEND_EVENTS, "send", seconds=5), seek=1.5),
    _case("C14", "request_response: reply seconds slows the response on its way", "request_response", _request, REPLY_EVENTS,
          _gsap_of(".message-card", "x"), lambda value, base: abs(value[1] - base[1]) > 50,
          events_with=_with(REPLY_EVENTS, "reply", seconds=5), seek=4.5),
    _case("C14", "request_response: highlight seconds slows the glow of a message", "request_response", _request, REQUEST_LIGHT_EVENTS,
          _styles_of(".message-card", "borderTopColor"), lambda value, base: value[0] != base[0],
          events_with=_with(REQUEST_LIGHT_EVENTS, "highlight", seconds=3), seek=MOVING),
    # scene_3d: a person's name floats above the head, so it moves up as the person grows from the feet
    _case("C14", "scene_3d: show seconds slows a person growing", "scene_3d", _scene_3d, SCENE_SHOW_EVENTS,
          _styles_of(".name-label", "top"), lambda value, base: value[0] != base[0], shared={"people": _hidden_people()},
          events_with=_with(SCENE_SHOW_EVENTS, "show", seconds=3), seek=0.3),
    _case("C14", "scene_3d: show step delays the next person", "scene_3d", _scene_3d, SCENE_SHOW_EVENTS,
          _styles_of(".name-label", "top"), lambda value, base: value[1] != base[1] and value[0] == base[0], shared={"people": _hidden_people()},
          events_with=_with(SCENE_SHOW_EVENTS, "show", step=2), seek=0.6),
    _case("C14", "scene_3d: highlight seconds slows the ring under a person", "scene_3d", _scene_3d, SCENE_LIGHT_EVENTS,
          RING_SCORE.replace("__SEEK__", "0.5"), lambda value, base: value < base,
          events_with=_with(SCENE_LIGHT_EVENTS, "highlight", seconds=3), seek=0.5),
    _case("C14", "scene_3d: a highlight that lights no one slows the fade of the ring before", "scene_3d", _scene_3d, SCENE_TWO_LIGHT_EVENTS,
          RING_SCORE.replace("__SEEK__", "3.5"), lambda value, base: value > base,
          events_with=[SCENE_TWO_LIGHT_EVENTS[0], {**SCENE_TWO_LIGHT_EVENTS[1], "seconds": 3}], seek=3.5),
    # terminal
    _case("C14", "terminal: type seconds slows a command being typed", "terminal", _terminal, TYPE_EVENTS, _texts_of(".terminal-line"),
          lambda value, base: len(value[0]) < len(base[0]), events_with=_with(TYPE_EVENTS, "type", seconds=5), seek=0.3),
    _case("C14", "terminal: type step delays the output after a command", "terminal", _terminal, TYPE_EVENTS, _opacities_of(".terminal-line"),
          lambda value, base: value[1] < base[1] - 0.5, events_with=_with(TYPE_EVENTS, "type", step=2), seek=1.2),
    _case("C14", "terminal: type seconds slows an output line fading in", "terminal", _terminal, TYPE_OUTPUT_EVENTS, _opacities_of(".terminal-line"),
          lambda value, base: value[1] < base[1] - 0.3, events_with=_with(TYPE_OUTPUT_EVENTS, "type", seconds=3), seek=0.15),
    _case("C14", "terminal: highlight seconds slows the marking of a line", "terminal", _terminal, TERMINAL_LIGHT_EVENTS,
          _styles_of(".terminal-line", "backgroundColor"), lambda value, base: value[1] != base[1],
          events_with=_with(TERMINAL_LIGHT_EVENTS, "highlight", seconds=3), seek=MOVING),
    # text_card
    _case("C14", "text_card: show seconds slows the claim fading in", "text_card", _myth, [{"animation": 1, "action": "show"}], _opacities_of(".claim"),
          lambda value, base: value[0] < base[0] - 0.2, events_with=[{"animation": 1, "action": "show", "seconds": 3}], seek=0.5),
    _case("C14", "text_card: show step delays the second part", "text_card", _definition, [{"animation": 1, "action": "show"}], _opacities_of(".term-kind"),
          lambda value, base: value[0] < base[0] - 0.3, events_with=[{"animation": 1, "action": "show", "step": 2}], seek=0.8),
    _case("C14", "text_card: fact seconds slows the label fading in", "text_card", _myth, [{"animation": 1, "action": "show"}, {"animation": 2, "action": "fact"}],
          _opacities_of(".fact-label"), lambda value, base: value[0] < base[0] - 0.3,
          events_with=[{"animation": 1, "action": "show"}, {"animation": 2, "action": "fact", "seconds": 3}], seek=3.4),
    _case("C14", "text_card: fact step delays the true statement", "text_card", _myth, [{"animation": 1, "action": "show"}, {"animation": 2, "action": "fact"}],
          _opacities_of(".fact"), lambda value, base: value[0] < base[0] - 0.3,
          events_with=[{"animation": 1, "action": "show"}, {"animation": 2, "action": "fact", "step": 2}], seek=3.6),
    _case("C14", "text_card: author seconds slows the author fading in", "text_card", _quote, [{"animation": 1, "action": "show"}, {"animation": 2, "action": "author"}],
          _opacities_of(".quote-author"), lambda value, base: value[0] < base[0] - 0.3,
          events_with=[{"animation": 1, "action": "show"}, {"animation": 2, "action": "author", "seconds": 3}], seek=3.25),
    _case("C14", "text_card: meaning seconds slows the meaning fading in", "text_card", _definition, [{"animation": 1, "action": "show"}, {"animation": 2, "action": "meaning"}],
          _opacities_of(".meaning"), lambda value, base: value[0] < base[0] - 0.3,
          events_with=[{"animation": 1, "action": "show"}, {"animation": 2, "action": "meaning", "seconds": 3}], seek=3.25),
    _case("C14", "text_card: example seconds slows the example fading in", "text_card", _definition, [{"animation": 1, "action": "show"}, {"animation": 2, "action": "example"}],
          _opacities_of(".example"), lambda value, base: value[0] < base[0] - 0.3,
          events_with=[{"animation": 1, "action": "show"}, {"animation": 2, "action": "example", "seconds": 3}], seek=3.25),
    _case("C14", "text_card: stamp seconds slows the stamp landing", "text_card", _myth, [{"animation": 1, "action": "show"}, {"animation": 2, "action": "stamp"}],
          _gsap_of(".stamp", "scale"), lambda value, base: value[0] > base[0] + 0.5,
          events_with=[{"animation": 1, "action": "show"}, {"animation": 2, "action": "stamp", "seconds": 3}], seek=3.33),
    _case("C14", "text_card: think seconds sets how long the bar runs", "text_card", _quiz, [{"animation": 1, "action": "show"}, {"animation": 2, "action": "think"}],
          _gsap_of(".countdown", "scaleX"), lambda value, base: value[0] < base[0] - 0.2,
          events_with=[{"animation": 1, "action": "show"}, {"animation": 2, "action": "think", "seconds": 1}], seek=4.5),
    _case("C14", "text_card: reveal seconds slows the wrong choices fading", "text_card", _quiz, [{"animation": 1, "action": "show"}, {"animation": 2, "action": "reveal"}],
          _opacities_of(".choice"), lambda value, base: value[0] > base[0] + 0.15,
          events_with=[{"animation": 1, "action": "show"}, {"animation": 2, "action": "reveal", "seconds": 3}], seek=3.2),
]


def test_every_setting_of_the_eight_tools_changes_the_drawn_page():
    job_list = []
    for case in CASE_LIST:
        job_list.append(_build_job(case["template"], case["with_data"], case["events"], case["expression"], case["seek"]))
        job_list.append(_build_job(case["template"], case["base_data"], case["base_events"], case["expression"], case["seek"]))
    refusals = [job for job in job_list if isinstance(job, str)]
    harness.check("the program accepts every scene of the cases", not refusals, str(refusals[:3]))
    answers = iter(_probe([job for job in job_list if not isinstance(job, str)]))
    for index, case in enumerate(CASE_LIST):
        title = f"{case['finding']}: {case['name']}"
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
