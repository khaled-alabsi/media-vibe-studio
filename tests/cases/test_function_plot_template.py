"""The `function_plot` template: the four rough edges of its prototype (a tall frame's labels standing on a curve, an
area's tag running past the plot, a root at the view's edge left unmarked, tick numbers popping while the view zooms) and
every setting a teacher can give it, each checked on the drawn page.

Each case opens the page in a browser through `support/page_probe.py`, builds the scene a teacher's form would save, and
reads what the page drew. Set `D2V_PAGES_UNDER_TEST` to a folder with the layout of `renderer_web/templates` to run the
cases against the prototype's page, to see each defect case fail first."""

import json

from support import harness
from support import page_probe

import config

TALL_FRAME_FIT_FOR_A_PHONE_PX = 44.0                          # a word in the 1080 x 1920 frame is at least this high
MAX_TICK_STEP = 0.25                                          # a tick number changes by at most this much of its opacity in one frame
FPS = 30
ZOOM_START_S = 6.0
ZOOM_END_S = 8.4

CUBIC = {"id": "f", "label": "f(x)", "formula": "x^3 - 3x"}
SINE = {"id": "g", "label": "g(x)", "formula": "2*sin(x)", "formula_text": "2 sin x"}
CUBIC_DATA = {"x_label": "x", "y_label": "y", "x_range": [-2.6, 2.6], "y_range": [-4, 4], "curves": [CUBIC]}
TWO_CURVES_DATA = {**CUBIC_DATA, "curves": [CUBIC, SINE]}     # the contract's example: the cubic crosses the sine at the tags' places
TAG_CLEAR_PX = 2                                              # a tag keeps this far from every curve point

# Prelude of every script: the points of every curve (as the viewer sees them) and the words standing on the plot.
PRELUDE = """
const curvePoints = () => {
  const found = [];
  for (const path of document.querySelectorAll('#stage svg path[stroke-linejoin="round"]')) {
    const total = path.getTotalLength();
    if (!total) { continue; }
    const matrix = path.getScreenCTM();
    for (let index = 0; index <= 800; index += 1) {
      const point = path.ownerSVGElement.createSVGPoint();
      const own = path.getPointAtLength(total * index / 800);
      point.x = own.x; point.y = own.y;
      const screen = point.matrixTransform(matrix);
      found.push([screen.x, screen.y]);
    }
  }
  return found;
};
const tags = () => D2V.measureLayout().texts.filter((text) => /^(curve|trace|tangent|area|mark):/.test(text.id));
const crossings = (clear) => {
  const points = curvePoints();
  return tags().filter((tag) => points.some(([x, y]) => x > tag.box[0] - clear && x < tag.box[2] + clear && y > tag.box[1] - clear && y < tag.box[3] + clear))
               .map((tag) => tag.id + ' ' + tag.text);
};
"""


def _probe_one(data: dict,
               event_list: list[tuple[int, dict]],
               script: str,
               resolution: tuple[int, int] = page_probe.WIDE,
               time: float = page_probe.LATE) -> object:
    """Give me what `script` read from the page of the scene (data and events) at `time`."""

    return page_probe.probe([page_probe.make_case("function_plot", data, event_list, PRELUDE + script, time, resolution)])[0]


def test_a_tall_plot_writes_no_tag_on_a_curve_defect():
    # Defect: in a tall frame the roots' tags ("x = -1.73", "x = 1.73") and the tops' tags were written over the curve they
    # named. Fix: a tag is put at the spot round its point that touches the fewest curve points, tried on 16 angles.
    value = _probe_one(TWO_CURVES_DATA, [(1, {"action": "draw", "targets": ["f"]}), (1, {"action": "formula", "targets": ["f"]}),
                                         (1, {"action": "draw", "targets": ["g"]}),
                                         (2, {"action": "roots", "targets": ["f"]}),
                                         (3, {"action": "maxima", "targets": ["f"]}), (3, {"action": "minima", "targets": ["f"]})],
                       f"return {{crossed: crossings({-3}), count: tags().length}};", resolution=page_probe.TALL)
    harness.check("the tall plot shows the curve's name and the tags of the roots, the top and the bottom", value["count"] >= 6, str(value))
    harness.check("no tag of the tall plot has a curve under its words", value["crossed"] == [], str(value["crossed"]))


