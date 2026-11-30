"""The `geometry` page marks each point (its dot, its name and an unseen round hit area for a finger) and each drawn part with
its place in the scene's data (`points.2`, `parts.0`), so a tap on the live view picks it, and a point dragged on the plane
moves to the place under the drop. A circle can be given by three points. A part that names a point that is not chosen yet
says which part it is and what is missing, in plain words. A point's contract offers its four ways of being placed as one
choice, and the action menu, the kind hints and the optional view speak a teacher's words. Each case is read from the
page's own picture in a wide and in a tall frame. Set `D2V_PAGES_UNDER_TEST` to a copy of the pages as they were to see each
test fail on them."""

import json
import subprocess
import tempfile
from pathlib import Path

from support import harness
from support.page_probe import PAGES, PROBE, TALL, WIDE, make_case, probe

import config

CONTRACT = Path(__file__).resolve().parents[2] / "renderer_web" / "templates" / "geometry.contract.json"

# two free points, a point on a circle round the first, a midpoint, a segment and a circle through three of them;
# the view is fixed so the plane is the same whenever the page is read
FIGURE = {"view": [-2, 10, -2, 8], "camera": "fixed",
          "points": [{"id": "A", "at": [0, 0]}, {"id": "B", "at": [8, 0]}, {"id": "C", "at": [0, 6]},
                     {"id": "P", "polar": ["A", 3, 30], "label": "Pp"}, {"id": "M", "midpoint": ["A", "B"]}],
          "parts": [{"id": "ab", "kind": "segment", "from": "A", "to": "B"},
                    {"id": "round", "kind": "circle", "through_three": ["A", "B", "C"]}]}
EVENTS = [(1, {"action": "place", "targets": ["A", "B", "C", "P", "M"]}), (1, {"action": "draw", "targets": ["ab", "round"]})]

MARKS_SCRIPT = """
  return {
    fields: [...document.querySelectorAll("[data-field]")].map((element) => ({path: element.getAttribute("data-field"),
      textPath: element.getAttribute("data-field-text"), tag: element.tagName.toLowerCase(), text: element.textContent,
      r: element.getAttribute("r") || element.getAttribute("rx"), fill: element.getAttribute("fill"), events: getComputedStyle(element).pointerEvents})),
    pieceCount: document.querySelectorAll("[data-piece]").length,
  };
"""

# a drop given as the studio gives it: the drag's end in the page's own pixels, read from where the page drew A and B
# (A at 0, 0 and B at 8, 0, so 8 units of the plane are the pixels between them)
DROP_SCRIPT = """
  const centreOf = (path) => { const box = document.querySelector(`circle[data-field='${path}']`).getBoundingClientRect();
                               return {x: box.left + box.width / 2, y: box.top + box.height / 2}; };
  const origin = centreOf("points.0");
  const unitPx = (centreOf("points.1").x - origin.x) / 8;
  const at = (valueX, valueY) => ({dx: 0, dy: 0, x: origin.x + valueX * unitPx, y: origin.y - valueY * unitPx});
  const drop = (field, move) => (window.D2V.canDrag() ? window.D2V.readDrag(field, move) : "no drag");
  return {
    freeTo3And2: drop("points.2", at(3.2, 2.1)),
    onCircleTo90: drop("points.3", at(0, 3)),
    midpoint: drop("points.4", at(3, 3)),
    part: drop("parts.0", at(3, 3)),
    offThePicture: drop("points.2", {dx: 0, dy: 0, x: -400, y: -400}),
  };
"""

CIRCLE_SCRIPT = """
  const centreOf = (path) => { const box = document.querySelector(`circle[data-field='${path}']`).getBoundingClientRect();
                               return {x: box.left + box.width / 2, y: box.top + box.height / 2}; };
  const unitPx = (centreOf("points.1").x - centreOf("points.0").x) / 8;
  const ring = document.querySelector("[data-field='parts.1'] path").getBBox();
  return {diameterInUnits: ring.width / unitPx};
"""

OLD_SHAPE = {"unit": "cm", "points": [{"id": "A", "at": [0, 0]}, {"id": "B", "at": [8, 0]}, {"id": "C", "at": [4.7392, 5.6479]}],
             "parts": [{"id": "tri", "kind": "polygon", "points": ["A", "B", "C"]},
                       {"id": "angA", "kind": "angle", "at": "A", "from": "B", "to": "C", "text": "α"}]}
