"""The `number_line` template: the three rough edges of its prototype (a tall frame drawing the line across and filling a
third of the screen, a named point's name standing on a jump's arrow head, two partly overlapping jumps writing their
sizes on each other's arcs) and every setting a teacher can give it, each checked on the drawn page.

Each case opens the page in a browser through `support/page_probe.py`, builds the scene a teacher's form would save, and
reads what the page drew. Set `D2V_PAGES_UNDER_TEST` to a folder with the layout of `renderer_web/templates` to run the
cases against the prototype's page, to see each defect case fail first."""

import json

from support import harness
from support import page_probe

import config

TALL_FILL_SHARE = 0.7                                         # the line of a tall frame covers this much of the height a player leaves free, title and caption beside it (the prototype's was across)
MIN_TALL_WORD_PX = 44.0                                       # a word in the 1080 x 1920 frame is at least this high
CLEAR_PX = 3                                                  # a name keeps this far from a shape

PRELUDE = """
const rectOf = (element) => { const box = element.getBoundingClientRect(); return [box.left, box.top, box.right, box.bottom]; };
const isShown = (element) => Number(getComputedStyle(element).opacity) > 0.5;
const texts = () => D2V.measureLayout().texts;
const textBox = (id) => { const found = texts().find((text) => text.id === id); return found ? found.box : null; };
const pathPoints = (selector) => {
  const found = [];
  for (const path of document.querySelectorAll(selector)) {
    if (!isShown(path)) { continue; }
    const total = path.getTotalLength();
    const matrix = path.getScreenCTM();
    for (let index = 0; index <= 300; index += 1) {
      const point = path.ownerSVGElement.createSVGPoint();
      const own = path.getPointAtLength(total * index / 300);
      point.x = own.x; point.y = own.y;
      const screen = point.matrixTransform(matrix);
      found.push([screen.x, screen.y]);
    }
  }
  return found;
};
const meets = (box, other, margin) => box[0] < other[2] + margin && other[0] < box[2] + margin && box[1] < other[3] + margin && other[1] < box[3] + margin;
const holds = (box, [x, y], margin) => x > box[0] + margin && x < box[2] - margin && y > box[1] + margin && y < box[3] - margin;
"""


def _probe_one(data: dict,
               event_list: list[tuple[int, dict]],
               script: str,
               resolution: tuple[int, int] = page_probe.WIDE) -> object:
    return page_probe.probe([page_probe.make_case("number_line", data, event_list, PRELUDE + script, resolution=resolution)])[0]


def test_a_tall_number_line_stands_upright_and_fills_the_frame_defect():
    # Defect: in a tall frame the line was drawn across, 880 px wide in a 1920 px high frame, and filled a third of the
    # screen. Fix: a tall frame draws the line upright, so its length runs down the free part of the frame.
    data = {"range": [-5, 5], "points": [{"id": "a", "at": -3, "label": "a"}, {"id": "b", "at": 2, "label": "b"}],
            "intervals": [{"id": "between", "from": -1, "to": 4, "closed": [True, False]}], "caption": "Every number in the **shaded part**"}
    event_list = [(1, {"action": "show"}), (1, {"action": "mark", "targets": ["a", "b"]}), (2, {"action": "compare", "targets": ["a", "b"]}),
                  (3, {"action": "clear"}), (3, {"action": "shade", "targets": ["between"]}), (3, {"action": "caption", "at": 0.7})]
    value = _probe_one(data, event_list,
                       "const lines = [...document.querySelectorAll('#stage svg line')].filter(isShown).map(rectOf);"
                       "const longest = lines.sort((a, b) => Math.max(b[2] - b[0], b[3] - b[1]) - Math.max(a[2] - a[0], a[3] - a[1]))[0];"
                       "return {line: longest, frame: D2V.measureLayout().frame};",
                       resolution=page_probe.TALL)
    left, top, right, bottom = value["line"]
    harness.check("the line of a tall frame stands upright", bottom - top > right - left, str(value["line"]))
    free_height = value["frame"]["height"] - config.settings.video.shorts_safe_top_px - config.settings.video.shorts_safe_bottom_px
    harness.check(f"the line fills at least {TALL_FILL_SHARE:.0%} of the free height", (bottom - top) / free_height >= TALL_FILL_SHARE,
                  f"{(bottom - top) / free_height:.0%}; {value['line']}")


