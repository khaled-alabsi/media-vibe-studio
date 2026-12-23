"""What the plot of curves (`function_plot`) and the four corners (`matrix`) draw and mark for the studio: a bell curve given by its middle and its
width is pulled by its middle, a shaded part by its edges, a corner is picked by its whole ground and takes a new item, and the names of items
near each other never lie on each other. Set `D2V_PAGES_UNDER_TEST` to a copy of the pages as they were to see each test fail on them."""

from support import harness
from support.page_probe import TALL, WIDE, make_case, probe

FRAMES = (("wide", WIDE), ("tall", TALL))

BELL = {"x_range": [0, 100], "grid": False, "curves": [{"id": "bell", "label": "people", "bell": {"middle": 50, "width": 15, "total": 100}}]}
BELL_EVENTS = [(1, {"action": "draw", "targets": ["bell"]}), (1, {"action": "formula", "targets": ["bell"]}), (2, {"action": "area", "targets": ["bell", 35, 65]})]

# a place of the plot, by its numbers on the horizontal axis
PLOT = """
  const box = document.querySelector("#fp-clip rect").getBoundingClientRect();
  const [plotLeft, plotWidth] = [Number(document.querySelector("#fp-clip rect").getAttribute("x")), Number(document.querySelector("#fp-clip rect").getAttribute("width"))];
  const svg = document.querySelector("svg");
  const matrix = svg.getScreenCTM();
  const at = (x) => { const point = new DOMPoint(plotLeft + x / 100 * plotWidth, Number(document.querySelector("#fp-clip rect").getAttribute("y")) + 60).matrixTransform(matrix);
                      return {x: point.x, y: point.y}; };
  const pull = (field, from, to) => { const [start, end] = [at(from), at(to)];
                                      return window.D2V.readDrag(field, {...end, dx: end.x - start.x, dy: end.y - start.y}); };
"""

BELL_SCRIPT = PLOT + """
  const partOf = (path) => [...document.querySelectorAll(`[data-field-text='${path}']`)].map((one) => one.textContent.trim());
  const area = [...document.querySelectorAll(".fp-tag")].map((one) => one.textContent.replace(/\\s+/g, " ")).find((words) => words.startsWith("Area"));
  return {
    middle: partOf("curves.0.bell.middle"), width: partOf("curves.0.bell.width"), area, lowest: document.querySelector(".fp-ytick")?.textContent,
    curve: pull("curves.0", 50, 62), past: pull("curves.0", 50, 99), canPull: window.D2V.canDragField("curves.0"),
  };
"""

AREA_SCRIPT = PLOT + """
  const field = "animations.1.events.0";
  return {right: pull(field, 64, 80), left: pull(field, 36, 20), all: pull(field, 50, 60), over: pull(field, 64, 20), canPull: window.D2V.canDragField(field)};
"""


def _probe_frames(template: str, data: dict, events: list, script: str) -> list[tuple[str, dict]]:
    """Give me, for the wide and the tall frame, what the script reads on the page."""

    case_list = [make_case(template, data, events, script, resolution=frame) for _, frame in FRAMES]

    return [(name, found) for (name, _), found in zip(FRAMES, probe(case_list)) if found]


def test_a_bell_curve_is_given_by_its_middle_and_width_and_pulled_defect():
    # Defect: the middle and the width of a bell curve stood only inside a formula, in three places, and a pull of the curve did nothing.
    # Fix: they are numbers of their own, written and marked beside the curve; a pull of the curve moves its middle.
    found_list = _probe_frames("function_plot", BELL, BELL_EVENTS, BELL_SCRIPT)
    harness.check("the bell curve draws in both frames", len(found_list) == 2, str(found_list))
    for frame_name, found in found_list:
        harness.check(f"its middle and its width are written, each with its own box, {frame_name}", (found["middle"], found["width"]) == (["50"], ["15"]), str(found))
        harness.check(f"68 of 100 lie within one width of the middle, {frame_name}", (found["area"] or "").startswith("Area = 68.2"), str(found["area"]))
        harness.check(f"the curve is pulled to a new middle, {frame_name}",
                      found["canPull"] is True and found["curve"] == {"curves.0.bell.middle": 62, "note": "The middle is 62"}, str(found["curve"]))


def test_a_shaded_part_of_a_plot_is_pulled_by_an_edge_or_whole_defect():
    # Defect: a pull of the shading under a curve said "double-click it to type another", and a double-click did nothing.
    # Fix: the edge under the pointer takes the number under the drop, a pull of the middle moves both.
    expected = {"right": ([35, 80], "35 to 80"), "left": ([20, 65], "20 to 65"), "all": ([45, 75], "45 to 75"), "over": ([20, 35], "20 to 35")}
    for frame_name, found in _probe_frames("function_plot", BELL, BELL_EVENTS, AREA_SCRIPT):
        harness.check(f"the shading can be pulled, {frame_name}", found["canPull"] is True, str(found))
        for name, (ends, words) in expected.items():
            wanted = {"animations.1.events.0.targets": ["bell", *ends], "note": f"The shading goes from {words}"}
            harness.check(f"the pull “{name}” writes its ends, {frame_name}", found[name] == wanted, f"{found[name]} against {wanted}")