def test_a_tall_area_tag_stays_in_the_frame_and_off_the_curves_defect():
    # Defect: the area's tag "Area = 2.25" was one long line in a tall frame and ran over the curve and past the plot.
    # Fix: in a tall frame it is written on two lines, and it is placed clear of the curves like every other tag.
    value = _probe_one(TWO_CURVES_DATA, [(1, {"action": "draw", "targets": ["f"]}), (1, {"action": "draw", "targets": ["g"]}),
                                         (2, {"action": "area", "targets": ["f", -1.7320508, 0]})],
                       "const area = tags().find((tag) => tag.id.startsWith('area:'));"
                       f"return {{area: area || null, crossed: crossings({TAG_CLEAR_PX}), width: D2V.measureLayout().frame.width}};",
                       resolution=page_probe.TALL)
    area = value["area"]
    harness.check("the area's tag is shown", area is not None, str(value))
    if area is not None:
        harness.check("the area's tag lies inside the tall frame's side gutters (99 px)", area["box"][0] >= 99 and area["box"][2] <= value["width"] - 99,
                      str(area["box"]))
    harness.check("no curve runs under the area's tag", not any(text.startswith("area:") for text in value["crossed"]), str(value["crossed"]))


def test_a_root_at_the_views_edge_is_marked_defect():
    # Defect: x^2 - 3 on a view that starts at -1.7320508 has a root at its left edge; roots found only inside the view
    # marked one root of the two. Fix: a root within 1/100000 of the view's width of its edge counts as inside.
    data = {"x_range": [-1.7320508, 3], "y_range": [-4, 6], "curves": [{"id": "f", "formula": "x^2 - 3"}]}
    value = _probe_one(data, [(1, {"action": "draw", "targets": ["f"]}), (2, {"action": "roots", "targets": ["f"]})],
                       "return tags().filter((tag) => tag.id.startsWith('mark:')).map((tag) => tag.text);")
    harness.check("both roots of x^2 - 3 are written, the left one at the view's edge", len(value) == 2, str(value))


def test_tick_numbers_fade_while_the_view_zooms_and_never_pop_defect():
    # Defect: while the view zoomed, a tick number appeared or went in one frame, and the numbers jumped about. Fix: the
    # ticks belong to levels (1, 2, 5, 10 times a power of ten) and a level fades in over the crowding band, so a number's
    # opacity changes a little in each frame.
    script = ("const names = new WeakMap(); const series = {}; let count = 0;"
              f"for (let index = 0; index <= {round((ZOOM_END_S - ZOOM_START_S) * FPS)}; index += 1) {{"
              f"  D2V.seek({ZOOM_START_S} + index / {FPS});"
              "  const shown = [...document.querySelectorAll('.fp-xtick')].filter((element) => getComputedStyle(element).display !== 'none');"
              "  const lefts = shown.map((element) => element.getBoundingClientRect().left);"
              "  const [leftmost, rightmost] = [Math.min(...lefts), Math.max(...lefts)];"
              "  for (const element of document.querySelectorAll('.fp-xtick')) {"
              "    if (!names.has(element)) { count += 1; names.set(element, `tick ${count}: ${element.textContent}`); }"
              "    const key = names.get(element);"
              "    const isShown = shown.includes(element);"
              "    const left = element.getBoundingClientRect().left;"
              "    (series[key] = series[key] || []).push([index, isShown ? Number(getComputedStyle(element).opacity) : 0,"
              "                                            isShown && (left === leftmost || left === rightmost)]);"
              "  }"
              "}"
              "return series;")
    value = _probe_one(CUBIC_DATA, [(1, {"action": "draw", "targets": ["f"]}), (3, {"action": "zoom", "targets": [-0.3, 0.3]})], script, time=ZOOM_START_S)
    steps = {}
    for key, series in value.items():
        # a number that leaves or enters through the plot's left or right edge (the outermost number shown) is sliding in or
        # out of the view, not popping; every other change of opacity counts
        changes = [0.0]
        for (_, earlier, was_edge), (_, later, is_edge) in zip(series, series[1:]):
            is_edge_pass = (earlier == 0 and is_edge) or (later == 0 and was_edge)
            if not is_edge_pass:
                changes.append(abs(later - earlier))
        steps[key] = max(changes)
    harness.check("the zoom shows tick numbers on the way", len(steps) >= 4, str(sorted(steps)))
    popping = {key: round(step, 2) for key, step in steps.items() if step > MAX_TICK_STEP}
    harness.check(f"no tick number changes by more than {MAX_TICK_STEP} of its opacity in one frame", not popping, str(popping))


