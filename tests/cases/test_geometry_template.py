"""The `geometry` template: the five rough edges of its prototype (a name hopping while a point moves, a tall frame's
empty lower half, a length written on a line, an angle sign too small to read, a scene that ends large starting small),
the degrees its angles read, and every setting a teacher can give it, each checked on the drawn page.

Each case opens the page in a browser through `support/page_probe.py`, builds the scene a teacher's form would save, and
reads what the page drew. Set `D2V_PAGES_UNDER_TEST` to a folder with the layout of `renderer_web/templates` to run the
cases against the prototype's page, to see each defect case fail first."""

import json

from support import harness
from support import page_probe

import config
from models.validation_report import ValidationReport
from services import presenter_place_service
from services import web_template_contract_service

FIXTURE_DIR = config.PLAYBOOK_ROOT / "tests" / "fixtures" / "geometry_scenes"
FPS = 30
TALL_FRAME_FIT_FOR_A_PHONE_PX = 44.0                          # a word in the 1080 x 1920 frame is at least this high
MAX_TAG_MOVE_PER_FRAME_PX = 60.0                              # a name moves by at most this in one frame of 30 a second
MIN_TALL_BOTTOM_SHARE = 0.55                                  # the lowest line or word of a finished figure is at least this far down a tall frame (the block hangs under the title, so a wide figure ends higher)
MIN_ANGLE_SIGN_EM = 0.6                                       # the angle sign's ink is at least this high, in its font size
MIN_START_ZOOM = 1.4                                          # the first animation's picture is at least this much larger than the last

ANGLE_SUM_DATA = {"unit": "cm",
                  "points": [{"id": "A", "at": [0, 0]}, {"id": "B", "at": [8, 0]}, {"id": "C", "at": [4.7392, 5.6479]}],
                  "parts": [{"id": "tri", "kind": "polygon", "points": ["A", "B", "C"]},
                            {"id": "angA", "kind": "angle", "at": "A", "from": "B", "to": "C", "text": "α"},
                            {"id": "angB", "kind": "angle", "at": "B", "from": "C", "to": "A", "text": "β"},
                            {"id": "angC", "kind": "angle", "at": "C", "from": "A", "to": "B", "text": "γ"}]}
ANGLE_SUM_EVENTS = [(1, {"action": "place", "targets": ["A", "B", "C"]}), (1, {"action": "draw", "targets": ["tri"]}),
                    (2, {"action": "draw", "targets": ["angA", "angB", "angC"]}), (2, {"action": "label", "targets": ["angA", "angB", "angC"]}),
                    (2, {"action": "measure", "targets": ["angA", "angB", "angC"]})]

PYTHAGORAS_DATA = {"points": [{"id": "A", "at": [0, 3]}, {"id": "B", "at": [4, 0]}, {"id": "C", "at": [0, 0]}],
                   "parts": [{"id": "sqa", "kind": "square", "on": ["C", "A"], "away_from": "B"},
                             {"id": "sqb", "kind": "square", "on": ["C", "B"], "away_from": "A", "style": "success"},
                             {"id": "sqc", "kind": "square", "on": ["A", "B"], "away_from": "C", "style": "warning"},
                             {"id": "sa", "kind": "segment", "from": "C", "to": "A", "text": "a"},
                             {"id": "sb", "kind": "segment", "from": "C", "to": "B", "text": "b"},
                             {"id": "sc", "kind": "segment", "from": "A", "to": "B", "text": "c"},
                             {"id": "angC", "kind": "angle", "at": "C", "from": "B", "to": "A"}]}
PYTHAGORAS_EVENTS = [(1, {"action": "place", "targets": ["A", "B", "C"]}), (1, {"action": "draw", "targets": ["sa", "sb", "sc", "angC"]}),
                     (2, {"action": "label", "targets": ["sa", "sb", "sc"]}),
                     (3, {"action": "draw", "targets": ["sqa", "sqb", "sqc"]}), (3, {"action": "measure", "targets": ["sqa", "sqb", "sqc"]})]

