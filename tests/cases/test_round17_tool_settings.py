"""Round 17: what a teacher can set on seven web tools (chalkboard, matrix, scatter, physics, graph_walk, venn, unit_chart),
checked on the drawn page. Each case builds the scene a teacher's form would save, opens the tool's page in a browser,
seeks to a second of the scene and reads what the page drew; the same scene with the setting left out is read as well, so a
setting is shown to change the picture, and a scene with no new key is shown to draw what the page drew before.

Each case is named for the finding it covers (C1 to C15). The page probe (`support/web_page_probe.mjs`) runs every job in one
browser. Set `D2V_PAGES_UNDER_TEST` to a folder with the layout of `renderer_web/templates` to run the cases against another
copy of the pages (the pages as they were before the round, to see each case fail first)."""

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
GREEN = "#00ff00"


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

SHAPES = """() => [...document.querySelectorAll('#stage svg circle, #stage svg rect')].map((element) => ({
  tag: element.tagName, r: element.getAttribute('r'), cx: element.getAttribute('cx'), rx: element.getAttribute('rx'),
  fill: getComputedStyle(element).fill, stroke: getComputedStyle(element).stroke,
  width: element.getAttribute('stroke-width'), transform: element.getAttribute('transform')}))"""


def _texts_of(selector: str) -> str:
    return f"() => [...document.querySelectorAll({json.dumps(selector)})].map((element) => element.textContent)"


def _fonts_of(selector: str) -> str:
    return (f"() => [...document.querySelectorAll({json.dumps(selector)})].map((element) => "
            "parseFloat(getComputedStyle(element).fontSize))")


def _styles_of(selector: str, property_name: str) -> str:
    return (f"() => [...document.querySelectorAll({json.dumps(selector)})].map((element) => "
            f"getComputedStyle(element)[{json.dumps(property_name)}])")


def _count_of(selector: str) -> str:
    return f"() => document.querySelectorAll({json.dumps(selector)}).length"


def _first_translate_y(value: list) -> float:
    """The vertical place of the first physics body as the page drew it last."""

    transform = [shape for shape in value if shape["transform"]][0]["transform"]

    return float(transform.split("translate(")[1].split(" ")[1].split(")")[0])


def _radii(value: list) -> set[float]:
    return {float(shape["r"]) for shape in value if shape["r"]}


# ---- the scenes: each builder gives the data of a scene, the settings under test given as keyword arguments ----

def _scatter(look: dict | None = None, **extra) -> dict:
    data = copy.deepcopy(_read_example("scatter")["data"])
    data["groups"] = [{"id": "boys", "label": "Boys", "style": "secondary", "points": [[10, 35], [30, 48], [50, 60]]},
                      {"id": "girls", "label": "Girls", "style": "warning", "points": [[20, 40], [40, 55], [70, 74]]}]
    if look:
        data["look"] = look
    data.update(extra)

    return data


SCATTER_EVENTS = [{"animation": 1, "action": "show", "targets": ["boys", "girls"]}, {"animation": 2, "action": "trend"}]


def _matrix(**extra) -> dict:
    data = copy.deepcopy(_read_example("matrix")["data"])
    data["items"] = [{"id": "cache", "text": "Add a cache", "x": 0.2, "y": 0.8}, {"id": "rewrite", "text": "Rewrite", "x": 0.8, "y": 0.3}]
    data.update(extra)

    return data


MATRIX_EVENTS = [{"animation": 1, "action": "show"}, {"animation": 2, "action": "place"}, {"animation": 3, "action": "highlight", "targets": ["cache"]}]


def _physics(**extra) -> dict:
    data = copy.deepcopy(_read_example("physics")["data"])
    data["bodies"] = [{"id": "ball", "shape": "ball", "x": 600, "y": 300, "size": 100, "label": "ball"}]
    data.pop("ramps", None)
    data.pop("pendulums", None)
    data.update(extra)

    return data


