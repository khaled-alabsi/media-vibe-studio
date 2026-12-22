"""The `transform_plane` template: the four rough edges of its prototype (an eigen arrow that left its line while a matrix that
is not symmetric moved the grid, a name that hopped while the grid moved, a busy 3D picture, axis and plane slots written as
free text with a list of choices), the numbers it computes (where the basis arrows land, determinants, eigenvalues), the
refusals it makes by name, a tall frame a phone can read, and every setting a teacher can give it, each checked on the drawn
page.

Each case opens the page in a browser through `support/page_probe.py`, builds the scene a teacher's form would save, and
reads what the page drew. Set `D2V_PAGES_UNDER_TEST` to a folder with the layout of `renderer_web/templates` to run the
cases against the prototype's page, to see each defect case fail first."""

import json
import subprocess
import tempfile
from pathlib import Path

from support import harness
from support import page_probe

import config
from models.validation_report import ValidationReport
from schemas.visual_spec import VisualSpec
from services import timeline_compile_service, web_template_contract_service

event_timing = page_probe.event_timing

FIXTURE_DIR = config.PLAYBOOK_ROOT / "tests" / "fixtures" / "transform_plane_scenes"
CONTRACT_PATH = config.WEB_TEMPLATES_DIR / "transform_plane.contract.json"
FPS = 30
MAX_ON_LINE_ERROR_PX = 2.0                                    # an eigen arrow's tip is at most this far from its line, in the 1920 x 1080 frame
MAX_TAG_MOVE_PER_FRAME_PX = 60.0                              # a name's centre moves by at most this in one frame of 30 a second
MAX_FLOOR_LINES_3D = 10                                       # the 3D floor patch has at most this many grid lines in all (5 each way)
BACK_EDGE_COUNT = 3                                           # the edges of a cube that lie behind it
MAX_BACK_EDGE_OPACITY = 0.4                                   # and are drawn at most this strong
MIN_TALL_TEXT_PX = config.settings.render.min_text_px         # a word of the tall frame is at least this high, in pixels
MOVE_START_S = 3.0                                            # the probe's second animation starts here
MOVE_SECONDS = 2.0
MIXED_MATRIX = [2, 1, 0, 1]                                   # [[2, 1], [0, 1]], row by row: not symmetric, eigenvalues 2 (along x) and 1 (along y = -x)
SYMMETRIC_MATRIX = [1.75, 1.25, 1.25, 1.75]                   # eigenvalues 3 and 0.5
FLIP_MATRIX = [1, 2, 2, -2]                                   # eigenvalues 2 and -3

FAN = {"id": "fan", "kind": "fan", "count": 15, "radius": 1}
QUIET_LOOK = {"grid_colour": "muted", "show_faint_grid": False}
EIGEN_LINE_DATA = {"dimension": "2d", "range": 4, "shapes": [FAN], "look": QUIET_LOOK}
EIGEN_LINE_EVENTS = [(1, {"action": "show", "targets": ["fan"]}), (1, {"action": "eigen", "targets": ["next"]}),
                     (2, {"action": "matrix", "targets": MIXED_MATRIX, "seconds": MOVE_SECONDS})]

# Prelude of every script: every word standing on the page, and the layers the page draws into (the grid's layer, then the
# layer of ghosts, determinant, shapes, eigenvector lines and arrows).
PRELUDE = """
const words = () => D2V.measureLayout().texts;
const svgs = document.querySelectorAll('#stage > svg');
const gridLayer = svgs[0].querySelector('g[clip-path]').children;
const drawLayer = svgs[1].querySelector('g[clip-path]').children;
const [faintGrid, faintAxes, movingGrid, movingAxes] = gridLayer;
const [ghostLayer, determinantLayer, shapeLayer, eigenLayer, arrowLayer] = drawLayer;
const strength = (element) => Number(element.getAttribute('opacity') ?? 1);
const isDrawn = (path) => strength(path) > 0.05 && (path.getAttribute('d') || '').length > 0;
const segments = (path) => ((path.getAttribute('d') || '').match(/M/g) || []).length;
const numbersOf = (text) => (text.match(/-?[0-9.]+/g) || []).map(Number);
"""

