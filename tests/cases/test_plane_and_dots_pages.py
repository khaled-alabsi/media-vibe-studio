"""The matrix that moves a grid (`transform_plane`) and the dots on two axes (`scatter`), changed on the picture: a pull holds an arrow
and never a number, the first step's matrix shows its own numbers, a note stands on its dot and is moved, and a double-click on an
empty plot puts a dot there. Set `D2V_PAGES_UNDER_TEST` to a copy of the pages as they were to see each test fail on them."""

from support import harness
from support.page_probe import TALL, WIDE, make_case, probe

FRAMES = (("wide", WIDE), ("tall", TALL))
IDENTITY = [[1, 0], [0, 1]]
PLANE = {"dimension": "2d", "range": 4, "start_matrix": IDENTITY, "shapes": [{"id": "fan", "kind": "fan", "count": 15, "radius": 1}]}
TURNED = {**PLANE, "start_matrix": [[1, 1], [0, 1]]}
MATRIX_EVENT = (2, {"action": "matrix", "targets": [2, 0, 0, 1]})
SHOW_FAN = (1, {"action": "show", "targets": ["fan"]})

PANEL_SCRIPT = """
  const read = (block) => block && getComputedStyle(block).display !== "none" && getComputedStyle(block).visibility !== "hidden"
    ? {name: block.querySelector(".tp-name").textContent, numbers: [...block.querySelectorAll(".tp-cell")].map((cell) => cell.textContent),
       fields: [...block.querySelectorAll(".tp-cell")].map((cell) => cell.getAttribute("data-field-text"))} : null;
  const [step, total] = [...document.querySelectorAll(".tp-block")].map(read);
  return {step, total, note: document.querySelector("[data-typing-note]")?.getAttribute("data-typing-note") ?? null};
"""

# a pull given as the studio gives it, from one place of the plane to another; `drawn` is where the first arrow's tip stands while it is pulled
PULL_SCRIPT = """
  const {scale, origin} = window.TP.state();
  const at = (x, y) => ({x: origin[0] + x * scale, y: origin[1] - y * scale});
  const pull = (field, from, to) => window.D2V.readDrag(field, {...to, dx: to.x - from.x, dy: to.y - from.y});
  const field = "animations.1.events.0";
  const cell = document.querySelector(`[data-field-text="${field}.targets.0"]`).getBoundingClientRect();
  const middle = {x: cell.left + cell.width / 2, y: cell.top + cell.height / 2};
  const number = pull(field, middle, {x: middle.x - 200, y: middle.y});
  const isDrawnByPage = window.D2V.drawDrag(field, number);
  const tipWhilePulled = window.TP.state().tips[0];
  window.D2V.drawDrag(field, null, true);
  return {number, isDrawnByPage, tipWhilePulled, shaft: pull(field, at(1, 0), at(1, 1))};
"""

PLOT = {"x_label": "Hours", "y_label": "Score", "x_range": [0, 100], "y_range": [0, 100],
        "groups": [{"id": "a", "label": "Class A", "points": [[10, 35], [50, 60]]}, {"id": "b", "label": "Class B", "points": [[90, 10]]}]}
NOTE_EVENTS = [(1, {"action": "show"}), (2, {"action": "note", "targets": [50, 60, "half way"]})]