def test_a_named_point_never_stands_on_a_jumps_arrow_head_defect():
    # Defect: a point named where a jump lands (or starts) had its name written above its dot, and the jump's arrow head
    # stood there. Fix: the name stands beside the dot, on the side the arc does not go to.
    data = {"range": [0, 10], "points": [{"id": "start", "at": 2, "label": "start"}, {"id": "goal", "at": 6, "label": "goal"}],
            "jumps": [{"id": "up", "from": 2, "to": 6}]}
    for name, resolution in (("wide", page_probe.WIDE), ("tall", page_probe.TALL)):
        value = _probe_one(data, [(1, {"action": "show"}), (1, {"action": "mark", "targets": ["start", "goal"]}), (2, {"action": "jump", "targets": ["up"]})],
                           "const names = ['point:start', 'point:goal'].map((id) => [id, textBox(id)]);"
                           "const heads = [...document.querySelectorAll('#stage svg polygon')].filter(isShown).map(rectOf);"
                           "const points = pathPoints('#stage svg path');"
                           f"return {{names, heads, onArc: names.filter(([id, box]) => box && points.some((point) => holds(box, point, 0))).map(([id]) => id),"
                           f"        onHead: names.filter(([id, box]) => box && heads.some((head) => meets(box, head, {CLEAR_PX}))).map(([id]) => id)}};",
                           resolution=resolution)
        harness.check(f"{name}: both names are written", all(box for _, box in value["names"]), str(value["names"]))
        harness.check(f"{name}: no name stands on an arrow head", value["onHead"] == [], str(value))
        harness.check(f"{name}: no name has the arc under its words", value["onArc"] == [], str(value))


def test_two_partly_overlapping_jumps_write_their_sizes_clear_of_each_others_arcs_defect():
    # Defect: jumps 2 to 6 and 4 to 8 must cross, and their sizes were written on the other jump's arc. Fix: the later
    # jump stands one lane higher, and a size is moved along its arc to the spot no arc and no other size touches.
    data = {"range": [0, 10], "jumps": [{"id": "first", "from": 2, "to": 6}, {"id": "second", "from": 4, "to": 8}]}
    for name, resolution in (("wide", page_probe.WIDE), ("tall", page_probe.TALL)):
        value = _probe_one(data, [(1, {"action": "show"}), (2, {"action": "jump", "targets": ["first", "second"]})],
                           "const first = textBox('jump:first'); const second = textBox('jump:second');"
                           "const points = pathPoints('#stage svg path');"
                           "const onArc = (box) => box ? points.filter((point) => holds(box, point, 2)).length : -1;"
                           "return {first, second, firstOnArc: onArc(first), secondOnArc: onArc(second),"
                           "        together: Boolean(first && second && meets(first, second, 6))};",
                           resolution=resolution)
        harness.check(f"{name}: both sizes are written", bool(value["first"]) and bool(value["second"]), str(value))
        harness.check(f"{name}: no size has an arc under its words", value["firstOnArc"] == 0 and value["secondOnArc"] == 0, str(value))
        harness.check(f"{name}: the two sizes do not touch", not value["together"], str(value))


def test_every_word_of_the_tall_examples_is_large_enough_for_a_phone():
    contract = json.loads((config.WEB_TEMPLATES_DIR / "number_line.contract.json").read_text(encoding="utf-8"))
    last = max(event["animation"] for event in contract["example"]["events"])
    event_list = [(1, {"action": "show"})] + [(min(event["animation"] - last + 3, 3), {key: value for key, value in event.items() if key != "animation"})
                                              for event in contract["example"]["events"] if event["animation"] >= last - 2 and event["action"] != "show"]
    cases = {"the contract's example": (contract["example"]["data"], event_list),
             "a line of fractions": ({"range": [0, 2], "denominator": 4, "splits": [{"id": "q", "from": 0, "to": 1, "parts": 4}]},
                                     [(1, {"action": "show"}), (2, {"action": "split", "targets": ["q"]}), (3, {"action": "take", "targets": ["q", 3]})])}
    for name, (data, events) in cases.items():
        value = _probe_one(data, events, "return D2V.measureLayout().texts.filter((text) => text.box[3] > text.box[1])"
                           ".map((text) => [text.id, text.screenLineHeightPx / 1.2]);", resolution=page_probe.TALL)
        small = [entry for entry in value if entry[1] < MIN_TALL_WORD_PX]
        harness.check(f"{name}: the tall line writes words", len(value) >= 5, str(value))
        harness.check(f"{name}: no word is under {MIN_TALL_WORD_PX:.0f} px high", not small, str(small))


