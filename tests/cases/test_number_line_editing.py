"""The `number_line` page marks each point, jump, shaded interval and split with its place in the scene's data
(`points.0`, `jumps.1`, `intervals.0`, `splits.0`), so a tap on the live view picks it, and a point dragged along the line
moves to the number under the drop, snapped to the line's tick step. Its `compare` action needs two points, and a search
for "inequality" finds the page. Each case is read from the page's own picture in a wide and in a tall frame (the line
stands upright in the tall one). Set `D2V_PAGES_UNDER_TEST` to a copy of the pages as they were to see each test fail on them."""

import json
from pathlib import Path

from support import harness
from support.page_probe import TALL, WIDE, make_case, probe

CONTRACT = Path(__file__).resolve().parents[2] / "renderer_web" / "templates" / "number_line.contract.json"

# the points are given in an order that is not the order they stand on the line: each mark must name the point's own place
LINE = {"range": [-5, 5], "step": 1,
        "points": [{"id": "b", "at": 2, "label": "b"}, {"id": "a", "at": -3, "label": "a"}],
        "jumps": [{"id": "j", "from": 0, "by": 3}],
        "intervals": [{"id": "i", "from": -1, "to": 4, "closed": [True, False]}],
        "splits": [{"id": "s", "from": 0, "to": 1, "parts": 4}]}
SHOW_ALL = [(1, {"action": "show"}), (2, {"action": "mark", "targets": ["b", "a"]}), (2, {"action": "jump", "targets": ["j"]}),
            (3, {"action": "shade", "targets": ["i"]}), (3, {"action": "split", "targets": ["s"]})]

MARKS_SCRIPT = """
  return {
    fields: [...document.querySelectorAll("[data-field]")].map((element) => ({path: element.getAttribute("data-field"),
      textPath: element.getAttribute("data-field-text"), tag: element.tagName.toLowerCase(),
      text: element.tagName.toLowerCase() === "circle" ? "" : element.textContent})),
    pieceCount: document.querySelectorAll("[data-piece]").length,
  };
"""

# a drop given as the studio gives it: the drag's end in the page's own pixels, read from where the page drew two dots
# (points.1 stands on -3, points.0 on 2: the line's numbers run from one to the other along the picture, across or upright)
DROP_SCRIPT = """
  const centreOf = (path) => { const box = document.querySelector(`circle[data-field='${path}']`).getBoundingClientRect();
                               return {x: box.left + box.width / 2, y: box.top + box.height / 2}; };
  const low = centreOf("points.1");      // -3
  const high = centreOf("points.0");     // 2
  const at = (value) => ({dx: 0, dy: 0, x: low.x + (value + 3) * (high.x - low.x) / 5, y: low.y + (value + 3) * (high.y - low.y) / 5});
  const drop = (field, move) => (window.D2V.canDrag() ? window.D2V.readDrag(field, move) : "no drag");
  return {
    pointTo3: drop("points.0", at(3.3)),
    pointTo0: drop("points.1", at(-0.4)),
    pointOnItsOwnNumber: drop("points.0", at(2.2)),
    pointOffTheRange: drop("points.0", at(7.4)),
    jumpDragged: drop("jumps.0", at(1)),
    intervalDragged: drop("intervals.0", at(1)),
  };
"""

HALVES = {"range": [0, 4], "step": 0.5, "points": [{"id": "p", "at": 1, "label": "p"}, {"id": "q", "at": 3, "label": "q"}]}
HALVES_SCRIPT = """
  const centreOf = (path) => { const box = document.querySelector(`circle[data-field='${path}']`).getBoundingClientRect();
                               return {x: box.left + box.width / 2, y: box.top + box.height / 2}; };
  const first = centreOf("points.0");    // 1
  const second = centreOf("points.1");   // 3
  const at = (value) => ({dx: 0, dy: 0, x: first.x + (value - 1) * (second.x - first.x) / 2, y: first.y + (value - 1) * (second.y - first.y) / 2});
  const drop = (field, move) => (window.D2V.canDrag() ? window.D2V.readDrag(field, move) : "no drag");
  return {toHalf: drop("points.0", at(1.6)), toTwo: drop("points.1", at(2.1))};
"""
HALVES_EVENTS = [(1, {"action": "show"}), (2, {"action": "mark", "targets": ["p", "q"]})]