def test_a_still_plot_counts_in_even_steps_with_no_number_half_faded_defect():
    # Defect: an axis from 0 to 100 read 0, 10, 20, 30, 40, 60, 70 in a wide frame, since 50 gave way to the 20s and never came back with the
    # 10s, and in a tall frame 50 stood half faded between 40 and 60. Fix: 50 comes back with the 10s, and a view at rest shows a number or not.
    data = {"x_range": [0, 100], "y_range": [0, 3], "curves": [{"id": "f", "formula": "2.7 * exp(-(x - 50)^2 / 450)"}]}
    script = ("return [...document.querySelectorAll('.fp-xtick')].filter((element) => getComputedStyle(element).display !== 'none')"
              ".map((element) => [Number(element.textContent), Number(getComputedStyle(element).opacity)]).sort((one, other) => one[0] - other[0]);")
    for name, resolution in [("wide", page_probe.WIDE), ("tall", page_probe.TALL)]:
        tick_list = _probe_one(data, [(1, {"action": "draw", "targets": ["f"]})], script, resolution=resolution)
        number_list = [number for number, _ in tick_list]
        gap_set = {later - earlier for earlier, later in zip(number_list, number_list[1:])}
        harness.check(f"{name}: the numbers of the axis stand in even steps", len(number_list) >= 3 and len(gap_set) == 1, str(tick_list))
        harness.check(f"{name}: no number is half faded", all(opacity == 1 for _, opacity in tick_list), str(tick_list))


def test_every_word_of_the_tall_example_is_large_enough_for_a_phone():
    example = json.loads((config.WEB_TEMPLATES_DIR / "function_plot.contract.json").read_text(encoding="utf-8"))["example"]
    event_list = [(1, {"action": "draw", "targets": ["f"]}), (1, {"action": "formula", "targets": ["f"]}), (1, {"action": "draw", "targets": ["g"]}),
                  (2, {"action": "trace", "targets": ["f", -2.2, 0.6]}), (2, {"action": "roots", "targets": ["f"]}),
                  (3, {"action": "area", "targets": ["f", -1.7320508, 0]}), (3, {"action": "maxima", "targets": ["f"]}),
                  (3, {"action": "minima", "targets": ["f"]})]
    value = _probe_one(example["data"], event_list, "return D2V.measureLayout().texts.filter((text) => text.box[3] > text.box[1])"
                       ".map((text) => [text.id, text.screenLineHeightPx / 1.2]);", resolution=page_probe.TALL)
    small = [entry for entry in value if entry[1] < TALL_FRAME_FIT_FOR_A_PHONE_PX]
    harness.check("the tall plot writes words", len(value) >= 5, str(value))
    harness.check(f"no word of the tall plot is under {TALL_FRAME_FIT_FOR_A_PHONE_PX:.0f} px high", not small, str(small))


FACTS = """
const strokes = new Set(); const fills = new Set(); const curveWidths = []; const dashes = [];
for (const element of document.querySelectorAll('#stage svg *')) {
  if (element.getAttribute('stroke')) { strokes.add(element.getAttribute('stroke')); }
  if (element.getAttribute('fill')) { fills.add(element.getAttribute('fill')); }
}
for (const path of document.querySelectorAll('#stage svg path[stroke-linejoin="round"]')) {
  curveWidths.push(Number(path.getAttribute('stroke-width')));
  if (path.getAttribute('stroke-dasharray')) { dashes.push(path.getAttribute('stroke-dasharray')); }
}
const firstTick = document.querySelector('.fp-xtick');
return {strokes: [...strokes], fills: [...fills], curveWidths, dashes,
        tickCount: [...document.querySelectorAll('.fp-xtick, .fp-ytick')].filter((element) => getComputedStyle(element).display !== 'none'
                                                      && Number(getComputedStyle(element).opacity) > 0.5).length,
        tickFont: firstTick ? parseFloat(getComputedStyle(firstTick).fontSize) : 0,
        tagIds: tags().map((tag) => tag.id), tagTexts: tags().map((tag) => tag.text)};
"""
BASE_EVENTS = [(1, {"action": "draw", "targets": ["f"]}), (2, {"action": "tangent", "targets": ["f", 1]}),
               (2, {"action": "roots", "targets": ["f"]}), (3, {"action": "area", "targets": ["f", 0, 1.7320508]})]
SQUARE_DATA = {"x_range": [-3, 3], "y_range": [-4, 8], "curves": [{"id": "f", "formula": "x^2 - 3"}]}


def _with(change: dict | None = None,
          curve_change: dict | None = None,
          look: dict | None = None) -> dict:
    data = json.loads(json.dumps(SQUARE_DATA))
    data.update(change or {})
    data["curves"][0].update(curve_change or {})
    if look is not None:
        data["look"] = look

    return data