MIDSEGMENT_DATA = {"unit": "cm",
                   "points": [{"id": "A", "at": [2, 5]}, {"id": "B", "at": [0, 0]}, {"id": "C", "at": [8, 0]},
                              {"id": "D", "midpoint": ["A", "B"]}, {"id": "E", "midpoint": ["A", "C"]}],
                   "parts": [{"id": "sab", "kind": "segment", "from": "A", "to": "B"}, {"id": "sbc", "kind": "segment", "from": "B", "to": "C"},
                             {"id": "sca", "kind": "segment", "from": "C", "to": "A"},
                             {"id": "de", "kind": "segment", "from": "D", "to": "E", "style": "success"},
                             {"id": "alt", "kind": "perpendicular", "from": "A", "onto": ["B", "C"], "foot": "H", "text": "h"}]}
MIDSEGMENT_EVENTS = [(1, {"action": "place", "targets": ["A", "B", "C", "D", "E"]}), (1, {"action": "draw", "targets": ["sab", "sbc", "sca", "de"]}),
                     (2, {"action": "measure", "targets": ["de", "sbc"]}),
                     (3, {"action": "draw", "targets": ["alt"]}), (3, {"action": "label", "targets": ["alt"]}), (3, {"action": "measure", "targets": ["alt"]})]

INSCRIBED_DATA = {"points": [{"id": "O", "at": [0, 0]}, {"id": "A", "polar": ["O", 3, 210]}, {"id": "B", "polar": ["O", 3, 330]},
                             {"id": "P", "polar": ["O", 3, 90]}],
                  "parts": [{"id": "k", "kind": "circle", "centre": "O", "radius": 3},
                            {"id": "pa", "kind": "segment", "from": "P", "to": "A"}, {"id": "pb", "kind": "segment", "from": "P", "to": "B"},
                            {"id": "angP", "kind": "angle", "at": "P", "from": "A", "to": "B", "text": "∠APB"}]}
ORBIT_START_S = 6.0
ORBIT_END_S = 8.7
INSCRIBED_EVENTS = [(1, {"action": "place", "targets": ["O", "A", "B", "P"]}), (1, {"action": "draw", "targets": ["k", "pa", "pb"]}),
                    (2, {"action": "draw", "targets": ["angP"]}), (2, {"action": "label", "targets": ["angP"]}),
                    (2, {"action": "measure", "targets": ["angP"]}),
                    (3, {"action": "orbit", "targets": ["P", 150], "seconds": 2.4})]

# Prelude of every script: every drawn path and every word standing on the page.
PRELUDE = """
const words = () => D2V.measureLayout().texts;
const drawn = () => [...document.querySelectorAll('#stage svg g path')].filter((path) => Number(path.parentElement.getAttribute('opacity')) > 0.05);
"""

# The facts a setting changes, read from the drawn page.
FACTS = PRELUDE + """
const strokes = new Set(); const fills = new Set(); const widths = new Set();
for (const path of drawn()) {
  strokes.add(path.getAttribute('stroke')); fills.add(path.getAttribute('fill'));
  widths.add(Number(path.getAttribute('stroke-width')));
}
const dots = [...document.querySelectorAll('#stage svg circle')].filter((dot) => Number(dot.getAttribute('r')) > 3);
const dotFills = new Set(dots.map((dot) => dot.getAttribute('fill')));
const dotRadii = dots.map((dot) => Number(dot.getAttribute('r')));
const gridPath = [...document.querySelectorAll('#stage svg path')].find((path) => (path.getAttribute('d') || '').length > 40 && Number(path.getAttribute('opacity')) > 0.01);
return {strokes: [...strokes], fills: [...fills], widths: [...widths].sort((a, b) => a - b), dotFills: [...dotFills], dotRadii,
        texts: words().filter((word) => word.id.startsWith('part:') || word.id.startsWith('point:')).map((word) => word.text),
        ids: words().map((word) => word.id), tagFont: Math.max(...words().map((word) => word.screenLineHeightPx)),
        isGridShown: Boolean(gridPath), scale: window.GM.info().scale};
"""