# The facts a setting changes, read from the drawn page.
FACTS = PRELUDE + """
const cellList = [...document.querySelectorAll('.tp-cell')];
const cellColour = (row, column) => { const cell = document.querySelector(`.tp-block:last-child .tp-cell:nth-child(${row * 2 + column + 1})`); return cell ? getComputedStyle(cell).color : null; };
const shown = (element) => (element ? Number(getComputedStyle(element).opacity) : 0);
const panel = document.querySelector('.tp-panel');
const equation = document.querySelector('.tp-eq');
const strokes = (layer) => [...layer.querySelectorAll('path')].filter(isDrawn).map((path) => path.getAttribute('stroke'));
const state = window.TP.state();
return {
  gridStroke: movingGrid.getAttribute('stroke'), gridLines: segments(movingGrid),
  faintStroke: faintGrid.getAttribute('stroke'), faintOpacity: strength(faintGrid), axisStroke: movingAxes.getAttribute('stroke'),
  firstArrow: arrowLayer.children[0].getAttribute('stroke'), secondArrow: arrowLayer.children[3].getAttribute('stroke'),   // an arrow is a shaft, a head and a grip
  arrowWidth: Number(arrowLayer.children[0].getAttribute('stroke-width')), arrowOpacity: strength(arrowLayer.children[0]),
  shapeStrokes: strokes(shapeLayer), eigenStrokes: strokes(eigenLayer), ghostOpacity: Math.max(0, ...[...ghostLayer.querySelectorAll('path')].map(strength)),
  determinantShown: determinantLayer.children.length > 0,
  cellText: cellList.map((cell) => cell.textContent), firstColumnColour: cellColour(0, 0), secondColumnColour: cellColour(0, 1),
  matrixShown: Math.max(0, ...[...document.querySelectorAll('.tp-block')].map(shown)),
  numberCount: [...document.querySelectorAll('.tp-num')].filter((element) => Number(element.style.opacity) > 0.05).length,
  nameShown: Math.max(0, ...[...document.querySelectorAll('.tp-tag')].filter((element) => element.textContent === '\\u00ee').map((element) => Number(element.style.opacity))),
  equationText: equation ? equation.textContent : '', equationColour: equation ? getComputedStyle(equation).color : null,
  titleText: document.querySelector('.tp-title').textContent, panelLeft: panel.style.display === 'none' ? null : parseFloat(panel.style.left),
  panelHidden: panel.style.display === 'none', cellFont: Math.max(...cellList.map((cell) => parseFloat(getComputedStyle(cell).fontSize))),
  scale: state.scale, origin: state.origin, matrix: state.matrix, axes: movingAxes.getAttribute('d'),
};
"""

RICH_DATA = {"dimension": "2d", "range": 4, "shapes": [{"id": "f", "kind": "polygon", "preset": "f", "at": [0.4, 0.2]},
                                                     {"id": "u", "kind": "vector", "to": [1, 1]}]}
RICH_EVENTS = [(1, {"action": "show", "targets": ["f", "u"]}),
               (2, {"action": "matrix", "targets": SYMMETRIC_MATRIX, "seconds": 1.0}), (2, {"action": "determinant"}),
               (3, {"action": "eigen"}), (3, {"action": "eigenvalues"}), (3, {"action": "equation"})]
SPACE_DATA = {"dimension": "3d", "range": 2.6, "shapes": [{"id": "cube", "kind": "cube"}]}
SPACE_EVENTS = [(1, {"action": "show", "targets": ["cube"]}), (2, {"action": "stretch", "targets": ["x", 2], "seconds": 1.0}),
                (3, {"action": "determinant"})]


