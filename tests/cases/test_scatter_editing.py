"""The `scatter` page marks each dot and each group's legend entry with its place in the scene's data
(`groups.0.points.2`, `groups.1`), so a tap on the live view picks it, and a dot dragged on the plot moves to the values
under the drop. Dots, trend line and bell curve outside the axes are cut at the plot's edge. Each case is read from the
page's own picture in a wide and in a tall frame. Set `D2V_PAGES_UNDER_TEST` to a copy of the pages as they were to see
each test fail on them."""

import json
from pathlib import Path

from support import harness
from support.page_probe import TALL, WIDE, make_case, probe

CONTRACT = Path(__file__).resolve().parents[2] / "renderer_web" / "templates" / "scatter.contract.json"

# the points are given out of x order: the page sorts them to draw, and each mark must still name the point's own place
PLOT = {"x_label": "Hours", "y_label": "Score", "x_range": [0, 100], "y_range": [0, 100],
        "groups": [{"id": "a", "label": "Class A", "points": [[70, 74], [10, 35], [50, 60]]},
                   {"id": "b", "label": "Class B", "points": [[30, 20]]}],
        "trend": {"from": [0, 30], "to": [100, 92]}}
SHOW_ALL = [(1, {"action": "show"}), (2, {"action": "trend"})]

MARKS_SCRIPT = """
  return {
    fields: [...document.querySelectorAll("[data-field]")].map((element) => ({path: element.getAttribute("data-field"),
      textPath: element.getAttribute("data-field-text"), text: element.textContent,
      cx: element.getAttribute("cx"), width: element.getBoundingClientRect().width})),
    pieceCount: document.querySelectorAll("[data-piece]").length,
  };
"""

# a drop given as the studio gives it: the drag's end in the page's own pixels, read from where the page drew two dots
DROP_SCRIPT = """
  const centreOf = (path) => { const box = document.querySelector(`[data-field='${path}']`).getBoundingClientRect();
                               return {x: box.left + box.width / 2, y: box.top + box.height / 2}; };
  const first = centreOf("groups.0.points.1");     // (10, 35)
  const last = centreOf("groups.0.points.0");      // (70, 74)
  const perX = (last.x - first.x) / 60;
  const perY = (last.y - first.y) / 39;
  const at = (valueX, valueY) => ({dx: 0, dy: 0, x: first.x + (valueX - 10) * perX, y: first.y + (valueY - 35) * perY});
  const drop = (field, move) => (window.D2V.canDrag() ? window.D2V.readDrag(field, move) : "no drag");
  return {
    dotTo40And50: drop("groups.0.points.2", at(40.3, 49.8)),
    dotOutside: drop("groups.1.points.0", {dx: 0, dy: 0, x: 3, y: 3}),
    legendDragged: drop("groups.0", at(40, 50)),
  };
"""

NARROW = {**PLOT, "x_range": [0, 12], "groups": [{"id": "a", "points": [[5, 40], [90, 88]]}]}
CLIP_SCRIPT = """
  const dots = [...document.querySelectorAll("circle[data-field]")];
  const line = [...document.querySelectorAll("line")].find((element) => element.getAttribute("stroke-linecap") === "round");
  return {dotsClipped: dots.length > 0 && dots.every((dot) => dot.closest("[clip-path]") !== null),
          lineClipped: line ? line.closest("[clip-path]") !== null : null};
"""

TREND_BEFORE_SCRIPT = """
  const line = [...document.querySelectorAll("line")].find((element) => element.getAttribute("stroke-linecap") === "round");
  return line ? parseFloat(getComputedStyle(line).opacity) : null;
"""


def test_the_scatter_page_marks_each_dot_and_each_legend_entry():
    # Defect: the page marked nothing, so a tap on a dot, a group or the legend picked nothing.
    # Fix: each dot is marked by its own place in its group's list, whatever order it is drawn in; each legend entry by its group.
    wanted_dots = {"groups.0.points.0": "1191", "groups.0.points.1": None, "groups.0.points.2": None, "groups.1.points.0": None}
    for frame_name, found in zip(("wide", "tall"), probe([make_case("scatter", PLOT, SHOW_ALL, MARKS_SCRIPT, time=6, resolution=frame)
                                                          for frame in (WIDE, TALL)])):
        if not found:
            continue
        paths = sorted(entry["path"] for entry in found["fields"])
        harness.check(f"every dot and every legend entry is marked once, {frame_name} frame",
                      paths == sorted([*wanted_dots, "groups.0", "groups.1"]), str(paths))
        dots = {entry["path"]: float(entry["cx"]) for entry in found["fields"] if entry["cx"] is not None}
        harness.check(f"the dot marked as the first point (70, 74) stands right of the one marked as the second (10, 35), {frame_name} frame",
                      dots.get("groups.0.points.0", 0) > dots.get("groups.0.points.2", 0) > dots.get("groups.0.points.1", 0), str(dots))
        legend = {entry["path"]: (entry["textPath"], entry["text"]) for entry in found["fields"] if entry["path"] in ("groups.0", "groups.1")}
        harness.check(f"a legend entry carries its group's name field, {frame_name} frame",
                      legend == {"groups.0": ("groups.0.label", "Class A"), "groups.1": ("groups.1.label", "Class B")}, str(legend))
        harness.check(f"the page does not use data-piece, {frame_name} frame", found["pieceCount"] == 0, str(found["pieceCount"]))