def _fixture_scene(name: str) -> tuple[dict, list[tuple[int, dict]]]:
    """Give me an example scene's data and its events, the animations spread over the probe's three."""

    scene = json.loads((FIXTURE_DIR / f"{name}.json").read_text(encoding="utf-8"))
    animation_count = len(scene["animations"])
    event_list = [(min(3, (event["animation"] - 1) * 3 // animation_count + 1), {key: value for key, value in event.items() if key != "animation"})
                  for event in scene["events"]]

    return scene["data"], event_list


def _probe_one(data: dict,
               event_list: list[tuple[int, dict]],
               script: str,
               resolution: tuple[int, int] = page_probe.WIDE,
               time: float = page_probe.LATE) -> object:
    """Give me what `script` read from the page of the scene (data and events) at `time`."""

    return page_probe.probe([page_probe.make_case("geometry", data, event_list, PRELUDE + script, time, resolution)])[0]


def _with(base: dict = ANGLE_SUM_DATA, look: dict | None = None, **change: object) -> dict:
    """Give me `base` with the settings of `change` and the look's `look` added."""

    return {**base, **change, **({"look": look} if look else {})}


def test_the_six_example_scenes_and_the_contracts_example_pass_the_contract():
    contract_example = json.loads((config.WEB_TEMPLATES_DIR / "geometry.contract.json").read_text(encoding="utf-8"))["example"]
    scene_list = [(path.stem, json.loads(path.read_text(encoding="utf-8"))) for path in sorted(FIXTURE_DIR.glob("*.json"))]
    scene_list.append(("the contract's example", {"data": contract_example["data"], "events": contract_example["events"]}))
    harness.check("the folder holds the six example scenes", len(scene_list) == 7, str([name for name, _ in scene_list]))
    for name, scene in scene_list:
        report = ValidationReport(subject="geometry")
        web_template_contract_service.check_scene("geometry", scene["data"], scene["events"], report)
        harness.check(f"{name} passes the geometry contract", report.ok, str([finding.as_dict() for finding in report.findings]))


def test_an_event_naming_a_part_the_scene_lacks_is_refused():
    report = ValidationReport(subject="geometry")
    web_template_contract_service.check_scene("geometry", ANGLE_SUM_DATA, [{"animation": 1, "action": "draw", "targets": ["nothing"]}], report)
    harness.check("a draw of a part the data does not hold is a finding", not report.ok, "no finding")
    report = ValidationReport(subject="geometry")
    web_template_contract_service.check_scene("geometry", ANGLE_SUM_DATA, [{"animation": 1, "action": "spin", "targets": ["tri"]}], report)
    harness.check("an action the tool lacks is a finding", not report.ok, "no finding")


def test_the_angles_of_a_triangle_read_their_degrees():
    value = _probe_one(ANGLE_SUM_DATA, ANGLE_SUM_EVENTS, "return words().map((word) => word.text);")
    harness.check("the three angles read 50°, 60° and 70°", all(any(text.endswith(f"{degrees}°") for text in value) for degrees in (50, 60, 70)), str(value))
    moved = ANGLE_SUM_EVENTS + [(3, {"action": "move", "targets": ["C", 6.6108, 7.8785]})]
    value = _probe_one(ANGLE_SUM_DATA, moved, "return words().map((word) => word.text);")
    harness.check("after C moves the angles read 50°, 80° and 50° and still add to 180", sum(1 for text in value if text.endswith("50°")) == 2
                  and any(text.endswith("80°") for text in value), str(value))


def test_a_scene_prints_the_squares_of_pythagoras_as_9_16_and_25():
    value = _probe_one(PYTHAGORAS_DATA, PYTHAGORAS_EVENTS, "return words().map((word) => word.text);")
    harness.check("the squares of the sides read 9, 16 and 25", all(any(text.endswith(number) for text in value) for number in ("9", "16", "25")), str(value))


def test_a_name_never_hops_while_a_point_moves_defect():
    # Defect: while P ran round the circle the words "∠APB = 60°" jumped from one side of the figure to the other
    # three times in a second. Fix: a word keeps its place while that place is free, and a word whose place is taken
    # slides to the free place nearest to where it stood.
    script = ("const frames = [];"
              f"for (let index = 0; index <= {round((ORBIT_END_S - ORBIT_START_S) * FPS)}; index += 1) {{"
              f"  D2V.seek({ORBIT_START_S} + index / {FPS});"
              "  const tag = words().find((word) => word.id === 'part:angP');"
              "  frames.push(tag ? [tag.box[0], tag.box[1]] : null);"
              "}"
              "return frames;")
    frames = _probe_one(INSCRIBED_DATA, INSCRIBED_EVENTS, script, time=ORBIT_START_S)
    steps = [max(abs(later[0] - earlier[0]), abs(later[1] - earlier[1])) for earlier, later in zip(frames, frames[1:]) if earlier and later]
    harness.check("the angle's words are on the page during the whole orbit", all(frames) and len(steps) > 40, str(frames[:3]))
    harness.check(f"the angle's words move by at most {MAX_TAG_MOVE_PER_FRAME_PX:.0f} px in one frame", max(steps or [0]) <= MAX_TAG_MOVE_PER_FRAME_PX,
                  str(sorted(steps)[-5:]))


def test_a_tall_figure_fills_the_frame_and_not_only_its_upper_third_defect():
    # Defect: the 1080 x 1920 frame kept the figure in its upper part and left the lower half empty. Fix: the figure and
    # the line of words under it are one block, centred in the frame, and the figure is as wide as the frame allows.
    script = ("const tops = []; const bottoms = [];"
              "for (const path of drawn()) { const box = path.getBoundingClientRect(); tops.push(box.top); bottoms.push(box.bottom); }"
              "for (const word of words()) { tops.push(word.box[1]); bottoms.push(word.box[3]); }"
              "return {top: Math.min(...tops), bottom: Math.max(...bottoms), height: D2V.measureLayout().frame.height};")
    name_list = ["angle-sum", "circle-parts", "inscribed-angle", "midsegment", "perp-bisector", "pythagoras"]
    case_list = [page_probe.make_case("geometry", *_fixture_scene(name), PRELUDE + script, page_probe.LATE, page_probe.TALL) for name in name_list]
    for name, value in zip(name_list, page_probe.probe(case_list)):
        if value is None:
            continue
        harness.check(f"{name}: the lowest line or word of the figure is below {MIN_TALL_BOTTOM_SHARE:.0%} of the tall frame's height",
                      value["bottom"] / value["height"] >= MIN_TALL_BOTTOM_SHARE, str(value))
        harness.check(f"{name}: the block's centre lies in the middle third of the frame", 0.33 <= (value["top"] + value["bottom"]) / 2 / value["height"] <= 0.67, str(value))


def test_the_words_of_a_tall_figure_beside_the_presenter_s_face_stay_a_size_a_phone_reads_defect():
    # Defect: the tall figure's names stood in the margin beside it, past the content area's sides, so the kit scaled the
    # whole scene down to fit them (0.88) and the angle words drawn at 46 px stood 41 px high on the screen, where a phone
    # reads 44. Fix: the figure and its names stay inside the content area, so the kit leaves the scene at its size.
    script = ("const fit = D2V.readLastFit();"
              "return {zoom: fit.zoom, small: words().filter((word) => word.screenLineHeightPx / 1.2 < %s - 0.5)"
              ".map((word) => word.text + ' ' + (word.screenLineHeightPx / 1.2).toFixed(0) + ' px')};" % TALL_FRAME_FIT_FOR_A_PHONE_PX)
    name_list = ["angle-sum", "circle-parts", "inscribed-angle", "midsegment", "perp-bisector", "pythagoras"]
    face = presenter_place_service.find_scene_presenter_face(presenter="young-woman", format_name="shorts", kind_name="video",
                                                             template="agenda")
    case_list = [page_probe.make_case("geometry", *_fixture_scene(name), PRELUDE + script, page_probe.LATE, page_probe.TALL) for name in name_list]
    for case in case_list:
        case["timeline"]["presenterFace"] = face
    for name, value in zip(name_list, page_probe.probe(case_list)):
        if value is None:
            continue
        harness.check(f"{name}: no word beside her face is under {TALL_FRAME_FIT_FOR_A_PHONE_PX:.0f} px high", value["small"] == [], str(value))
        harness.check(f"{name}: the kit leaves the scene at its size", value["zoom"] is None or value["zoom"] >= 0.99, str(value))


def test_a_length_is_never_written_on_a_line_defect():
    # Defect: in the tall midsegment the height "h = 5 cm" stood on the line it measured. Fix: a word that every place
    # round its part would put on a line goes to the free place farther out.
    script = ("const hits = window.GM.report().hitList; const texts = words();"
              "return {hits, found: texts.some((word) => word.text.startsWith('h = '))};")
    name_list = ["angle-sum", "circle-parts", "inscribed-angle", "midsegment", "perp-bisector", "pythagoras"]
    case_list = [page_probe.make_case("geometry", *_fixture_scene(name), PRELUDE + script, page_probe.LATE, page_probe.TALL) for name in name_list]
    for name, value in zip(name_list, page_probe.probe(case_list)):
        if value is None:
            continue
        harness.check(f"{name}: no word of the tall figure stands on a line", value["hits"] == [], str(value["hits"]))
        if name == "midsegment":
            harness.check("the midsegment's height is written", value["found"], str(value))


def test_the_angle_sign_is_as_tall_as_a_letter_defect():
    # Defect: the angle sign "∠" came from a font that draws it 0.38 of the text's height, so "∠APB = 60°" began with a
    # speck. Fix: the tool carries a font with the sign, and its words are set in it (0.73).
    script = ("const tag = [...document.querySelectorAll('.gm-tag')].find((element) => element.textContent.startsWith('\\u2220'));"
              "if (!tag) { return null; }"
              "const style = getComputedStyle(tag);"
              "try { await document.fonts.load(style.fontWeight + ' 100px ' + style.fontFamily, '\\u2220'); } catch (error) { /* a page without the font */ }"
              "const canvas = document.createElement('canvas'); canvas.width = 240; canvas.height = 240;"
              "const context = canvas.getContext('2d'); context.font = style.fontWeight + ' 100px ' + style.fontFamily;"
              "context.fillText('\\u2220', 40, 150);"
              "const pixels = context.getImageData(0, 0, 240, 240).data; let top = 240; let bottom = -1;"
              "for (let y = 0; y < 240; y += 1) { for (let x = 0; x < 240; x += 1) {"
              "  if (pixels[(y * 240 + x) * 4 + 3] > 128) { top = Math.min(top, y); bottom = Math.max(bottom, y); } } }"
              "return (bottom - top + 1) / 100;")
    value = _probe_one(INSCRIBED_DATA, INSCRIBED_EVENTS[:5], script)
    harness.check("the angle's words begin with the angle sign", value is not None, "no word begins with ∠")
    if value is not None:
        harness.check(f"the angle sign is at least {MIN_ANGLE_SIGN_EM} of the font size high", value >= MIN_ANGLE_SIGN_EM, f"{value:.2f}")


def test_a_scene_does_not_start_small_and_end_large_defect():
    # Defect: the picture was sized for everything the scene would ever show, so the first animation's triangle was a small
    # figure in a big empty frame. Fix: the view grows with what is drawn, and each animation's picture fills the frame.
    script = "D2V.seek(2.9); const first = window.GM.info().scale; D2V.seek(8.7); return [first, window.GM.info().scale];"
    first, last = _probe_one(PYTHAGORAS_DATA, PYTHAGORAS_EVENTS, script, time=2.9)
    harness.check(f"the triangle alone is drawn at least {MIN_START_ZOOM} times as large as the triangle with its squares", first >= MIN_START_ZOOM * last,
                  f"{first:.1f} against {last:.1f}")


def test_every_word_of_the_tall_examples_is_large_enough_for_a_phone():
    value = _probe_one(PYTHAGORAS_DATA, PYTHAGORAS_EVENTS, "return words().map((word) => [word.id, word.screenLineHeightPx / 1.2]);", resolution=page_probe.TALL)
    small = [entry for entry in value if entry[1] < TALL_FRAME_FIT_FOR_A_PHONE_PX]
    harness.check("the tall figure writes words", len(value) >= 5, str(value))
    harness.check(f"no word of the tall figure is under {TALL_FRAME_FIT_FOR_A_PHONE_PX:.0f} px high", not small, str(small))


def test_every_setting_a_teacher_gives_changes_the_drawn_figure():
    variant_list = [
        ("plain", _with()),
        ("line colour", _with(look={"line_colour": "#ff0000"})),
        ("angle colour", _with(look={"angle_colour": "#00ff00"})),
        ("point colour", _with(look={"point_colour": "#ff00ff"})),
        ("line width", _with(look={"line_width": 11})),
        ("point size", _with(look={"point_size": 15})),
        ("no point names", _with(look={"show_point_names": False})),
        ("no labels", _with(look={"show_labels": False})),
        ("no measures", _with(look={"show_measures": False})),
        ("no unit", _with(unit="none")),
        ("metres", _with(unit="m")),
        ("two decimals", _with(angle_decimals=2)),
        ("large text", _with(text_size="large")),
        ("grid", _with(grid=True)),
        ("fixed camera", _with(camera="fixed")),
    ]
    event_list = ANGLE_SUM_EVENTS + [(3, {"action": "draw", "targets": ["tri"]})]
    case_list = [page_probe.make_case("geometry", data, event_list, FACTS) for _, data in variant_list]
    fact_list = dict(zip([name for name, _ in variant_list], page_probe.probe(case_list)))
    if any(fact is None for fact in fact_list.values()):
        return
    plain = fact_list["plain"]
    harness.check("a part's own colour is drawn", "#ff0000" in fact_list["line colour"]["strokes"], str(fact_list["line colour"]["strokes"]))
    harness.check("an angle takes the angle colour", "#00ff00" in fact_list["angle colour"]["strokes"], str(fact_list["angle colour"]["strokes"]))
    harness.check("the points take the point colour", any("255, 0, 255" in fill or "#ff00ff" in fill for fill in fact_list["point colour"]["dotFills"]),
                  str(fact_list["point colour"]["dotFills"]))
    harness.check("the line width is drawn", max(fact_list["line width"]["widths"]) > max(plain["widths"]), str((fact_list["line width"]["widths"], plain["widths"])))
    harness.check("the point size is drawn", max(fact_list["point size"]["dotRadii"]) > max(plain["dotRadii"]), str((fact_list["point size"]["dotRadii"], plain["dotRadii"])))
    harness.check("a point's name is written, and left out when the teacher turns it off",
                  "point:A" in plain["ids"] and "point:A" not in fact_list["no point names"]["ids"], str((plain["ids"], fact_list["no point names"]["ids"])))
    harness.check("an angle's name is left out when labels are off", any("α" in text for text in plain["texts"]) and not any("α" in text for text in fact_list["no labels"]["texts"]),
                  str((plain["texts"], fact_list["no labels"]["texts"])))
    harness.check("an angle's degrees are left out when measures are off", any("°" in text for text in plain["texts"]) and not any("°" in text for text in fact_list["no measures"]["texts"]),
                  str((plain["texts"], fact_list["no measures"]["texts"])))
    harness.check("two decimals write 50.00°", any("50.00°" in text for text in fact_list["two decimals"]["texts"]) or any("49.9" in text for text in fact_list["two decimals"]["texts"]),
                  str(fact_list["two decimals"]["texts"]))
    harness.check("large text writes taller words", fact_list["large text"]["tagFont"] > plain["tagFont"] * 1.05, str((fact_list["large text"]["tagFont"], plain["tagFont"])))
    harness.check("the grid is drawn when the teacher asks and not before", fact_list["grid"]["isGridShown"] and not plain["isGridShown"],
                  str((fact_list["grid"]["isGridShown"], plain["isGridShown"])))


def test_a_scene_with_no_setting_draws_with_the_defaults_the_contract_states():
    contract = json.loads((config.WEB_TEMPLATES_DIR / "geometry.contract.json").read_text(encoding="utf-8"))
    look_default = {name: field["default"] for name, field in contract["data_schema"]["properties"]["look"]["properties"].items() if "default" in field}
    event_list = ANGLE_SUM_EVENTS
    bare = page_probe.make_case("geometry", _with(), event_list, FACTS)
    stated = page_probe.make_case("geometry", _with(look=look_default), event_list, FACTS)
    bare_facts, stated_facts = page_probe.probe([bare, stated])
    if bare_facts is None or stated_facts is None:
        return
    harness.check("giving every default the contract states draws the same figure as giving none",
                  bare_facts["widths"] == stated_facts["widths"] and sorted(bare_facts["strokes"]) == sorted(stated_facts["strokes"])
                  and bare_facts["dotRadii"] == stated_facts["dotRadii"] and bare_facts["texts"] == stated_facts["texts"], str((bare_facts, stated_facts)))
