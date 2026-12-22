"""The `venn` page marks each circle and each thing with its place in the scene's data (`sets.1`, `items.2`), so a tap on
the live view picks it, and a thing dragged into another part of the picture joins the circles of that part. Each case is
read from the page's own picture in a wide and in a tall frame. Set `D2V_PAGES_UNDER_TEST` to a copy of the pages as they
were to see each test fail on them."""

import json
from pathlib import Path

from support import harness
from support.page_probe import TALL, WIDE, make_case, probe

CONTRACT = Path(__file__).resolve().parents[2] / "renderer_web" / "templates" / "venn.contract.json"


def test_the_venn_form_lists_the_things_before_the_look():
    # Defect: six look settings stood between the circles and the things, so a person scrolled past them to the things.
    # Fix: the circles, then the things, then the look settings.
    names = list(json.loads(CONTRACT.read_text(encoding="utf-8"))["data_schema"]["properties"])
    harness.check("the things come right after the circles", names[:2] == ["sets", "items"], str(names))


def test_the_venn_tool_is_found_by_a_teachers_words():
    # Defect: a search for "compare" or "in common" did not find the Venn diagram.
    use_for = json.loads(CONTRACT.read_text(encoding="utf-8"))["use_for"]
    harness.check("its description holds compare and in common", "compare" in use_for and "in common" in use_for, use_for)

VENN = {"sets": [{"id": "cats", "name": "Cats"}, {"id": "dogs", "name": "Dogs"}],
        "items": [{"id": "purr", "text": "Purr", "in": ["cats"]}, {"id": "bark", "text": "Bark", "in": ["dogs"]},
                  {"id": "pets", "text": "Kept as pets", "in": ["cats", "dogs"]}]}
SHOW_ALL = [(1, {"action": "show"}), (2, {"action": "place"})]

MARKS_SCRIPT = """
  return {
    fields: [...document.querySelectorAll("[data-field]")].map((element) => ({path: element.getAttribute("data-field"),
      textPath: element.getAttribute("data-field-text"), text: element.textContent,
      width: element.getBoundingClientRect().width, height: element.getBoundingClientRect().height})),
    pieceCount: document.querySelectorAll("[data-piece]").length,
  };
"""

# each drop is given as the studio gives it: the drag's end in the page's own pixels, read from the drawn circles
DROP_SCRIPT = """
  const circles = [...document.querySelectorAll("[data-field^='sets.']")].filter((element) => element.tagName.toLowerCase() === "circle")
    .map((element) => { const box = element.getBoundingClientRect(); return {x: box.left + box.width / 2, y: box.top + box.height / 2, r: box.width / 2}; });
  if (circles.length !== 2) {
    return {circleCount: circles.length};
  }
  const [a, b] = circles;
  const length = Math.hypot(b.x - a.x, b.y - a.y);
  const away = {x: (a.x - b.x) / length, y: (a.y - b.y) / length};
  const onlyCats = {dx: 0, dy: 0, x: a.x + away.x * a.r * 0.6, y: a.y + away.y * a.r * 0.6};
  const overlap = {dx: 0, dy: 0, x: (a.x + b.x) / 2, y: (a.y + b.y) / 2};
  const outside = {dx: 0, dy: 0, x: 2, y: 2};
  const drop = (field, move) => (window.D2V.canDrag() ? window.D2V.readDrag(field, move) : "no drag");
  return {
    circleCount: 2,
    barkToOverlap: drop("items.1", overlap),
    petsToCats: drop("items.2", onlyCats),
    purrToCats: drop("items.0", onlyCats),
    purrOutside: drop("items.0", outside),
    circleDragged: drop("sets.0", overlap),
  };
"""

MARKED = {"sets.0": "Cats", "sets.1": "Dogs", "items.0": "Purr", "items.1": "Bark", "items.2": "Kept as pets"}


def test_the_venn_page_marks_each_circle_and_each_thing():
    # Defect: the page marked nothing, so a tap on a thing picked by its words only and a tap on a circle picked nothing.
    # Fix: each circle (and its name) is marked `sets.N`, each thing `items.N`, with the field of the words it shows.
    for frame_name, found in zip(("wide", "tall"), probe([make_case("venn", VENN, SHOW_ALL, MARKS_SCRIPT, time=6, resolution=frame)
                                                          for frame in (WIDE, TALL)])):
        if not found:
            continue
        paths = {entry["path"] for entry in found["fields"]}
        harness.check(f"every circle and every thing is marked by its place in the data, {frame_name} frame",
                      paths == set(MARKED), str(sorted(paths)))
        words = {entry["path"]: entry["text"] for entry in found["fields"] if entry["textPath"]}
        harness.check(f"each circle's name and each thing's words carry their text field, {frame_name} frame",
                      words == MARKED and all(entry["textPath"] in (f"{entry['path']}.name", f"{entry['path']}.text")
                                              for entry in found["fields"] if entry["textPath"]), str(found["fields"]))
        harness.check(f"every mark has a box, {frame_name} frame",
                      all(entry["width"] > 0 and entry["height"] > 0 for entry in found["fields"]), str(found["fields"]))
        harness.check(f"the page does not use data-piece, {frame_name} frame", found["pieceCount"] == 0, str(found["pieceCount"]))


def test_a_thing_dragged_into_another_part_joins_the_circles_of_that_part():
    # Defect: a thing could move to the overlap only through a stack of menus in the form; a drag on the picture did nothing.
    # Fix: a thing dropped in a part of the picture belongs to exactly the circles of that part; a drop outside every circle,
    # or in the part it is already in, writes nothing; a circle is not dragged.
    for frame_name, found in zip(("wide", "tall"), probe([make_case("venn", VENN, SHOW_ALL, DROP_SCRIPT, time=6, resolution=frame)
                                                          for frame in (WIDE, TALL)])):
        if not found:
            continue
        if not harness.check(f"two circles are drawn and marked, {frame_name} frame", found.get("circleCount") == 2, str(found)):
            continue
        harness.check(f"Bark dropped in the overlap belongs to Cats and Dogs, {frame_name} frame",
                      found["barkToOverlap"] == {"items.1.in": ["cats", "dogs"]}, str(found["barkToOverlap"]))
        harness.check(f"Kept as pets dropped in Cats alone belongs to Cats only, {frame_name} frame",
                      found["petsToCats"] == {"items.2.in": ["cats"]}, str(found["petsToCats"]))
        harness.check(f"Purr dropped where it already is writes nothing, {frame_name} frame", found["purrToCats"] is None, str(found["purrToCats"]))
        harness.check(f"Purr dropped outside every circle writes nothing and says where to let go, {frame_name} frame",
                      found["purrOutside"] == {"note": "Let it go inside a circle"}, str(found["purrOutside"]))
        harness.check(f"a circle is not dragged, {frame_name} frame", found["circleDragged"] is None, str(found["circleDragged"]))