FACTS = """
const strokes = new Set(); const fills = new Set();
for (const element of document.querySelectorAll('#stage svg *')) {
  if (element.getAttribute('stroke')) { strokes.add(element.getAttribute('stroke')); }
  if (element.getAttribute('fill')) { fills.add(element.getAttribute('fill')); }
}
const lines = [...document.querySelectorAll('#stage svg line')].filter(isShown).map((line) => ({box: rectOf(line), width: Number(line.getAttribute('stroke-width'))}));
const longest = lines.sort((a, b) => Math.max(b.box[2] - b.box[0], b.box[3] - b.box[1]) - Math.max(a.box[2] - a.box[0], a.box[3] - a.box[1]))[0];
const arcs = [...document.querySelectorAll('#stage svg path')].filter(isShown).map(rectOf);
const dots = [...document.querySelectorAll('#stage svg circle')].filter(isShown).map((circle) => Number(circle.getAttribute('r')));
const bands = [...document.querySelectorAll('#stage svg rect')].map((rect) => Number(getComputedStyle(rect).opacity)).filter((opacity) => opacity > 0.01 && opacity < 0.9);
const numbers = texts().filter((text) => text.id.startsWith('tick:'));
return {strokes: [...strokes], fills: [...fills], lineWidth: longest ? longest.width : 0, longest: longest ? longest.box : null,
        arcHeights: arcs.map((box) => box[3] - box[1]), dotRadii: dots, bands, numberCount: numbers.length,
        numberFont: numbers.length ? numbers[0].screenLineHeightPx / 1.2 : 0, heads: [...document.querySelectorAll('#stage svg polygon')].filter(isShown).length,
        fractions: document.querySelectorAll('.nl-frac').length, texts: texts().map((text) => text.text)};
"""
BASE_DATA = {"range": [-5, 5], "points": [{"id": "p", "at": 1, "label": "p"}], "jumps": [{"id": "j", "from": -3, "by": 5}],
             "intervals": [{"id": "i", "from": 2, "to": 4, "closed": [True, False]}]}
BASE_EVENTS = [(1, {"action": "show"}), (1, {"action": "mark", "targets": ["p"]}), (2, {"action": "jump", "targets": ["j"]}),
               (3, {"action": "shade", "targets": ["i"]})]


def _with(change: dict | None = None,
          look: dict | None = None,
          item_change: dict | None = None) -> dict:
    data = json.loads(json.dumps(BASE_DATA))
    data.update(change or {})
    if look is not None:
        data["look"] = look
    for kind, changes in (item_change or {}).items():
        data[kind][0].update(changes)

    return data