def _fixture_scene(name: str) -> tuple[dict, list[tuple[int, dict]]]:
    """Give me an example scene's data and its events, the animations spread over the probe's three."""

    scene = json.loads((FIXTURE_DIR / f"{name}.json").read_text(encoding="utf-8"))
    animation_count = len(scene["animations"])
    event_list = [(min(3, (event["animation"] - 1) * 3 // animation_count + 1), {key: value for key, value in event.items() if key != "animation"})
                  for event in scene["events"]]

    return scene["data"], event_list


def _long_case(name: str, script: str) -> dict:
    """Give me one case for the example scene `name`, played at its own pace: each animation as long as the example says, not
    squeezed into the probe's three animations of three seconds."""

    scene = json.loads((FIXTURE_DIR / f"{name}.json").read_text(encoding="utf-8"))
    animation_list, start = [], 0.0
    for number, length in enumerate(scene["animations"], 1):
        animation_list.append({"index": number, "start": start, "end": start + length})
        start += length
    spec = {"template": "transform_plane", "header": "Round 19", "web_data": scene["data"],
            "animations": [{"animation": animation["index"], "events": [{key: value for key, value in event.items() if key != "animation"}
                                                         for event in scene["events"] if event["animation"] == animation["index"]]} for animation in animation_list
                      if any(event["animation"] == animation["index"] for event in scene["events"])]}
    timeline, report = timeline_compile_service.compile_timeline(
        VisualSpec.model_validate(spec), {"slug": "s01-round19", "duration": start + 0.6, "animations": animation_list}, page_probe.WIDE, 15)
    harness.check(f"the example {name} compiles", report.ok, str([finding.as_dict() for finding in report.findings]))
    case = page_probe.make_case("transform_plane", *_fixture_scene(name), script, 0.3)   # the style and the page; the timeline is replaced below
    case["timeline"] = event_timing.place_event_starts(timeline=timeline) if timeline else timeline
    case["expression"] = f"async () => {{{PRELUDE + script.replace('@END@', str(round(start, 2)))}}}"

    return case


def _probe_one(data: dict,
               event_list: list[tuple[int, dict]],
               script: str,
               resolution: tuple[int, int] = page_probe.WIDE,
               time: float = page_probe.LATE) -> object:
    """Give me what `script` read from the page of the scene (data and events) at `time`."""

    return page_probe.probe([page_probe.make_case("transform_plane", data, event_list, PRELUDE + script, time, resolution)])[0]


def _refusal_of(data: dict,
                event_list: list[tuple[int, dict]]) -> str | None:
    """Give me the words the page refuses the scene with, or None when it builds it."""

    case = page_probe.make_case("transform_plane", data, event_list, "return true;", page_probe.LATE)
    with tempfile.TemporaryDirectory() as folder:
        jobs_path = Path(folder) / "jobs.json"
        output_path = Path(folder) / "results.json"
        jobs_path.write_text(json.dumps([case]), encoding="utf-8")
        run = subprocess.run(["node", str(page_probe.PROBE), "--jobs", str(jobs_path), "--output", str(output_path)],
                             capture_output=True, text=True, timeout=300, cwd=str(config.PLAYBOOK_ROOT), check=False)
        harness.check("the page probe runs", run.returncode == 0, run.stderr[-600:])
        result = json.loads(output_path.read_text(encoding="utf-8"))[0] if run.returncode == 0 else {}

    return result.get("error")


def _is_close(have: object, want: object) -> bool:
    """Is the number or the nested list of numbers `have` the same as `want`, to a millionth?"""

    if isinstance(want, list):
        return isinstance(have, list) and len(have) == len(want) and all(_is_close(one, other) for one, other in zip(have, want))

    return abs(have - want) < 1e-6


def _with(base: dict = RICH_DATA, look: dict | None = None, **change: object) -> dict:
    """Give me `base` with the settings of `change` and the look's `look` added."""

    return {**base, **change, **({"look": look} if look else {})}


def test_the_eight_example_scenes_and_the_contracts_example_pass_the_contract():
    contract_example = json.loads(CONTRACT_PATH.read_text(encoding="utf-8"))["example"]
    scene_list = [(path.stem, json.loads(path.read_text(encoding="utf-8"))) for path in sorted(FIXTURE_DIR.glob("*.json"))]
    scene_list.append(("the contract's example", {"data": contract_example["data"], "events": contract_example["events"]}))
    harness.check("the folder holds the eight example scenes", len(scene_list) == 9, str([name for name, _ in scene_list]))
    for name, scene in scene_list:
        report = ValidationReport(subject="transform_plane")
        web_template_contract_service.check_scene("transform_plane", scene["data"], scene["events"], report)
        harness.check(f"{name} passes the transform_plane contract", report.ok, str([finding.as_dict() for finding in report.findings]))


def test_an_action_the_tool_lacks_and_data_of_the_wrong_shape_are_refused_by_the_contract():
    report = ValidationReport(subject="transform_plane")
    web_template_contract_service.check_scene("transform_plane", RICH_DATA, [{"animation": 1, "action": "spin", "targets": ["f"]}], report)
    harness.check("an action the tool lacks is a finding", not report.ok, "no finding")
    report = ValidationReport(subject="transform_plane")
    web_template_contract_service.check_scene("transform_plane", {"dimension": "4d"}, [], report)
    harness.check("a dimension the tool lacks is a finding", not report.ok, "no finding")
    report = ValidationReport(subject="transform_plane")
    web_template_contract_service.check_scene("transform_plane", {"shapes": [{"id": "a", "kind": "polygon"}, {"id": "a", "kind": "circle"}]}, [], report)
    harness.check("two shapes with one id are a finding", "DUPLICATE_ID" in harness.codes(report), str(harness.codes(report)))


def test_the_page_refuses_what_it_cannot_draw_by_name():
    plane = {"dimension": "2d", "shapes": [FAN]}
    refusal_list = [
        ("a part the picture lacks", plane, [(1, {"action": "show", "targets": ["sky"]})], "show and hide know"),
        ("an axis the plane lacks", plane, [(1, {"action": "stretch", "targets": ["z", 2]})], "stretch along"),
        ("eigenvectors in space", {"dimension": "3d"}, [(1, {"action": "eigen"})], "eigen works in a 2D scene only"),
        ("the camera of a plane", plane, [(1, {"action": "camera", "targets": [10, 20]})], "camera works in a 3D scene only"),
        ("a matrix of the wrong size", plane, [(1, {"action": "matrix", "targets": [1, 0, 0, 0, 1, 0, 0, 0, 1]})], "matrix needs 4 numbers"),
        ("an undo with nothing to undo", plane, [(1, {"action": "undo"})], "nothing to undo"),
        ("an undo of a flat step", plane, [(1, {"action": "project", "targets": ["x"]}), (2, {"action": "undo"})], "has no inverse"),
        ("a shape of the wrong dimension", {"dimension": "2d", "shapes": [{"id": "c", "kind": "cube"}]}, [(1, {"action": "show", "targets": ["c"]})], "a 2D scene has"),
    ]
    for name, data, event_list, words in refusal_list:
        refusal = _refusal_of(data, event_list)
        harness.check(f"{name} is refused naming it", refusal is not None and words in refusal, str(refusal))
    harness.check("a scene the page can draw is not refused", _refusal_of(plane, [(1, {"action": "show", "targets": ["fan"]})]) is None, "refused")


def test_the_basis_arrows_land_on_the_columns_and_the_determinant_is_the_product_of_the_steps():
    script = "const state = window.TP.state(); return {tips: state.tips, det: state.det, matrix: state.matrix};"
    turn = _probe_one({"dimension": "2d"}, [(1, {"action": "rotate", "targets": [90], "seconds": 1.0})], script)
    harness.check("a turn of 90 degrees sends î to (0, 1) and ĵ to (-1, 0)", _is_close(turn["tips"], [[0, 1], [-1, 0]]), str(turn))
    steps = [(1, {"action": "stretch", "targets": ["x", 2], "seconds": 1.0}), (2, {"action": "squeeze", "targets": ["y", 0.5], "seconds": 1.0}),
             (3, {"action": "flip", "targets": ["y"], "seconds": 1.0})]
    product = _probe_one({"dimension": "2d"}, steps, script)
    harness.check("a stretch of x by 2, a squeeze of y by 0.5 and a flip over the y axis have the determinant -1", abs(product["det"] + 1) < 1e-6, str(product))
    harness.check("the steps multiply, the later step first: the matrix reads -2 0 / 0 0.5", _is_close(product["matrix"], [[-2, 0], [0, 0.5]]), str(product))
    shear = _probe_one({"dimension": "2d"}, [(1, {"action": "shear", "targets": ["x", 1], "seconds": 1.0})], script)
    harness.check("a shear of x by 1 sends ĵ to (1, 1) and keeps the area", _is_close(shear["tips"][1], [1, 1]) and abs(shear["det"] - 1) < 1e-6, str(shear))
    flat = _probe_one({"dimension": "2d"}, [(1, {"action": "project", "targets": ["diagonal"], "seconds": 1.0})], script)
    harness.check("a projection onto y = x has the matrix 0.5 0.5 / 0.5 0.5 and determinant 0",
                  abs(flat["matrix"][0][1] - 0.5) < 1e-6 and abs(flat["det"]) < 1e-6, str(flat))
    inverse = _probe_one({"dimension": "2d"}, [(1, {"action": "stretch", "targets": ["x", 2], "seconds": 1.0}), (2, {"action": "undo", "seconds": 1.0})], script)
    harness.check("an undo of a stretch brings back the identity", _is_close(inverse["matrix"], [[1, 0], [0, 1]]), str(inverse))


def test_the_eigenvalues_written_at_the_arrows_are_the_matrixs_own():
    script = "const eigen = window.TP.state().eigen; return eigen.map((item) => [item.name, item.lambda, item.factor]);"
    event_list = [(1, {"action": "show", "targets": ["fan"]}), (2, {"action": "matrix", "targets": SYMMETRIC_MATRIX, "seconds": 1.0}),
                  (3, {"action": "eigen"}), (3, {"action": "eigenvalues"})]
    symmetric = _probe_one(EIGEN_LINE_DATA, event_list, script)
    harness.check("the matrix 1.75 1.25 / 1.25 1.75 has the factors 3 and 0.5", [round(item[2], 3) for item in symmetric] == [3.0, 0.5], str(symmetric))
    event_list[1] = (2, {"action": "matrix", "targets": FLIP_MATRIX, "seconds": 1.0})
    flipped = _probe_one(EIGEN_LINE_DATA, event_list, script)
    harness.check("the matrix 1 2 / 2 -2 has the factors -3 and 2 (an arrow that flips over the origin)", [round(item[2], 3) for item in flipped] == [-3.0, 2.0], str(flipped))
    turned = _probe_one(EIGEN_LINE_DATA, [(1, {"action": "rotate", "targets": [90], "seconds": 1.0}), (3, {"action": "eigen"})],
                        "return {eigen: window.TP.state().eigen.length, note: document.querySelector('.tp-note').textContent};")
    harness.check("a turn of 90 degrees has no eigenvector and the picture says so", turned["eigen"] == 0 and "no arrow stays on its line" in turned["note"], str(turned))


def test_an_eigen_arrow_stays_on_its_line_while_a_matrix_that_is_not_symmetric_moves_the_grid_defect():
    # Defect: with the matrix 2 1 / 0 1, lit with `eigen next` before it moved, the arrow on each eigen line left its line
    # while the grid turned and stretched, and came back only at the end. Fix: the arrow's length runs along its line from
    # what it was to the eigenvalue as the step moves, so its tip is on the line in every frame.
    script = ("const spans = [];"
              f"for (let time = {MOVE_START_S}; time <= {MOVE_START_S + MOVE_SECONDS + 0.2}; time += 1 / {FPS}) {{"
              "  D2V.seek(time);"
              "  for (let k = 0; k < 2; k += 1) {"
              "    const line = eigenLayer.children[k * 6 + 1]; const head = eigenLayer.children[k * 6 + 4];"
              "    if (strength(head) < 0.5 || !isDrawn(line) || !isDrawn(head)) { continue; }"
              "    const [a, b] = numbersOf(line.getAttribute('d')).reduce((pair, value, index) => { pair[index < 2 ? 0 : 1].push(value); return pair; }, [[], []]);"
              "    const [tipX, tipY] = numbersOf(head.getAttribute('d')).slice(0, 2);"
              "    const length = Math.hypot(b[0] - a[0], b[1] - a[1]);"
              "    const away = Math.abs((b[0] - a[0]) * (a[1] - tipY) - (a[0] - tipX) * (b[1] - a[1])) / length;"
              "    spans.push(away);"
              "  }"
              "}"
              "return {frames: spans.length, worst: Math.max(0, ...spans)};")
    value = _probe_one(EIGEN_LINE_DATA, EIGEN_LINE_EVENTS, script, time=MOVE_START_S) or {"frames": 0, "worst": float("inf")}   # a page that draws no eigen arrows
    harness.check("both eigen arrows are drawn in the frames of the move", value["frames"] >= 100, str(value))
    harness.check(f"the tip of an eigen arrow is at most {MAX_ON_LINE_ERROR_PX:.0f} px from its line in every frame of the move",
                  value["worst"] <= MAX_ON_LINE_ERROR_PX, str(value))
    ended = _probe_one(EIGEN_LINE_DATA, EIGEN_LINE_EVENTS, "return window.TP.state().eigen.map((item) => [item.lambda, item.factor, item.share]);") or []
    harness.check("when the move ends the arrows have grown to the eigenvalues 2 and 1", [[round(item[0], 3), round(item[1], 3), round(item[2], 3)] for item in ended]
                  == [[2.0, 2.0, 1.0], [1.0, 1.0, 1.0]], str(ended))


def test_a_name_never_hops_while_the_grid_moves_defect():
    # Defect: while the grid stretched, the words "area 1.99" and the label of a shape jumped 100 to 200 px in a tenth of a
    # second, because each frame chose its place again. Fix: a name keeps the place it had while that place is free, and
    # when it must change, it slides the rest of the way. A name that is gone for a frame (the arrow it names has no length
    # while it turns through the origin) and comes back on the other side did not hop: it is measured from its return.
    script = ("const last = new Map(); let worst = 0; let worstId = '';"
              "for (let time = 0.3; time <= @END@; time += 1 / 30) {"
              "  D2V.seek(time);"
              "  const present = new Set(words().map((word) => word.id));"
              "  for (const id of [...last.keys()]) { if (!present.has(id)) { last.delete(id); } }"
              "  for (const word of words()) {"
              "    if (!/^(shape|plane|basis|eigen|axis):/.test(word.id)) { continue; }"
              "    const centre = [(word.box[0] + word.box[2]) / 2, (word.box[1] + word.box[3]) / 2];"
              "    const before = last.get(word.id);"
              "    if (before) { const step = Math.hypot(centre[0] - before[0], centre[1] - before[1]); if (step > worst) { worst = step; worstId = word.id; } }"
              "    last.set(word.id, centre);"
              "  }"
              "}"
              "return {worst, worstId};")
    name_list = ["stretch-squeeze", "shear-rotate-flip", "eigenvectors", "eigen-flip-rotate"]
    case_list = [_long_case(name, script) for name in name_list]
    for name, value in zip(name_list, page_probe.probe(case_list)):
        if value is not None:
            harness.check(f"{name}: no name moves more than {MAX_TAG_MOVE_PER_FRAME_PX:.0f} px in one frame", value["worst"] <= MAX_TAG_MOVE_PER_FRAME_PX, str(value))


def test_the_space_picture_has_a_small_floor_and_faint_back_edges_defect():
    # Defect: the 3D picture drew a floor of 14 grid lines that ran out of the picture and a cube whose twelve edges all had
    # the same strength, so front and back could not be told apart. Fix: the floor is a patch of 2 units each way (at most
    # 10 lines) and the three edges behind the cube are faint.
    script = ("const edges = [...shapeLayer.querySelectorAll('path')].filter(isDrawn).map((path) => [segments(path), strength(path)]);"
              "return {floorLines: segments(movingGrid), edges};")
    value = _probe_one(SPACE_DATA, SPACE_EVENTS, script)
    harness.check(f"the floor has at most {MAX_FLOOR_LINES_3D} grid lines", 0 < value["floorLines"] <= MAX_FLOOR_LINES_3D, str(value))
    back = [edge for edge in value["edges"] if edge[0] == BACK_EDGE_COUNT]
    front = [edge for edge in value["edges"] if edge[0] == 12 - BACK_EDGE_COUNT]
    harness.check(f"{BACK_EDGE_COUNT} edges of the cube are drawn faint, at most {MAX_BACK_EDGE_OPACITY} strong",
                  len(back) == 1 and back[0][1] <= MAX_BACK_EDGE_OPACITY, str(value["edges"]))
    harness.check(f"the other {12 - BACK_EDGE_COUNT} edges are drawn at full strength", len(front) == 1 and front[0][1] >= 0.9, str(value["edges"]))


def test_the_axis_and_plane_choices_are_fixed_words_not_free_text_defect():
    # Defect: the axis of a stretch and the mirror of a flip were `text` places with a list of choices written in them, a
    # shape no other tool uses, so the studio offered a text box. Fix: each is a place of fixed `names`, shown only for the
    # dimension it belongs to, so the studio offers a choice.
    contract = json.loads(CONTRACT_PATH.read_text(encoding="utf-8"))
    slot_list = [(name, slot) for name, action in contract["actions"].items() for slot in action.get("target_slots", [])]
    harness.check("the contract has places for the axis, the mirror and the shear", len(slot_list) >= 15, str(len(slot_list)))
    free = [(name, slot["title"]) for name, slot in slot_list if "choices" in slot]
    harness.check("no place carries a list of choices inside a text", free == [], str(free))
    words = {(name, slot["title"]): slot["names"] for name, slot in slot_list if "names" in slot}
    harness.check("a stretch, a squeeze, a shear, a rotation, a flip and a projection each offer their words",
                  {name for name, _ in words} == {"stretch", "squeeze", "shear", "rotate", "flip", "project"}, str(sorted(words)))
    harness.check("each place of words is shown for one dimension only", all("shown_for" in slot for _, slot in slot_list if "names" in slot), "a place has no shown_for")


def test_every_word_the_contract_offers_is_one_the_page_accepts():
    contract = json.loads(CONTRACT_PATH.read_text(encoding="utf-8"))
    case_list = []
    for action_name, action in contract["actions"].items():
        for slot in action.get("target_slots", []):
            if "names" not in slot:
                continue
            dimension = slot["shown_for"]["dimension"][0]
            for word in slot["names"]:
                targets = [word, 90] if action_name == "rotate" else [word] if action_name in ("flip", "project") else [word, 2]
                case_list.append(page_probe.make_case("transform_plane", {"dimension": dimension}, [(1, {"action": action_name, "targets": targets, "seconds": 0.5})], "return true;"))
    harness.check("the contract offers at least 30 words in all", len(case_list) >= 30, str(len(case_list)))
    result_list = page_probe.probe(case_list)
    harness.check("the page draws a scene with each word the contract offers", all(result is True for result in result_list), str(result_list))


LOOK_DEFAULTS = {
    "grid_colour": "primary", "faint_grid_colour": "muted", "axis_colour": "text", "i_colour": "success", "j_colour": "warning",
    "k_colour": "danger", "shape_colour": "secondary", "vector_colour": "danger", "highlight_colour": "accent",
    "line_width": 6.5, "decimals": 2, "show_matrix": True, "show_faint_grid": True, "show_numbers": True, "show_basis": True,
    "show_labels": True, "show_ghost": True, "show_determinant": False, "colour_columns": True, "matrix_position": "right",
}


def test_a_scene_with_no_setting_draws_with_the_defaults_the_contract_states():
    contract = json.loads(CONTRACT_PATH.read_text(encoding="utf-8"))
    look_default = LOOK_DEFAULTS
    look_field_list = contract["data_schema"]["properties"]["look"]["properties"]
    for name in ("dimension", "range", "centre", "grid_step", "speed", "text_size", "matrix_name"):
        harness.check(f"{name} says what it is when left out", "left out" in contract["data_schema"]["properties"][name].get("description", "").lower(), name)
    harness.check("every colour and switch of the look says what it is when left out, except the determinant",
                  all("left out" in field.get("description", "") or "on unless" in field.get("description", "")
                      for name, field in look_field_list.items() if name in look_default and name != "show_determinant"),
                  str([name for name, field in look_field_list.items() if name in look_default and not field.get("description")]))
    bare = page_probe.make_case("transform_plane", RICH_DATA, RICH_EVENTS, FACTS)
    stated = page_probe.make_case("transform_plane", _with(look=look_default), RICH_EVENTS, FACTS)
    bare_facts, stated_facts = page_probe.probe([bare, stated])
    if bare_facts is None or stated_facts is None:
        return
    harness.check("giving every default the contract states draws the same picture as giving none", bare_facts == stated_facts,
                  str([key for key in bare_facts if bare_facts[key] != stated_facts[key]]))


def test_every_setting_a_teacher_gives_changes_the_drawn_picture():
    variant_list = [
        ("plain", _with()),
        ("grid colour", _with(look={"grid_colour": "#ff0000"})),
        ("faint grid colour", _with(look={"faint_grid_colour": "#00ffff"})),
        ("axis colour", _with(look={"axis_colour": "#ff00ff"})),
        ("first colour", _with(look={"i_colour": "#112233"})),
        ("second colour", _with(look={"j_colour": "#445566"})),
        ("shape colour", _with(look={"shape_colour": "#778899"})),
        ("arrow colour", _with(look={"vector_colour": "#aabbcc"})),
        ("highlight colour", _with(look={"highlight_colour": "#ddeeff"})),
        ("eigen colours", _with(look={"eigen_colours": ["#123456", "#654321"]})),
        ("thick arrows", _with(look={"line_width": 13})),
        ("no decimals", _with(look={"decimals": 0})),
        ("no matrix", _with(look={"show_matrix": False})),
        ("no faint grid", _with(look={"show_faint_grid": False})),
        ("no numbers", _with(look={"show_numbers": False})),
        ("no basis arrows", _with(look={"show_basis": False})),
        ("no names", _with(look={"show_labels": False})),
        ("no ghost", _with(look={"show_ghost": False})),
        ("plain columns", _with(look={"colour_columns": False})),
        ("matrix left", _with(look={"matrix_position": "left"})),
        ("no matrix place", _with(look={"matrix_position": "none"})),
        ("number step 2", _with(look={"number_step": 2})),
        ("large text", _with(text_size="large")),
        ("fine grid", _with(grid_step=0.5)),
        ("small range", _with(range=2)),
        ("moved centre", _with(centre=[1, 1])),
        ("another letter", _with(matrix_name="M")),
        ("start matrix", _with(start_matrix=[[2, 0], [0, 2]])),
    ]
    case_list = [page_probe.make_case("transform_plane", data, RICH_EVENTS, FACTS) for _, data in variant_list]
    fact_list = dict(zip([name for name, _ in variant_list], page_probe.probe(case_list)))
    if any(fact is None for fact in fact_list.values()):
        return
    plain = fact_list["plain"]
    check = harness.check
    check("a grid colour is drawn", fact_list["grid colour"]["gridStroke"] == "#ff0000" != plain["gridStroke"], str(fact_list["grid colour"]["gridStroke"]))
    check("a faint grid colour is drawn", fact_list["faint grid colour"]["faintStroke"] == "#00ffff", str(fact_list["faint grid colour"]["faintStroke"]))
    check("an axis colour is drawn", fact_list["axis colour"]["axisStroke"] == "#ff00ff", str(fact_list["axis colour"]["axisStroke"]))
    check("the first arrow takes its colour", fact_list["first colour"]["firstArrow"] == "#112233", str(fact_list["first colour"]["firstArrow"]))
    check("the first column of the matrix takes the colour of the first arrow", fact_list["first colour"]["firstColumnColour"] == page_probe.rgb("#112233"),
          str(fact_list["first colour"]["firstColumnColour"]))
    check("the second arrow takes its colour", fact_list["second colour"]["secondArrow"] == "#445566", str(fact_list["second colour"]["secondArrow"]))
    check("a shape colour is drawn", "#778899" in fact_list["shape colour"]["shapeStrokes"], str(fact_list["shape colour"]["shapeStrokes"]))
    check("an arrow colour is drawn", "#aabbcc" in fact_list["arrow colour"]["shapeStrokes"], str(fact_list["arrow colour"]["shapeStrokes"]))
    check("a highlight colour writes the equation", fact_list["highlight colour"]["equationColour"] == page_probe.rgb("#ddeeff"), str(fact_list["highlight colour"]["equationColour"]))
    check("the eigenvector lines take their colours", {"#123456", "#654321"} <= set(fact_list["eigen colours"]["eigenStrokes"]), str(fact_list["eigen colours"]["eigenStrokes"]))
    check("thick arrows are drawn thicker", fact_list["thick arrows"]["arrowWidth"] > plain["arrowWidth"], str((fact_list["thick arrows"]["arrowWidth"], plain["arrowWidth"])))
    check("whole numbers write the matrix without decimals, and the plain matrix has them",
          any("." in text for text in plain["cellText"]) and all("." not in text for text in fact_list["no decimals"]["cellText"]),
          str((plain["cellText"], fact_list["no decimals"]["cellText"])))
    check("the matrix is written, and left out when the teacher turns it off", plain["matrixShown"] > 0.9 and fact_list["no matrix"]["matrixShown"] < 0.05,
          str((plain["matrixShown"], fact_list["no matrix"]["matrixShown"])))
    check("the faint grid is drawn, and left out when the teacher turns it off", plain["faintOpacity"] > 0.3 and fact_list["no faint grid"]["faintOpacity"] < 0.05,
          str((plain["faintOpacity"], fact_list["no faint grid"]["faintOpacity"])))
    check("the numbers on the axes are written, and left out when the teacher turns them off", plain["numberCount"] > 5 and fact_list["no numbers"]["numberCount"] == 0,
          str((plain["numberCount"], fact_list["no numbers"]["numberCount"])))
    check("the basis arrows are drawn, and left out when the teacher turns them off", plain["arrowOpacity"] > 0.9 and fact_list["no basis arrows"]["arrowOpacity"] < 0.05,
          str((plain["arrowOpacity"], fact_list["no basis arrows"]["arrowOpacity"])))
    check("the names î and ĵ are written, and left out when the teacher turns them off", plain["nameShown"] > 0.9 and fact_list["no names"]["nameShown"] < 0.05,
          str((plain["nameShown"], fact_list["no names"]["nameShown"])))
    check("the faint copy of a shape is drawn, and left out when the teacher turns it off", plain["ghostOpacity"] > 0.2 and fact_list["no ghost"]["ghostOpacity"] < 0.05,
          str((plain["ghostOpacity"], fact_list["no ghost"]["ghostOpacity"])))
    check("plain columns are written in the text colour", fact_list["plain columns"]["firstColumnColour"] == fact_list["plain columns"]["secondColumnColour"],
          str((fact_list["plain columns"]["firstColumnColour"], fact_list["plain columns"]["secondColumnColour"])))
    check("the matrix stands left of the plane, and nowhere when the teacher says none",
          fact_list["matrix left"]["panelLeft"] < plain["panelLeft"] and fact_list["no matrix place"]["panelHidden"] and not plain["panelHidden"],
          str((fact_list["matrix left"]["panelLeft"], plain["panelLeft"], fact_list["no matrix place"]["panelHidden"])))
    check("a number step of 2 writes fewer numbers", fact_list["number step 2"]["numberCount"] < plain["numberCount"], str((fact_list["number step 2"]["numberCount"], plain["numberCount"])))
    check("large text writes larger entries", fact_list["large text"]["cellFont"] > plain["cellFont"] * 1.05, str((fact_list["large text"]["cellFont"], plain["cellFont"])))
    check("a finer grid draws more lines", fact_list["fine grid"]["gridLines"] > plain["gridLines"], str((fact_list["fine grid"]["gridLines"], plain["gridLines"])))
    check("a smaller range draws the plane larger", fact_list["small range"]["scale"] > plain["scale"] * 1.5, str((fact_list["small range"]["scale"], plain["scale"])))
    check("a moved centre moves the origin", fact_list["moved centre"]["origin"] != plain["origin"], str(fact_list["moved centre"]["origin"]))
    check("the matrix's letter is written in the equation", fact_list["another letter"]["equationText"].startswith("M ") and plain["equationText"].startswith("A "),
          str((fact_list["another letter"]["equationText"], plain["equationText"])))
    check("a start matrix is the matrix the grid starts from",
          fact_list["start matrix"]["matrix"] != plain["matrix"], str((fact_list["start matrix"]["matrix"], plain["matrix"])))


def test_a_title_and_a_start_matrix_stand_before_the_first_step():
    script = "const state = window.TP.state(); return {title: document.querySelector('.tp-title').textContent, matrix: state.matrix};"
    value = _probe_one({"dimension": "2d", "panel_title": "The unmoved plane", "start_matrix": [[2, 0], [0, 2]]},
                       [(1, {"action": "show", "targets": ["grid"]}), (2, {"action": "rotate", "targets": [90]})], script, time=0.1)
    harness.check("the title stands over the matrix before the first step", value["title"] == "The unmoved plane", str(value))
    harness.check("the grid starts from the matrix the scene gives", value["matrix"] == [[2, 0], [0, 2]], str(value))


def test_the_speed_of_a_scene_changes_how_far_a_step_has_gone():
    script = "const state = window.TP.state(); return Math.atan2(state.matrix[1][0], state.matrix[0][0]) * 180 / Math.PI;"
    event_list = [(1, {"action": "show", "targets": ["grid"]}), (2, {"action": "rotate", "targets": [90]})]
    slow, fast = (_probe_one({"dimension": "2d", "speed": speed}, event_list, script, time=MOVE_START_S + 1.2) for speed in (1, 3))
    harness.check("at three times the speed a turn of 90 degrees is further on after the same seconds", fast > slow + 5, str((slow, fast)))


def test_the_space_settings_the_camera_and_the_floor_change_the_picture():
    script = PRELUDE + "const state = window.TP.state(); return {matrix: state.matrix, axes: movingAxes.getAttribute('d'), floor: movingGrid.getAttribute('d')};"
    variant_list = [("turning", SPACE_DATA), ("still", {**SPACE_DATA, "camera": {"speed": 0}}), ("another view", {**SPACE_DATA, "camera": {"yaw": 30, "elevation": 60, "speed": 0}})]
    case_list = [page_probe.make_case("transform_plane", data, SPACE_EVENTS, script) for _, data in variant_list]
    turning, still, other = page_probe.probe(case_list)
    if turning is None:
        return
    harness.check("a space scene's matrix has 3 rows", len(turning["matrix"]) == 3 and len(turning["matrix"][0]) == 3, str(turning["matrix"]))
    harness.check("a camera with no turn draws another picture than a turning one", turning["axes"] != still["axes"], "the axes are the same")
    harness.check("another yaw and height draw another picture", other["axes"] != still["axes"], "the axes are the same")
    camera_events = SPACE_EVENTS + [(3, {"action": "camera", "targets": [10, 50], "seconds": 1.0})]
    moved = _probe_one({**SPACE_DATA, "camera": {"speed": 0}}, camera_events, "return movingAxes.getAttribute('d');")
    harness.check("the camera action glides to a new view", moved != still["axes"], "the axes are the same")


def test_every_example_scene_fits_a_tall_frame_with_words_a_phone_reads():
    script = ("const layout = D2V.measureLayout(); const found = [];"
              "for (const word of layout.texts) {"
              "  if (word.box[0] < 0 || word.box[2] > layout.frame.width || word.box[1] < 0 || word.box[3] > layout.frame.height) { found.push(['outside', word.id, word.text]); }"
              "  if (word.screenLineHeightPx / 1.2 < MIN_TALL) { found.push(['small', word.id, word.text, word.screenLineHeightPx / 1.2]); }"
              "}"
              "for (let first = 0; first < layout.texts.length; first += 1) { for (let second = first + 1; second < layout.texts.length; second += 1) {"
              "  const [a, b] = [layout.texts[first].box, layout.texts[second].box];"
              "  if (Math.min(a[2], b[2]) - Math.max(a[0], b[0]) > 1 && Math.min(a[3], b[3]) - Math.max(a[1], b[1]) > 1) { found.push(['overlap', layout.texts[first].id, layout.texts[second].id]); }"
              "} }"
              "return {found, words: layout.texts.length, plane: svgs[0].querySelector(':scope > rect').getBoundingClientRect().toJSON(), panel: document.querySelector('.tp-panel').getBoundingClientRect().toJSON()};")
    name_list = sorted(path.stem for path in FIXTURE_DIR.glob("*.json"))
    case_list = [page_probe.make_case("transform_plane", *_fixture_scene(name), PRELUDE + script.replace("MIN_TALL", str(MIN_TALL_TEXT_PX)), page_probe.LATE, page_probe.TALL)
                 for name in name_list]
    for name, value in zip(name_list, page_probe.probe(case_list)):
        if value is None:
            continue
        harness.check(f"{name}: tall words are large enough, inside the frame and apart from each other", value["found"] == [], str(value["found"]))
        harness.check(f"{name}: the plane is a square at the top of the tall frame and the matrix stands under it",
                      abs(value["plane"]["width"] - value["plane"]["height"]) < 2 and value["panel"]["top"] >= value["plane"]["bottom"] - 1, str((value["plane"], value["panel"])))