PHYSICS_EVENTS = [{"animation": 1, "action": "release", "targets": ["ball"]}]


def _graph(**extra) -> dict:
    data = copy.deepcopy(_read_example("graph_walk")["data"])
    data["nodes"] = [{"id": "a", "label": "A"}, {"id": "b", "label": "B"}, {"id": "c", "label": "C"}]
    data["edges"] = [{"from": "a", "to": "b"}, {"from": "a", "to": "c"}]
    data.update(extra)

    return data


GRAPH_EVENTS = [{"animation": 1, "action": "show"}, {"animation": 2, "action": "visit", "targets": ["a"]},
                {"animation": 2, "action": "frontier", "targets": ["b", "c"]}, {"animation": 3, "action": "visit", "targets": ["b"]}]


def _venn(**extra) -> dict:
    data = copy.deepcopy(_read_example("venn")["data"])
    data.update(extra)

    return data


VENN_EVENTS = [{"animation": 1, "action": "show"}, {"animation": 2, "action": "place"}, {"animation": 3, "action": "highlight", "targets": ["cats", "dogs"]}]


def _unit_chart(**extra) -> dict:
    data = {"total": 20, "icon": "dot", "columns": 5, "caption": "**3** in 5 are in",
            "groups": [{"id": "in", "count": 12, "style": "primary", "label": "In"}, {"id": "out", "count": 8, "style": "danger", "label": "Out"}]}
    data.update(extra)

    return data


def _few_dots(**extra) -> dict:
    data = {"total": 3, "icon": "dot", "groups": [{"id": "in", "count": 1}]}
    data.update(extra)

    return data


UNIT_EVENTS = [{"animation": 1, "action": "show"}, {"animation": 2, "action": "fill", "targets": ["in"]}, {"animation": 3, "action": "fill", "targets": ["out"]}]


def _room(**extra) -> dict:
    data = copy.deepcopy(_read_example("unit_chart")["data"])
    data.update(extra)

    return data


ROOM_EVENTS = copy.deepcopy(_read_example("unit_chart")["events"])
ROOM_ITEMS = [{"id": "umbrella", "src": "object:umbrella", "label": "Umbrella"}, {"id": "call", "src": "object:telephone", "label": "Call back"}]
ROOM_PUT_EVENTS = [{"animation": 1, "action": "show"}, {"animation": 2, "action": "put", "targets": ["umbrella"]}, {"animation": 2, "action": "put", "targets": ["call"]}]


def _chalk(**extra) -> dict:
    data = copy.deepcopy(_read_example("chalkboard")["data"])
    data.update(extra)

    return data


CHALK_EVENTS = copy.deepcopy(_read_example("chalkboard")["events"])


def _case(finding: str, name: str, template: str, builder, events: list[dict], expression: str, check, extra: dict | None = None,
          shared: dict | None = None, base_extra: dict | None = None, seek: float | None = None, events_with: list[dict] | None = None) -> dict:
    """One case: `builder(**shared, **extra)` is the scene with the setting, `builder(**shared, **base_extra)` the same scene without it;
    `check(with, without)` says whether the page drew what the setting asks for."""

    return {"finding": finding, "name": name, "template": template, "events": events_with or events, "base_events": events,
            "with_data": builder(**(shared or {}), **(extra or {})), "base_data": builder(**(shared or {}), **(base_extra or {})),
            "expression": expression, "check": check, "seek": seek}


MOVING = 3.5          # a second just after the start of animation 2, where a slowed or a delayed action is still on its way