def test_a_dot_dragged_on_the_plot_takes_the_values_under_the_drop():
    # Defect: a dot moved only by typing two numbers in the form. Fix: a dot dropped on the plot takes the values under the drop,
    # rounded to a tenth of the axis's tick; a drop outside the plot, or a drag of a group, writes nothing.
    for frame_name, found in zip(("wide", "tall"), probe([make_case("scatter", PLOT, SHOW_ALL, DROP_SCRIPT, time=6, resolution=frame)
                                                          for frame in (WIDE, TALL)])):
        if not found:
            continue
        harness.check(f"the third dot dropped at about (40, 50) takes (40, 50), {frame_name} frame",
                      found["dotTo40And50"] == {"groups.0.points.2": [40, 50]}, str(found["dotTo40And50"]))
        harness.check(f"a dot dropped outside the plot writes nothing and says why, {frame_name} frame", list(found["dotOutside"] or {}) == ["note"], str(found["dotOutside"]))
        harness.check(f"a group is not dragged, {frame_name} frame", found["legendDragged"] is None, str(found["legendDragged"]))


def test_dots_and_lines_outside_the_axes_are_cut_at_the_plot_edge():
    # Defect: a range narrower than the dots drew them outside the plot, and the picture shrank to fit them.
    # Fix: dots, trend line and bell curve are cut at the plot's edge.
    for frame_name, found in zip(("wide", "tall"), probe([make_case("scatter", NARROW, SHOW_ALL, CLIP_SCRIPT, time=6, resolution=frame)
                                                          for frame in (WIDE, TALL)])):
        if not found:
            continue
        harness.check(f"the dots are cut at the plot's edge, {frame_name} frame", found["dotsClipped"], str(found))
        harness.check(f"the trend line is cut at the plot's edge, {frame_name} frame", found["lineClipped"], str(found))


def test_the_trend_line_is_unseen_until_it_is_drawn():
    # Defect: a round dot of the trend line showed before its animation drew it.
    for frame_name, found in zip(("wide", "tall"), probe([make_case("scatter", PLOT, SHOW_ALL, TREND_BEFORE_SCRIPT, time=1.5, resolution=frame)
                                                          for frame in (WIDE, TALL)])):
        harness.check(f"the trend line is unseen before its animation, {frame_name} frame", found == 0, str(found))


TREND_ENDS_SCRIPT = """
  const line = [...document.querySelectorAll("line")].find((element) => element.getAttribute("stroke-linecap") === "round");
  const places = [...document.querySelectorAll("circle[data-field]")].map((dot) => [+dot.getAttribute("cx"), +dot.getAttribute("cy")]);
  return {ends: line ? ["x1", "y1", "x2", "y2"].map((name) => +line.getAttribute(name)) : null, dots: places};
"""


def test_a_trend_line_that_was_not_typed_is_worked_out_from_the_dots():
    # Defect: the trend line had two typed ends, so it stayed where it was when a dot moved and could say the opposite of the dots.
    # Fix: with no typed ends the line is the least squares line of all dots, from the leftmost dot to the rightmost.
    on_a_line = {**PLOT, "groups": [{"id": "a", "points": [[20, 80], [40, 60]]}, {"id": "b", "points": [[60, 40], [80, 20]]}]}
    del on_a_line["trend"]
    for frame_name, found in zip(("wide", "tall"), probe([make_case("scatter", on_a_line, SHOW_ALL, TREND_ENDS_SCRIPT, time=6,
                                                                    resolution=frame) for frame in (WIDE, TALL)])):
        if not found:
            continue
        dots = sorted(found["dots"])
        wanted = [*dots[0], *dots[-1]] if dots else []
        harness.check(f"the line runs from the leftmost dot to the rightmost, {frame_name} frame",
                      found["ends"] is not None and all(abs(a - b) < 1 for a, b in zip(found["ends"], wanted)), str(found))


def test_the_scatter_contract_speaks_the_teachers_words():
    # Defect: the group buttons named each group by its id, the action menu by code words, and a search for "correlation" missed.
    contract = json.loads(CONTRACT.read_text(encoding="utf-8"))
    harness.check("the group list shows each group's name", contract["data_schema"]["properties"]["groups"].get("shown_text") == "label",
                  str(contract["data_schema"]["properties"]["groups"].get("shown_text")))
    titles = {name: action.get("menu_title", "") for name, action in contract["actions"].items()}
    harness.check("every action has a menu title in everyday words", all(title and "_" not in title for title in titles.values()), str(titles))
    harness.check("its description holds correlation and regression",
                  "correlation" in contract["use_for"] and "regression" in contract["use_for"], contract["use_for"])