def test_the_number_line_marks_its_points_jumps_intervals_and_splits():
    # Defect: the page marked nothing, so a tap on a point, an arc, a shaded interval or a split picked nothing.
    # Fix: each is marked by its own place in the scene's list, whatever order the points stand on the line in.
    for frame_name, found in zip(("wide", "tall"), probe([make_case("number_line", LINE, SHOW_ALL, MARKS_SCRIPT, resolution=frame)
                                                          for frame in (WIDE, TALL)])):
        if not found:
            continue
        paths = {entry["path"] for entry in found["fields"]}
        harness.check(f"the line's ends, the points, the jump, the interval and the split are marked, {frame_name} frame",
                      paths == {"range", "points.0", "points.1", "jumps.0", "intervals.0", "splits.0"}, str(sorted(paths)))
        for index in (0, 1):
            tags = sorted(entry["tag"] for entry in found["fields"] if entry["path"] == f"points.{index}")
            harness.check(f"points.{index} is marked on its dot and on its name, {frame_name} frame", tags == ["circle", "div"], str(tags))
        names = {entry["path"]: entry["text"] for entry in found["fields"] if entry["tag"] == "div" and entry["path"].startswith("points.")}
        harness.check(f"the name marked points.0 reads b and the one marked points.1 reads a, {frame_name} frame",
                      names.get("points.0", "").strip() == "b" and names.get("points.1", "").strip() == "a", str(names))
        text_paths = {entry["textPath"] for entry in found["fields"] if entry["path"].startswith("points.")}
        harness.check(f"a point's marks carry its name field, {frame_name} frame", text_paths == {"points.0.label", "points.1.label"}, str(text_paths))
        harness.check(f"the page does not use data-piece, {frame_name} frame", found["pieceCount"] == 0, str(found["pieceCount"]))


def test_a_point_dragged_along_the_line_takes_the_number_under_the_drop():
    # Defect: a point moved only by typing its number in the form. Fix: a point dropped on the line takes the number under the
    # drop, snapped to the tick step; a drop off the line's range, on its own number, or a pull that ends where it began writes nothing.
    for frame_name, found in zip(("wide", "tall"), probe([make_case("number_line", LINE, SHOW_ALL, DROP_SCRIPT, resolution=frame)
                                                          for frame in (WIDE, TALL)])):
        if not found:
            continue
        harness.check(f"the point dropped at about 3.3 takes 3, {frame_name} frame", found["pointTo3"] == {"points.0.at": 3}, str(found["pointTo3"]))
        harness.check(f"the point dropped at about -0.4 takes 0, {frame_name} frame", found["pointTo0"] == {"points.1.at": 0}, str(found["pointTo0"]))
        harness.check(f"a point dropped on the number it already stands on writes nothing, {frame_name} frame",
                      found["pointOnItsOwnNumber"] is None, str(found["pointOnItsOwnNumber"]))
        harness.check(f"a point dropped off the line's range writes nothing, {frame_name} frame",
                      found["pointOffTheRange"] is None, str(found["pointOffTheRange"]))
        harness.check(f"a jump let go where it was taken writes nothing, {frame_name} frame", found["jumpDragged"] is None, str(found["jumpDragged"]))
        harness.check(f"an interval let go where it was taken writes nothing, {frame_name} frame", found["intervalDragged"] is None, str(found["intervalDragged"]))


def test_a_dropped_point_snaps_to_the_tick_step_of_its_line():
    # a line with a tick every half takes halves, not whole numbers
    for frame_name, found in zip(("wide", "tall"), probe([make_case("number_line", HALVES, HALVES_EVENTS, HALVES_SCRIPT, resolution=frame)
                                                          for frame in (WIDE, TALL)])):
        if not found:
            continue
        harness.check(f"a drop at about 1.6 on a line of halves takes 1.5, {frame_name} frame", found["toHalf"] == {"points.0.at": 1.5}, str(found["toHalf"]))
        harness.check(f"a drop at about 2.1 on a line of halves takes 2, {frame_name} frame",
                      found["toTwo"] == {"points.1.at": 2}, str(found["toTwo"]))


def test_the_number_line_contract_needs_two_points_to_compare_and_finds_inequality():
    # Defect: removing a point left `compare` with one target and blanked the scene; a search for "inequality" found nothing.
    contract = json.loads(CONTRACT.read_text(encoding="utf-8"))
    harness.check("compare needs two targets", contract["actions"]["compare"].get("min_targets") == 2, str(contract["actions"]["compare"]))
    harness.check("its description holds inequality", "inequality" in contract["use_for"], contract["use_for"])