def test_every_setting_a_teacher_gives_changes_the_drawn_line():
    variant_list = [
        ("plain", _with()),
        ("point colour", _with(item_change={"points": {"style": "#ff0000"}})),
        ("jump colour", _with(item_change={"jumps": {"style": "#00ff00"}})),
        ("interval colour", _with(item_change={"intervals": {"style": "#0000ff"}})),
        ("line width", _with(look={"line_width": 13})),
        ("dot size", _with(look={"dot_size": 25})),
        ("arc height", _with(look={"arc_height": 2})),
        ("shading strength", _with(look={"shade_strength": 0.5})),
        ("line colour", _with(look={"line_colour": "#ff00ff"})),
        ("number colour", _with(look={"number_colour": "#00ffff"})),
        ("no numbers", _with(look={"show_numbers": False})),
        ("no arrows", _with(look={"show_arrows": False})),
        ("large text", _with({"text_size": "large"})),
        ("every second number", _with({"label_every": 2})),
        ("upright", _with({"direction": "upright"})),
    ]
    case_list = [page_probe.make_case("number_line", data, BASE_EVENTS, PRELUDE + FACTS) for _, data in variant_list]
    fact_list = dict(zip([name for name, _ in variant_list], page_probe.probe(case_list)))
    if any(fact is None for fact in fact_list.values()):
        return
    plain = fact_list["plain"]
    harness.check("a point's own colour is drawn", "#ff0000" in fact_list["point colour"]["fills"], str(fact_list["point colour"]["fills"]))
    harness.check("a jump's own colour is drawn", "#00ff00" in fact_list["jump colour"]["strokes"], str(fact_list["jump colour"]["strokes"]))
    harness.check("an interval's own colour is drawn", "#0000ff" in fact_list["interval colour"]["fills"], str(fact_list["interval colour"]["fills"]))
    harness.check("the line width is drawn", fact_list["line width"]["lineWidth"] > plain["lineWidth"] * 1.5, str((fact_list["line width"]["lineWidth"], plain["lineWidth"])))
    harness.check("the dot size is drawn", max(fact_list["dot size"]["dotRadii"]) > max(plain["dotRadii"]) * 1.5,
                  str((fact_list["dot size"]["dotRadii"], plain["dotRadii"])))
    harness.check("higher arcs are drawn", max(fact_list["arc height"]["arcHeights"]) > max(plain["arcHeights"]) * 1.15,
                  str((fact_list["arc height"]["arcHeights"], plain["arcHeights"])))
    harness.check("a stronger shading is drawn", max(fact_list["shading strength"]["bands"] or [0]) > max(plain["bands"] or [0]) + 0.1,
                  str((fact_list["shading strength"]["bands"], plain["bands"])))
    harness.check("the line takes the line colour", "#ff00ff" in fact_list["line colour"]["strokes"], str(fact_list["line colour"]["strokes"]))
    harness.check("the numbers take the number colour", fact_list["number colour"]["texts"] and "#00ffff" not in plain["strokes"], str(fact_list["number colour"]["strokes"]))
    harness.check("numbers stand under the line and none do without them", plain["numberCount"] > 0 and fact_list["no numbers"]["numberCount"] == 0,
                  str((plain["numberCount"], fact_list["no numbers"]["numberCount"])))
    harness.check("the line has arrow heads and a segment has fewer", fact_list["no arrows"]["heads"] < plain["heads"], str((fact_list["no arrows"]["heads"], plain["heads"])))
    harness.check("large text writes larger numbers", fact_list["large text"]["numberFont"] > plain["numberFont"] * 1.15,
                  str((fact_list["large text"]["numberFont"], plain["numberFont"])))
    harness.check("every second number writes fewer numbers", fact_list["every second number"]["numberCount"] < plain["numberCount"],
                  str((fact_list["every second number"]["numberCount"], plain["numberCount"])))
    box = fact_list["upright"]["longest"]
    harness.check("an upright line in a wide frame stands upright", box is not None and box[3] - box[1] > box[2] - box[0], str(box))


def test_a_line_of_fractions_writes_fractions_and_a_split_takes_parts():
    data = {"range": [0, 2], "denominator": 4, "splits": [{"id": "q", "from": 0, "to": 1, "parts": 4}]}
    value = _probe_one(data, [(1, {"action": "show"}), (2, {"action": "split", "targets": ["q"]}), (3, {"action": "take", "targets": ["q", 3]})],
                       FACTS)
    harness.check("the line and the taken part write fractions", value["fractions"] >= 4, str(value["fractions"]))
    harness.check("the taken fraction 3 over 4 is written", any(text == "34" for text in value["texts"]), str(value["texts"]))


def test_a_zoom_opens_a_line_of_its_own_with_its_own_numbers():
    data = {"range": [0, 4], "step": 1, "zooms": [{"id": "tenths", "from": 2, "to": 3}], "points": [{"id": "p", "at": 2.5, "on": "tenths"}]}
    value = _probe_one(data, [(1, {"action": "show"}), (2, {"action": "zoom", "targets": ["tenths"]}), (3, {"action": "mark", "targets": ["p"]})],
                       "return texts().map((text) => text.text);")
    harness.check("the zoomed line writes the tenths between 2 and 3", {"2.0", "2.5", "3.0"} <= set(value), str(value))