NOTE_SCRIPT = """
  const field = "animations.1.events.0";
  const centreOf = (element) => { const box = element.getBoundingClientRect(); return {x: box.left + box.width / 2, y: box.top + box.height / 2}; };
  const dot = (path) => centreOf(document.querySelector(`circle[data-field="${path}"]`));
  const [first, second, last] = [dot("groups.0.points.0"), dot("groups.0.points.1"), dot("groups.1.points.0")];
  const at = (x, y) => ({x: first.x + (x - 10) * (second.x - first.x) / 40, y: first.y + (y - 35) * (second.y - first.y) / 25});
  const pull = (path, from, to) => window.D2V.readDrag(path, {...to, dx: to.x - from.x, dy: to.y - from.y});
  const marked = [...document.querySelectorAll(`[data-field="${field}"]`)];
  const words = marked.find((element) => element.textContent.trim() === "half way");
  const ring = marked.find((element) => element.tagName === "circle");
  const place = (made) => made && {...made, values: Object.fromEntries(Object.entries(made.values).map(([key, spot]) => [key, spot.map(Math.round)]))};
  return {
    count: marked.length, textField: words?.getAttribute("data-field-text") ?? null, ringAt: ring && [Math.round(centreOf(ring).x - second.x), Math.round(centreOf(ring).y - second.y)],
    canPull: window.D2V.canDragField(field),
    freePull: words && pull(field, centreOf(words), {x: centreOf(words).x + at(30, 30).x - second.x, y: centreOf(words).y + at(30, 30).y - second.y}),
    ontoDot: ring && pull(field, second, at(88.5, 11)),
    dotWithNote: pull("groups.0.points.1", second, at(60, 70)),
    outside: pull("groups.0.points.0", first, {x: 3, y: 3}),
    emptyNearFirst: place(window.D2V.readEmptyPlace?.(at(20, 30))), emptyNearLast: place(window.D2V.readEmptyPlace?.(at(80, 20))),
    emptyOutside: window.D2V.readEmptyPlace?.({x: 3, y: 3}) ?? null,
  };
"""

SIZE_SCRIPT = """
  const sizeOf = (selector) => parseFloat(getComputedStyle(document.querySelector(selector)).fontSize);
  return {dot: +document.querySelector("circle[data-field]").getAttribute("r"), label: sizeOf(".axis-label"), tick: sizeOf(".tick")};
"""


def _probe_both(data: dict, event_list: list, script: str, template: str) -> list[tuple[str, dict]]:
    """Give me what the script read in a wide and in a tall frame, as (frame's name, value)."""

    case_list = [make_case(template=template, data=data, event_list=event_list, script=script, resolution=frame) for _, frame in FRAMES]

    return [(name, found) for (name, _), found in zip(FRAMES, probe(case_list)) if found]


def test_a_step_after_a_start_matrix_shows_its_own_numbers_defect():
    # Defect: the scene began with a matrix of its own (an arrow pulled in animation 1), and the step typed as 2 0 0 1 showed 2 2 0 1.
    # Fix: the step's matrix stands there with the numbers of its boxes, and the total beside it is named with the start, S.
    for name, found in _probe_both(data=TURNED, event_list=[SHOW_FAN, MATRIX_EVENT], script=PANEL_SCRIPT, template="transform_plane"):
        harness.check(f"the step shows the typed numbers, {name} frame", (found["step"] or {}).get("numbers") == ["2", "0", "0", "1"], str(found))
        harness.check(f"they are typed in the step's boxes, {name} frame",
                      (found["step"] or {}).get("fields") == [f"animations.1.events.0.targets.{place}" for place in range(4)], str(found))
        harness.check(f"the total is the step times the start, {name} frame", found["total"]["name"] == "A·S =" and found["total"]["numbers"] == ["2", "2", "0", "1"], str(found))


def test_an_unmoved_start_matrix_changes_nothing_about_a_step():
    # The example holds the unmoved start matrix so its numbers can be typed; a step then shows its one matrix, as with none.
    for name, found in _probe_both(data=PLANE, event_list=[SHOW_FAN, MATRIX_EVENT], script=PANEL_SCRIPT, template="transform_plane"):
        harness.check(f"one matrix, named A, {name} frame", found["step"] is None and found["total"]["name"] == "A =" and found["total"]["numbers"] == ["2", "0", "0", "1"], str(found))


def test_the_numbers_before_any_step_are_the_start_matrix_boxes_defect():
    # Defect: a double-click on a number of animation 1 said it cannot be typed. Fix: they are marked with the boxes of the start matrix.
    for name, found in _probe_both(data=PLANE, event_list=[SHOW_FAN], script=PANEL_SCRIPT, template="transform_plane"):
        harness.check(f"each number has its box, {name} frame", found["total"]["fields"] == [f"start_matrix.{row}.{column}" for row in (0, 1) for column in (0, 1)], str(found))
    bare = {key: value for key, value in PLANE.items() if key != "start_matrix"}
    for name, found in _probe_both(data=bare, event_list=[SHOW_FAN], script=PANEL_SCRIPT, template="transform_plane"):
        harness.check(f"a scene without that box says where it is, {name} frame", "Matrix the scene starts with" in (found["note"] or ""), str(found))