OLD_SHAPE_EVENTS = [(1, {"action": "place", "targets": ["A", "B", "C"]}), (1, {"action": "draw", "targets": ["tri", "angA"]})]
OLD_SHAPE_SCRIPT = """
  return {paths: [...document.querySelectorAll("path")].filter((element) => (element.getAttribute("d") || "").length > 4).length,
          dots: document.querySelectorAll("circle[data-field]").length};
"""


def _read_contract() -> dict:
    return json.loads(CONTRACT.read_text(encoding="utf-8"))


def _load_error(data: dict, event_list: list) -> str:
    """Give me the sentence the page throws while it loads this scene (its own error, as the studio shows it)."""

    case = make_case("geometry", data, event_list, "return 1;")
    with tempfile.TemporaryDirectory() as folder:
        jobs, output = Path(folder) / "jobs.json", Path(folder) / "results.json"
        jobs.write_text(json.dumps([case]), encoding="utf-8")
        subprocess.run(["node", str(PROBE), "--jobs", str(jobs), "--output", str(output)], capture_output=True, text=True,
                       timeout=300, cwd=str(config.PLAYBOOK_ROOT), check=False)
        return json.loads(output.read_text(encoding="utf-8"))[0].get("error", "")


def test_the_geometry_page_marks_each_point_and_each_part():
    # Defect: the page marked nothing, so a tap on a point or a part picked nothing, and a 9 px dot was too small for a finger.
    # Fix: each point's dot, name and an unseen round hit area carry the mark of the point's place in the list; each part its own.
    for frame_name, found in zip(("wide", "tall"), probe([make_case("geometry", FIGURE, EVENTS, MARKS_SCRIPT, time=8.7, resolution=frame)
                                                          for frame in (WIDE, TALL)])):
        if not found:
            continue
        paths = sorted({entry["path"] for entry in found["fields"]})
        harness.check(f"every point and every part is marked, {frame_name} frame",
                      paths == ["parts.0", "parts.1", "points.0", "points.1", "points.2", "points.3", "points.4"], str(paths))
        point = [entry for entry in found["fields"] if entry["path"] == "points.3"]
        harness.check(f"a point has its dot, its name and its hit area marked, {frame_name} frame",
                      sorted(entry["tag"] for entry in point) == ["circle", "div", "ellipse"], str(point))
        name = [entry for entry in point if entry["tag"] == "div"]
        harness.check(f"the name of a point that has a written name stands in its own text path, {frame_name} frame",
                      name and name[0]["textPath"] == "points.3.label" and name[0]["text"] == "Pp", str(name))
        plain = [entry for entry in found["fields"] if entry["path"] == "points.0" and entry["tag"] == "div"]
        harness.check(f"a point with no written name points at its id, {frame_name} frame",
                      plain and plain[0]["textPath"] == "points.0.id", str(plain))
        hit = [entry for entry in point if entry["tag"] == "ellipse" and float(entry["r"]) >= 30]
        harness.check(f"the hit area is round, wide enough for a finger, unseen and catches the press, {frame_name} frame",
                      len(hit) == 1 and hit[0]["fill"] == "transparent" and hit[0]["events"] != "none", str(point))
        harness.check(f"the page does not use data-piece, {frame_name} frame", found["pieceCount"] == 0, str(found["pieceCount"]))


def test_a_point_dragged_on_the_plane_takes_the_place_under_the_drop():
    # Defect: a point moved only by typing two numbers in the form. Fix: a free point dropped on the plane takes the place under
    # the drop, snapped to the grid step; a point on a circle takes the degrees under the drop; a midpoint, a part and a drop
    # off the picture write nothing.
    for frame_name, found in zip(("wide", "tall"), probe([make_case("geometry", FIGURE, EVENTS, DROP_SCRIPT, time=8.7, resolution=frame)
                                                          for frame in (WIDE, TALL)])):
        if not found:
            continue
        harness.check(f"a free point dropped at about (3.2, 2.1) takes (3, 2), {frame_name} frame",
                      found["freeTo3And2"] == {"points.2.at": [3, 2]}, str(found["freeTo3And2"]))
        harness.check(f"a point on a circle dropped above its centre takes 90 degrees, {frame_name} frame",
                      found["onCircleTo90"] == {"points.3.polar.2": 90}, str(found["onCircleTo90"]))
        harness.check(f"a midpoint writes nothing, {frame_name} frame", found["midpoint"] is None, str(found["midpoint"]))
        harness.check(f"a part writes nothing, {frame_name} frame", found["part"] is None, str(found["part"]))
        harness.check(f"a drop off the picture writes nothing, {frame_name} frame", found["offThePicture"] is None, str(found["offThePicture"]))