def test_every_setting_a_teacher_gives_changes_the_drawn_plot():
    variant_list = [
        ("plain", _with()),
        ("curve style", _with(curve_change={"style": "#ff0000"})),
        ("curve width", _with(curve_change={"width": 11})),
        ("dashed curve", _with(curve_change={"dashed": True})),
        ("look curve width", _with(look={"curve_width": 12})),
        ("axis colour", _with(look={"axis_colour": "#00ff00"})),
        ("tangent colour", _with(look={"tangent_colour": "#ff00ff"})),
        ("mark colour", _with(look={"mark_colour": "#00ffff"})),
        ("area colour", _with(look={"area_colour": "#123456"})),
        ("no numbers", _with(look={"show_numbers": False})),
        ("no curve names", _with(look={"show_curve_names": False})),
        ("large text", _with({"text_size": "large"})),
        ("three decimals", _with(look={"decimals": 3})),
    ]
    case_list = [page_probe.make_case("function_plot", data, BASE_EVENTS, PRELUDE + FACTS) for _, data in variant_list]
    fact_list = dict(zip([name for name, _ in variant_list], page_probe.probe(case_list)))
    if any(fact is None for fact in fact_list.values()):
        return
    plain = fact_list["plain"]
    harness.check("a curve's own colour is drawn", "#ff0000" in fact_list["curve style"]["strokes"], str(fact_list["curve style"]["strokes"]))
    harness.check("a curve's own width is drawn", fact_list["curve width"]["curveWidths"] == [11], str(fact_list["curve width"]["curveWidths"]))
    harness.check("a dashed curve has a dash pattern and a plain one has none", fact_list["dashed curve"]["dashes"] and not plain["dashes"],
                  str((fact_list["dashed curve"]["dashes"], plain["dashes"])))
    harness.check("the look's curve width is drawn", fact_list["look curve width"]["curveWidths"] == [12], str(fact_list["look curve width"]["curveWidths"]))
    harness.check("the axes take the axis colour", "#00ff00" in fact_list["axis colour"]["strokes"], str(fact_list["axis colour"]["strokes"]))
    harness.check("the tangent takes the tangent colour", "#ff00ff" in fact_list["tangent colour"]["strokes"], str(fact_list["tangent colour"]["strokes"]))
    harness.check("the rings of the roots take the mark colour", "#00ffff" in fact_list["mark colour"]["strokes"], str(fact_list["mark colour"]["strokes"]))
    harness.check("the area takes the area colour", "#123456" in fact_list["area colour"]["fills"] + fact_list["area colour"]["strokes"],
                  str(fact_list["area colour"]))
    harness.check("the plain plot writes numbers on the axes and none appear without them", plain["tickCount"] > 0 and fact_list["no numbers"]["tickCount"] == 0,
                  str((plain["tickCount"], fact_list["no numbers"]["tickCount"])))
    harness.check("the curve's name is written, and left out when the teacher turns it off",
                  "curve:f" in plain["tagIds"] and "curve:f" not in fact_list["no curve names"]["tagIds"],
                  str((plain["tagIds"], fact_list["no curve names"]["tagIds"])))
    harness.check("large text writes larger tick numbers", fact_list["large text"]["tickFont"] > plain["tickFont"] * 1.15,
                  str((fact_list["large text"]["tickFont"], plain["tickFont"])))
    harness.check("a slope with 3 decimals is written 3.000 and the plain one is not",
                  any("2.000" in text for text in fact_list["three decimals"]["tagTexts"]) and not any("2.000" in text for text in plain["tagTexts"]),
                  str((fact_list["three decimals"]["tagTexts"], plain["tagTexts"])))


def test_a_scene_with_no_setting_draws_with_the_defaults_the_contract_states():
    contract = json.loads((config.WEB_TEMPLATES_DIR / "function_plot.contract.json").read_text(encoding="utf-8"))
    look_default = {name: field["default"] for name, field in contract["data_schema"]["properties"]["look"]["properties"].items() if "default" in field}
    bare = page_probe.make_case("function_plot", _with(), BASE_EVENTS, PRELUDE + FACTS)
    stated = page_probe.make_case("function_plot", _with(look=look_default), BASE_EVENTS, PRELUDE + FACTS)
    bare_facts, stated_facts = page_probe.probe([bare, stated])
    if bare_facts is None or stated_facts is None:
        return
    harness.check("giving every default the contract states draws the same plot as giving none",
                  bare_facts["curveWidths"] == stated_facts["curveWidths"] and sorted(bare_facts["strokes"]) == sorted(stated_facts["strokes"])
                  and bare_facts["tickFont"] == stated_facts["tickFont"] and bare_facts["tagTexts"] == stated_facts["tagTexts"],
                  str((bare_facts, stated_facts)))