def test_a_pulled_number_moves_no_arrow_defect():
    # Defect: a number of the matrix pulled on the picture threw the arrow to the pointer. Fix: it stays, and the note says it is typed;
    # an arrow is held anywhere on it and moves by as much as the pointer does.
    for name, found in _probe_both(data=PLANE, event_list=[SHOW_FAN, MATRIX_EVENT], script=PULL_SCRIPT, template="transform_plane"):
        harness.check(f"the number says how it is changed, {name} frame", list(found["number"] or {}) == ["note"] and "ouble-click" in found["number"]["note"], str(found))
        harness.check(f"the arrow stays while the number is pulled, {name} frame", found["isDrawnByPage"] is True and found["tipWhilePulled"] == [2, 0], str(found))
        harness.check(f"an arrow held by its middle moves by one up, {name} frame",
                      found["shaft"] == {"animations.1.events.0.targets.0": 2, "animations.1.events.0.targets.2": 1}, str(found))


def test_a_note_of_the_plot_is_picked_typed_and_moved_defect():
    # Defect: the ring and the words of a note could not be picked, and it was moved by typing numbers only.
    for name, found in _probe_both(data=PLOT, event_list=NOTE_EVENTS, script=NOTE_SCRIPT, template="scatter"):
        harness.check(f"the ring and the words carry the note's action, {name} frame", found["count"] == 2 and found["textField"] == "animations.1.events.0.targets.2", str(found))
        harness.check(f"the ring stands on the dot, {name} frame", found["ringAt"] == [0, 0], str(found["ringAt"]))
        harness.check(f"the note is pulled by its words, {name} frame",
                      found["canPull"] and found["freePull"] == {"animations.1.events.0.targets.0": 30, "animations.1.events.0.targets.1": 30}, str(found["freePull"]))
        harness.check(f"let go near a dot it stands on that dot, {name} frame",
                      found["ontoDot"] == {"animations.1.events.0.targets.0": 90, "animations.1.events.0.targets.1": 10}, str(found["ontoDot"]))
        harness.check(f"a pulled dot takes its note along, {name} frame",
                      found["dotWithNote"] == {"groups.0.points.1": [60, 70], "animations.1.events.0.targets.0": 60, "animations.1.events.0.targets.1": 70}, str(found["dotWithNote"]))
        harness.check(f"a dot pulled off the plot says why it stays, {name} frame", list(found["outside"] or {}) == ["note"], str(found["outside"]))


def test_a_double_click_on_the_empty_plot_puts_a_dot_there_defect():
    # Defect: a click on the empty plot added nothing, and Add put a dot off the chart. Fix: a dot at the point, of the group whose dot is nearest.
    for name, found in _probe_both(data=PLOT, event_list=NOTE_EVENTS, script=NOTE_SCRIPT, template="scatter"):
        near = found["emptyNearFirst"] or {}
        harness.check(f"a dot at the point, in the nearest dot's group, {name} frame",
                      near.get("values") == {"groups.0.points.2": [20, 30]} and near.get("picks") == "groups.0.points.2" and bool(near.get("label")) and bool(near.get("hint")), str(near))
        harness.check(f"the other group near its own dot, {name} frame", (found["emptyNearLast"] or {}).get("values") == {"groups.1.points.1": [80, 20]}, str(found["emptyNearLast"]))
        harness.check(f"none outside the axes, {name} frame", found["emptyOutside"] is None, str(found["emptyOutside"]))


def test_a_tall_plot_has_larger_dots_and_words_defect():
    # Defect: on a phone the dots of a tall plot were specks and its numbers hard to read.
    found = dict(_probe_both(data=PLOT, event_list=NOTE_EVENTS, script=SIZE_SCRIPT, template="scatter"))
    harness.check("the dots are at least 18 px and the words at least 50 px in a tall frame",
                  found["tall"]["dot"] >= 18 and found["tall"]["label"] >= 50 and found["tall"]["tick"] >= 50, str(found))
    harness.check("a wide plot keeps its sizes", found["wide"] == {"dot": 11, "label": 30, "tick": 28}, str(found["wide"]))