def test_a_circle_through_three_points_has_the_centre_the_page_works_out():
    # Defect: a circle needed its centre and radius worked out by hand. Fix: a circle given by three points is drawn round them.
    # A (0, 0), B (8, 0) and C (0, 6) lie on a circle of diameter 10.
    for frame_name, found in zip(("wide", "tall"), probe([make_case("geometry", FIGURE, EVENTS, CIRCLE_SCRIPT, time=8.7, resolution=frame)
                                                          for frame in (WIDE, TALL)])):
        if not found:
            continue
        harness.check(f"the circle through A, B and C is 10 units across, {frame_name} frame",
                      abs(found["diameterInUnits"] - 10) < 0.3, str(found))


def test_a_scene_in_the_old_shape_still_draws():
    # A scene written before the marks (its points and parts as they were) draws its parts and marks its points.
    for frame_name, found in zip(("wide", "tall"), probe([make_case("geometry", OLD_SHAPE, OLD_SHAPE_EVENTS, OLD_SHAPE_SCRIPT, time=8.7, resolution=frame)
                                                          for frame in (WIDE, TALL)])):
        if not found:
            continue
        harness.check(f"the old scene's parts are drawn, {frame_name} frame", found["paths"] >= 2, str(found))
        harness.check(f"the old scene's points are marked, {frame_name} frame", found["dots"] == 3, str(found))


def test_a_part_with_a_missing_point_says_which_part_and_what_is_missing():
    # Defect: a new part with no points turned the picture into "a name refers to point undefined, which the scene does not have".
    # Fix: the page names the part and says its point is not chosen yet; a point that is not in the list is named.
    data = {"points": [{"id": "A", "at": [0, 0]}, {"id": "B", "at": [4, 0]}], "parts": [{"id": "side", "kind": "segment"}]}
    message = _load_error(data, [(1, {"action": "draw", "targets": ["side"]})])
    harness.check("the message names the part and says its first point is not chosen yet",
                  "side" in message and "first point" in message and "not chosen yet" in message and "undefined" not in message, message)
    data = {"points": [{"id": "A", "at": [0, 0]}, {"id": "B", "at": [4, 0]}], "parts": [{"id": "side", "kind": "segment", "from": "A", "to": "Q"}]}
    message = _load_error(data, [(1, {"action": "draw", "targets": ["side"]})])
    harness.check("the message names a point that the list does not have", "side" in message and "Q" in message and "undefined" not in message, message)


def test_the_four_ways_to_place_a_point_are_one_choice_that_starts_valid():
    # Defect: a point's form showed the four ways at once, all empty and starred, and a new point had no place.
    # Fix: one choice titled "Where is it?"; the free place is the start, two numbers; the name may be as long as a new point's.
    item = _read_contract()["data_schema"]["properties"]["points"]["items"]
    choice = item.get("anyOf")
    harness.check("the placement is a choice between the four, one box each",
                  choice == [{"required": [key]} for key in ("at", "polar", "midpoint", "foot")], str(choice))
    titles = [item["properties"][key]["title"] for key in ("at", "polar", "midpoint", "foot")]
    harness.check("the options have plain titles", titles == ["At a place", "On a circle",
                                                             "Half-way between two points", "Foot of a perpendicular"], str(titles))
    harness.check("the choice is titled Where is it?", item.get("title") == "Where is it?", str(item.get("title")))
    at = item["properties"]["at"]
    harness.check("the first option is two numbers, so it starts at (0, 0)",
                  at.get("minItems") == 2 and [place["type"] for place in at["prefixItems"]] == ["number", "number"], str(at))
    harness.check("a name as long as the studio's new 'point' fits", item["properties"]["id"]["maxLength"] >= 8, str(item["properties"]["id"]))


def test_the_geometry_contract_speaks_the_teachers_words():
    # Defect: the action menu named the code's verbs, one hint stood under every kind, .
    contract = _read_contract()
    titles = {name: action.get("menu_title", "") for name, action in contract["actions"].items()}
    harness.check("every action has its own menu title in everyday words",
                  all(title and "_" not in title for title in titles.values()) and len(set(titles.values())) == len(titles), str(titles))
    kind = contract["data_schema"]["properties"]["parts"]["items"]["properties"]["kind"]
    harness.check("every kind has its own hint", set(kind.get("enum_hints", {})) == set(kind["enum"]), str(kind.get("enum_hints", {}).keys()))
    circle = contract["data_schema"]["properties"]["parts"]["items"]["properties"].get("through_three")
    harness.check("a circle can be given by three points",
                  circle is not None and circle.get("minItems") == 3 and circle.get("shown_for") == {"kind": ["circle"]}, str(circle))