CASE_LIST = [
    # C1 scatter: the legend of group names
    _case("C1", "the legend names each named group", "scatter", _scatter, SCATTER_EVENTS, _texts_of(".legend-name"),
          lambda value, base: value == ["Boys", "Girls"], extra={"show_legend": True}),
    _case("C1", "show_legend false leaves the legend out", "scatter", _scatter, SCATTER_EVENTS, _texts_of(".legend-name"),
          lambda value, base: value == [] and base == ["Boys", "Girls"], extra={"show_legend": False}),
    # C2 scatter: the look
    _case("C2", "dot_size sets the dots' radius", "scatter", _scatter, SCATTER_EVENTS, SHAPES,
          lambda value, base: 20 in _radii(value) and 20 not in _radii(base) and 11 in _radii(base), extra={"look": {"dot_size": 20}}),
    _case("C2", "show_numbers false leaves out the numbers on the axes", "scatter", _scatter, SCATTER_EVENTS, _count_of(".tick"),
          lambda value, base: value == 0 and base > 0, extra={"look": {"show_numbers": False}}),
    _case("C2", "show_grid false leaves out the faint grid lines", "scatter", _scatter, SCATTER_EVENTS,
          "() => [...document.querySelectorAll('#stage svg line')].filter((line) => line.getAttribute('opacity') === '0.35').length",
          lambda value, base: value == 0 and base > 0, extra={"look": {"show_grid": False}}),
    _case("C2", "trend_colour and line_width draw the trend line as chosen", "scatter", _scatter, SCATTER_EVENTS,
          "() => [...document.querySelectorAll('#stage svg line, #stage svg path')].map((line) => [getComputedStyle(line).stroke, getComputedStyle(line).strokeWidth])",
          lambda value, base: [RED_RGB, "10px"] in value and [RED_RGB, "10px"] not in base,
          extra={"look": {"trend_colour": RED, "line_width": 10}}),
    # C3 matrix: the look
    _case("C3", "an item's colour paints its dot", "matrix", _matrix, MATRIX_EVENTS, _styles_of(".dot", "backgroundColor"),
          lambda value, base: value[0] == RED_RGB and base[0] != RED_RGB,
          extra={"items": [{"id": "cache", "text": "Add a cache", "x": 0.2, "y": 0.8, "style": RED}, {"id": "rewrite", "text": "Rewrite", "x": 0.8, "y": 0.3}]}),
    _case("C3", "a corner's colour is laid over it", "matrix", _matrix, MATRIX_EVENTS, _count_of(".quadrant-tint"),
          lambda value, base: value == 1 and base == 0, extra={"quadrant_styles": {"top_left": "success"}}),
    _case("C3", "dot_size sets the dots' size", "matrix", _matrix, MATRIX_EVENTS, _styles_of(".dot", "width"),
          lambda value, base: value[0] == "34px" and base[0] != "34px", extra={"dot_size": 34}),
    _case("C3", "show_border false takes the corners' border away", "matrix", _matrix, MATRIX_EVENTS, _styles_of(".quadrant", "borderTopWidth"),
          lambda value, base: set(value) == {"0px"} and set(base) != {"0px"}, extra={"show_border": False}),
    _case("C3", "show_axis_words false leaves out the axes' words", "matrix", _matrix, MATRIX_EVENTS, _count_of(".axis-end"),
          lambda value, base: value == 0 and base > 0, extra={"show_axis_words": False}),
    _case("C3", "highlight_scale sets how much a lit item grows", "matrix", _matrix, MATRIX_EVENTS,
          "() => gsap.getProperty(document.querySelector('.item'), 'scale')",
          lambda value, base: abs(value - 1.8) < 0.01 and abs(base - 1.25) < 0.01, extra={"highlight_scale": 1.8}),
    # C4 physics: the world
    _case("C4", "gravity 0 leaves a body where it is", "physics", _physics, PHYSICS_EVENTS, SHAPES,
          lambda value, base: abs(_first_translate_y(value) - 300) < 2 and _first_translate_y(base) > 600, extra={"gravity": 0}),
    _case("C4", "gravity 1 is today's gravity", "physics", _physics, PHYSICS_EVENTS, SHAPES,
          lambda value, base: abs(_first_translate_y(value) - _first_translate_y(base)) < 0.5, extra={"gravity": 1}),
    _case("C4", "floor false lets a body fall out of the picture", "physics", _physics, PHYSICS_EVENTS, SHAPES,
          lambda value, base: _first_translate_y(value) > 1000 and _first_translate_y(base) < 1000, extra={"floor": False}),
    _case("C4", "speed 0.3 shows the motion in slow motion", "physics", _physics, PHYSICS_EVENTS, SHAPES,
          lambda value, base: _first_translate_y(value) < _first_translate_y(base) - 100, extra={"speed": 0.3}),
    # C5 physics: the look
    _case("C5", "fill solid fills a body with its colour", "physics", _physics, PHYSICS_EVENTS, SHAPES,
          lambda value, base: value[0]["fill"] == value[0]["stroke"] and base[0]["fill"] != base[0]["stroke"],
          extra={"bodies": [{"id": "ball", "shape": "ball", "x": 600, "y": 300, "size": 100, "fill": "solid"}]},
          base_extra={"bodies": [{"id": "ball", "shape": "ball", "x": 600, "y": 300, "size": 100}]}),
    _case("C5", "outline sets the width of a body's outline", "physics", _physics, PHYSICS_EVENTS, SHAPES,
          lambda value, base: value[0]["width"] == "12" and base[0]["width"] == "5",
          extra={"bodies": [{"id": "ball", "shape": "ball", "x": 600, "y": 300, "size": 100, "outline": 12}]},
          base_extra={"bodies": [{"id": "ball", "shape": "ball", "x": 600, "y": 300, "size": 100}]}),
    _case("C5", "trail leaves dots along the path", "physics", _physics, PHYSICS_EVENTS,
          "() => [...document.querySelectorAll('#stage svg circle')].filter((dot) => dot.getAttribute('opacity') !== '0').length",
          lambda value, base: value > base + 3,
          extra={"bodies": [{"id": "ball", "shape": "ball", "x": 600, "y": 300, "size": 100, "trail": True}]},
          base_extra={"bodies": [{"id": "ball", "shape": "ball", "x": 600, "y": 300, "size": 100}]}),
    _case("C5", "show_strings false hides a pendulum's string", "physics",
          lambda **extra: {**copy.deepcopy(_read_example("physics")["data"]), **extra}, copy.deepcopy(_read_example("physics")["events"]),
          _count_of("#stage svg line"), lambda value, base: value == base - 1 and base > 0, extra={"show_strings": False}),
    _case("C5", "label_size sets the words on the bodies", "physics", _physics, PHYSICS_EVENTS, _fonts_of(".body-label"),
          lambda value, base: value[0] == 44 and base[0] == 28, extra={"label_size": 44}),
    # C6 graph_walk: the nodes and the lines
    _case("C6", "directed false draws no arrow heads", "graph_walk", _graph, GRAPH_EVENTS, "() => document.querySelectorAll('#stage svg g > path').length",
          lambda value, base: value < base, extra={"directed": False}),
    _case("C6", "a line's word is written on it", "graph_walk", _graph, GRAPH_EVENTS, _texts_of(".graph-edge-label"),
          lambda value, base: sorted(value) == ["4", "7"] and base == [],
          extra={"edges": [{"from": "a", "to": "b", "label": "4"}, {"from": "a", "to": "c", "label": "7"}]}),
    _case("C6", "a node's shape is the one chosen", "graph_walk", _graph, GRAPH_EVENTS,
          "() => [...document.querySelectorAll('#stage svg path')].map((path) => path.getAttribute('d') || '').filter((d) => d.includes(' Z') && !d.includes('A') && !d.includes('Q') && (d.match(/ L /g) || []).length === 3).length",
          lambda value, base: value == 1 and base == 0,
          extra={"nodes": [{"id": "a", "label": "A", "shape": "diamond"}, {"id": "b", "label": "B"}, {"id": "c", "label": "C"}]}),
    _case("C6", "a node's colour is the one chosen", "graph_walk", _graph, GRAPH_EVENTS[:2],
          "() => [...document.querySelectorAll('#stage svg path')].filter((path) => getComputedStyle(path).stroke === 'rgb(255, 0, 0)').length",
          lambda value, base: value > 0 and base == 0,
          extra={"nodes": [{"id": "a", "label": "A"}, {"id": "b", "label": "B"}, {"id": "c", "label": "C", "style": RED}]}),
    # C7 graph_walk: the panel and the walk
    _case("C7", "the waiting list has the title chosen", "graph_walk", _graph, GRAPH_EVENTS, _texts_of(".frontier-title"),
          lambda value, base: value == ["To do"] and base != ["To do"], extra={"frontier_title": "To do"}),
    _case("C7", "show_frontier_hint false leaves the hint line out", "graph_walk", _graph, GRAPH_EVENTS, _texts_of(".frontier-hint"),
          lambda value, base: all(text == "" for text in value) and any(text != "" for text in base), extra={"show_frontier_hint": False}),
    _case("C7", "the node being visited takes the chosen colour", "graph_walk", _graph, GRAPH_EVENTS,
          "() => [...document.querySelectorAll('#stage svg path')].filter((path) => getComputedStyle(path).stroke === 'rgb(255, 0, 0)').length",
          lambda value, base: value > 0 and base == 0, extra={"current_colour": RED}),
    _case("C7", "walk_speed makes the walk faster", "graph_walk", _graph, GRAPH_EVENTS, "() => [...document.querySelectorAll('#stage svg g')].reduce((sum, group) => sum + parseFloat(getComputedStyle(group).opacity), 0)",
          lambda value, base: value > base, extra={"walk_speed": 2}, seek=0.3),
    # C8 venn
    _case("C8", "a circle's colour is the one chosen", "venn", _venn, VENN_EVENTS,
          "() => [...document.querySelectorAll('#stage svg circle')].map((circle) => circle.getAttribute('fill')).filter((fill) => fill)",
          lambda value, base: value[0] == RED and base[0] != RED,
          extra={"sets": [{"id": "cats", "name": "Cats", "style": RED}, {"id": "dogs", "name": "Dogs"}]}),
    _case("C8", "circle_opacity sets the strength of the fill", "venn", _venn, VENN_EVENTS,
          "() => [...document.querySelectorAll('#stage svg circle')].map((circle) => circle.getAttribute('fill-opacity')).filter((opacity) => opacity)",
          lambda value, base: value[0] == "0.5" and base[0] == "0.18", extra={"circle_opacity": 0.5}),
    _case("C8", "the lit part has the chosen colour and strength", "venn", _venn, VENN_EVENTS,
          "() => [...document.querySelectorAll('#stage svg rect')].map((rect) => [rect.getAttribute('fill'), rect.getAttribute('fill-opacity')])",
          lambda value, base: [RED, "0.6"] in value and [RED, "0.6"] not in base, extra={"lit_colour": RED, "lit_opacity": 0.6}),
    _case("C8", "show_set_names false leaves out the circles' names", "venn", _venn, VENN_EVENTS, _texts_of(".set-name"),
          lambda value, base: set(value) == {""} and base == ["Cats", "Dogs"], extra={"show_set_names": False}),
    _case("C8", "item_look plain takes the pill off the things", "venn", _venn, VENN_EVENTS, _count_of(".item.is-plain"),
          lambda value, base: value == 3 and base == 0, extra={"item_look": "plain"}),
    _case("C8", "a thing's colour paints its outline", "venn", _venn, VENN_EVENTS, _styles_of(".item", "borderTopColor"),
          lambda value, base: RED_RGB in value and RED_RGB not in base,
          extra={"items": [{"id": "purr", "text": "Purr", "in": ["cats"], "style": RED}, {"id": "bark", "text": "Bark", "in": ["dogs"]}]}),
    # C9 unit chart: the chart
    _case("C9", "a named group has a legend entry, with its count when asked", "unit_chart", _unit_chart, UNIT_EVENTS,
          _texts_of(".unit-legend-entry > span:last-child"), lambda value, base: value == ["In (12)", "Out (8)"] and base == ["In", "Out"],
          extra={"show_counts": True}),
    _case("C9", "show_legend false leaves the legend out", "unit_chart", _unit_chart, UNIT_EVENTS, _count_of(".unit-legend"),
          lambda value, base: value == 0 and base == 1, extra={"show_legend": False}),
    _case("C9", "icon_size caps the size of an icon", "unit_chart", _unit_chart, UNIT_EVENTS, SHAPES,
          lambda value, base: _radii(value) == {10.0} and max(_radii(base)) > 10, extra={"icon_size": 20}),
    # Defect: three dots were 70 px each, a speck in the middle of a wide frame. Fix: a few dots are drawn large.
    _case("C9", "a few dots are large, 30 stand ten in a row defect", "unit_chart", _few_dots, UNIT_EVENTS[:2],
          "() => { const circles = [...document.querySelectorAll('#stage svg circle')]; const top = circles[0].getAttribute('cy');"
          " return [Number(circles[0].getAttribute('r')), circles.filter((circle) => circle.getAttribute('cy') === top).length]; }",
          lambda value, base: base[0] >= 100 and base[1] == 3 and value[1] == 10,
          extra={"total": 30}),
    _case("C9", "empty_style colours the icons no group has", "unit_chart", _unit_chart, UNIT_EVENTS[:2], SHAPES,
          lambda value, base: sum(1 for shape in value if shape["fill"] == RED_RGB) == 15 and sum(1 for shape in base if shape["fill"] == RED_RGB) == 0,
          extra={"empty_style": RED}, shared={"groups": [{"id": "in", "count": 5, "label": "In"}]}),
    _case("C9", "fill_order columns fills down each column", "unit_chart", _unit_chart, UNIT_EVENTS[:2],
          "() => { const fills = [...document.querySelectorAll('#stage svg circle')].map((circle) => getComputedStyle(circle).fill); const resting = fills[fills.length - 1]; return fills.map((fill, index) => fill === resting ? -1 : index).filter((index) => index >= 0); }",
          lambda value, base: value == [0, 5, 10, 15] and base == [0, 1, 2, 3],
          extra={"fill_order": "columns"}, shared={"groups": [{"id": "in", "count": 4}]}),
    _case("C9", "gap sets the space between the icons", "unit_chart", _unit_chart, UNIT_EVENTS,
          "() => { const circles = [...document.querySelectorAll('#stage svg circle')]; const radius = parseFloat(circles[0].getAttribute('r')); return (parseFloat(circles[1].getAttribute('cx')) - parseFloat(circles[0].getAttribute('cx'))) / (2 * radius); }",
          lambda value, base: abs(value - 1.8) < 0.01 and abs(base - 1.28) < 0.01, extra={"gap": 0.8}),
    _case("C9", "text_size large writes the caption larger", "unit_chart", _unit_chart, UNIT_EVENTS, _fonts_of(".unit-caption"),
          lambda value, base: abs(value[0] - 1.25 * base[0]) < 0.01, extra={"text_size": "large"}),
    # C10 unit chart: the room
    _case("C10", "place_corners square takes the rounding off", "unit_chart", _room, ROOM_EVENTS,
          "() => [...document.querySelectorAll('#stage svg rect')].map((rect) => rect.getAttribute('rx'))",
          lambda value, base: set(value) == {"0"} and set(base) != {"0"}, extra={"place_corners": "square"}),
    _case("C10", "show_place_borders false takes the places' outline off", "unit_chart", _room, ROOM_EVENTS, _styles_of(".unit-tile", "borderTopWidth"),
          lambda value, base: set(value) == {"0px"} and set(base) != {"0px"}, extra={"show_place_borders": False}),
    _case("C10", "a thing's colour paints the outline of its places", "unit_chart", _room, ROOM_PUT_EVENTS, _styles_of(".unit-tile", "borderTopColor"),
          lambda value, base: RED_RGB in value and RED_RGB not in base,
          extra={"items": [{**ROOM_ITEMS[0], "style": RED}, ROOM_ITEMS[1]]}, base_extra={"items": ROOM_ITEMS}, shared={"total": 4}),
    _case("C10", "place_style paints the outline of the places", "unit_chart", _room, ROOM_PUT_EVENTS, _styles_of(".unit-tile", "borderTopColor"),
          lambda value, base: set(value) == {RED_RGB} and RED_RGB not in base, extra={"place_style": RED}, shared={"items": ROOM_ITEMS, "total": 4}),
    _case("C10", "things_speed slows a thing coming in", "unit_chart", _room, ROOM_PUT_EVENTS, "() => parseFloat(document.querySelector('.unit-block').style.opacity || '0')",
          lambda value, base: value < base, extra={"things_speed": 0.3}, shared={"items": ROOM_ITEMS, "total": 4}, seek=MOVING),
    # C11 chalkboard: how the chalk writes
    _case("C11", "chalk_width thickens the chalk", "chalkboard", _chalk, CHALK_EVENTS,
          "() => Math.max(...[...document.querySelectorAll('#stage path')].map((path) => parseFloat(path.getAttribute('stroke-width')) || 0))",
          lambda value, base: abs(value - 2 * base) < 0.01, extra={"chalk_width": 2}),
    _case("C11", "chalk_dust false leaves out the falling dust", "chalkboard", _chalk, CHALK_EVENTS,
          "() => { const canvas = document.getElementById('dust'); const pixels = canvas.getContext('2d').getImageData(0, 0, canvas.width, canvas.height).data; for (let i = 3; i < pixels.length; i += 4) { if (pixels[i] > 0) return true; } return false; }",
          lambda value, base: value is False and base is True, extra={"chalk_dust": False}, seek=1.5),
    _case("C11", "writing_speed makes the chalk write faster", "chalkboard", _chalk, CHALK_EVENTS[:1],
          "() => [...document.querySelectorAll('#stage path')].reduce((sum, path) => sum + (parseFloat(path.style.strokeDashoffset) || 0), 0)",
          lambda value, base: value < base, extra={"writing_speed": 2}, seek=0.8),
    # C12 chalkboard: the board
    _case("C12", "board_colour black filters the board's photo", "chalkboard", _chalk, CHALK_EVENTS, _styles_of(".surface", "filter"),
          lambda value, base: value[0] != "none" and base[0] == "none", extra={"board_colour": "black"}),
    _case("C12", "text_size large writes larger words", "chalkboard", _chalk, [{"animation": 1, "action": "write", "targets": ["ich"]}],
          "() => Math.max(...[...document.querySelectorAll('#stage path')].map((path) => path.getBBox().height))",
          lambda value, base: value > base, extra={"text_size": "large"},
          shared={"cells": [{"id": "ich", "text": "ich", "frame": "box", "stage": 1}]}),
    _case("C12", "pointer_colour and an own chalk colour are read", "chalkboard", _chalk, [{"animation": 1, "action": "write", "targets": ["ich"]}],
          "() => ({strokes: [...document.querySelectorAll('#stage path')].map((path) => path.getAttribute('stroke')), fills: [...document.querySelectorAll('#stage circle')].map((circle) => circle.getAttribute('fill'))})",
          lambda value, base: RED in value["strokes"] and GREEN in value["fills"] and RED not in base["strokes"] and GREEN not in base["fills"],
          extra={"pointer_colour": GREEN, "cells": [{"id": "ich", "text": "ich", "frame": "box", "stage": 1, "colour": RED}]},
          base_extra={"cells": [{"id": "ich", "text": "ich", "frame": "box", "stage": 1}]}),
    # C13 text size on the other tools
    _case("C13", "matrix: text_size large writes larger words", "matrix", _matrix, MATRIX_EVENTS, _fonts_of(".item-text"),
          lambda value, base: abs(value[0] - 1.25 * base[0]) < 0.01, extra={"text_size": "large"}),
    _case("C13", "scatter: text_size small writes smaller words", "scatter", _scatter, SCATTER_EVENTS, _fonts_of(".axis-label"),
          lambda value, base: abs(value[0] - 0.85 * base[0]) < 0.01, extra={"text_size": "small"}),
    _case("C13", "graph_walk: text_size large writes the waiting list larger", "graph_walk", _graph, GRAPH_EVENTS, _fonts_of(".frontier-title"),
          lambda value, base: abs(value[0] - 1.25 * base[0]) < 0.01, extra={"text_size": "large"}),
    _case("C13", "venn: text_size large writes the circles' names larger", "venn", _venn, VENN_EVENTS, _fonts_of(".set-name"),
          lambda value, base: abs(value[0] - 1.25 * base[0]) < 0.01, extra={"text_size": "large"}),
    # C14 "How long it takes" and "Gap between the parts" on an event
    _case("C14", "matrix: seconds slows an action and step delays the next part", "matrix", _matrix, MATRIX_EVENTS,
          "() => [...document.querySelectorAll('.item')].map((item) => parseFloat(getComputedStyle(item).opacity))",
          lambda value, base: value[0] < 0.9 and value[1] < base[1] - 0.5 and base[0] == 1,
          events_with=[{**event, "seconds": 3, "step": 2} if event["action"] == "place" else event for event in MATRIX_EVENTS], seek=MOVING),
    _case("C14", "venn: seconds slows the circles coming in", "venn", _venn, VENN_EVENTS, _styles_of("#stage svg circle", "opacity"),
          lambda value, base: float(value[2]) < float(base[2]),
          events_with=[{**event, "seconds": 3} if event["action"] == "show" else event for event in VENN_EVENTS], seek=0.3),
    _case("C14", "unit_chart: seconds slows a thing coming into the room", "unit_chart", _room, ROOM_PUT_EVENTS,
          "() => parseFloat(document.querySelector('.unit-block').style.opacity || '0')", lambda value, base: value < base,
          events_with=[{**event, "seconds": 3} if event["action"] == "put" else event for event in ROOM_PUT_EVENTS], shared={"items": ROOM_ITEMS, "total": 4},
          seek=MOVING),
    _case("C14", "graph_walk: seconds slows the drawing of the graph", "graph_walk", _graph, GRAPH_EVENTS,
          "() => [...document.querySelectorAll('#stage svg g')].reduce((sum, group) => sum + parseFloat(getComputedStyle(group).opacity), 0)",
          lambda value, base: value < base,
          events_with=[{**event, "seconds": 3, "step": 1} if event["action"] == "show" else event for event in GRAPH_EVENTS], seek=0.5),
    # C15 the teacher's own colour: a name of the look keeps working beside #rrggbb
    _case("C15", "a name of the look still draws the same as before", "matrix", _matrix, MATRIX_EVENTS, _styles_of(".quadrant-tint", "backgroundColor"),
          lambda value, base: len(value) == 1 and value[0] != "rgba(0, 0, 0, 0)", extra={"quadrant_styles": {"top_left": "danger"}}),
    _case("C15", "a colour of the teacher's own is drawn as written", "matrix", _matrix, MATRIX_EVENTS, _styles_of(".quadrant-tint", "backgroundColor"),
          lambda value, base: len(value) == 1 and value[0].startswith("rgba(255, 0, 0"), extra={"quadrant_styles": {"top_left": RED}}),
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
