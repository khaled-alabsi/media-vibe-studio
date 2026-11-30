"""The `mind_map` page marks each idea with its place in the scene's data (`centre`, `centre.children.1`,
`centre.children.1.children.0`, list numbers counted from 0) and shows the named ideas in the content's order. Each case is read
from the page's own picture in a wide and in a tall frame. Set `D2V_PAGES_UNDER_TEST` to a copy of the pages as they were to see
each test fail on them."""

from support import harness
from support.page_probe import TALL, WIDE, make_case, probe

MARKS_SCRIPT = """
  return {
    fields: [...document.querySelectorAll("[data-field]")].map((element) => ({path: element.getAttribute("data-field"), text: element.textContent,
      textPath: element.getAttribute("data-field-text"), width: element.getBoundingClientRect().width, height: element.getBoundingClientRect().height})),
    pieceCount: document.querySelectorAll("[data-piece]").length,
  };
"""

# the show's own pace (one idea every second): at 0.9 s only the first idea in the content's order has appeared
OPACITY_SCRIPT = """
  return [...document.querySelectorAll(".mind-label")].map((element) => ({text: element.textContent, opacity: parseFloat(getComputedStyle(element).opacity)}));
"""

MAP = {"centre": {"id": "food", "label": "Food", "children": [
    {"id": "fruit", "label": "Fruit", "children": [{"id": "apple", "label": "Apple"}, {"id": "pear", "label": "Pear"}]},
    {"id": "veg", "label": "Vegetables", "children": [{"id": "leek", "label": "Leek"}]},
    {"id": "water", "label": "Water"}]}}
MARKED_WORDS = {"centre": "Food", "centre.children.0": "Fruit", "centre.children.0.children.0": "Apple", "centre.children.0.children.1": "Pear",
                "centre.children.1": "Vegetables", "centre.children.1.children.0": "Leek", "centre.children.2": "Water"}
SHOW_ALL = [(1, {"action": "show", "targets": ["food", "fruit", "veg", "water", "apple", "pear", "leek"]})]
# the show names the ideas back to front; the content's order is food, fruit, veg, water
SHOW_BACKWARDS = [(1, {"action": "show", "targets": ["water", "veg", "fruit"], "seconds": 0.5, "step": 1.0})]


def test_a_mind_map_marks_each_idea_and_its_words():
    for frame_name, found in zip(("wide", "tall"), probe([make_case("mind_map", MAP, SHOW_ALL, MARKS_SCRIPT, resolution=frame) for frame in (WIDE, TALL)])):
        if not found:
            continue
        marked = {entry["path"]: entry["text"] for entry in found["fields"]}
        harness.check(f"the mind map marks each idea once with its place in the data, {frame_name} frame",
                      len(found["fields"]) == len(MARKED_WORDS) and marked == MARKED_WORDS, f"marked {marked}, wanted {MARKED_WORDS}")
        harness.check(f"each idea's words are marked with its label field, {frame_name} frame",
                      all(entry["textPath"] == f"{entry['path']}.label" for entry in found["fields"]), str(found["fields"]))
        harness.check(f"every marked idea has a box, {frame_name} frame",
                      all(entry["width"] > 0 and entry["height"] > 0 for entry in found["fields"]), str(found["fields"]))
        harness.check(f"the mind map does not use data-piece, {frame_name} frame", found["pieceCount"] == 0, str(found["pieceCount"]))


def test_a_show_names_ideas_back_to_front_but_they_appear_in_the_content_order():
    # Defect: a branch moved up in the form still appeared where the action's list of targets put it, so "Move up" changed the
    # drawing's place and not the moment. Fix: the named ideas appear in the content's order, whatever order the show names them in.
    for frame_name, found in zip(("wide", "tall"), probe([make_case("mind_map", MAP, SHOW_BACKWARDS, OPACITY_SCRIPT, time=0.9, resolution=frame)
                                                          for frame in (WIDE, TALL)])):
        if not found:
            continue
        opacity_of = {entry["text"]: entry["opacity"] for entry in found}
        harness.check(f"Fruit, first in the content, is the first to appear, {frame_name} frame",
                      opacity_of.get("Fruit", 0) > 0.5 and opacity_of.get("Water", 1) < 0.1 and opacity_of.get("Vegetables", 1) < 0.1,
                      str(opacity_of))


# each drag ends on the middle of another idea's label, as the studio reports it at the drag's end
DROP_SCRIPT = """
  const middleOf = (words) => {
    const box = [...document.querySelectorAll(".mind-label")].find((element) => element.textContent === words).getBoundingClientRect();
    return {dx: 0, dy: 0, x: box.left + box.width / 2, y: box.top + box.height / 2};
  };
  const drop = (field, words) => (window.D2V.canDrag() ? window.D2V.readDrag(field, middleOf(words)) : "no drag");
  return {
    appleOnVegetables: drop("centre.children.0.children.0", "Vegetables"),
    waterOnFruit: drop("centre.children.2", "Fruit"),
    leekOnFood: drop("centre.children.1.children.0", "Food"),
    pearOnApple: drop("centre.children.0.children.1", "Apple"),
    fruitOnVegetables: drop("centre.children.0", "Vegetables"),
  };
"""


def test_a_label_dragged_onto_another_idea_hangs_under_it():
    # Defect: an idea could change its branch only by cutting it out of one list in the form and typing it into another.
    # Fix: a label dragged onto another idea hangs under it, keeping its name, so the scene's steps still show it.
    for frame_name, found in zip(("wide", "tall"), probe([make_case("mind_map", MAP, SHOW_ALL, DROP_SCRIPT, time=9, resolution=frame)
                                                          for frame in (WIDE, TALL)])):
        if not found:
            continue
        apple = (found["appleOnVegetables"] or {}).get("centre", {})
        harness.check(f"Apple dropped on Vegetables hangs under it, after Leek, {frame_name} frame",
                      [leaf["id"] for leaf in apple.get("children", [{}, {}])[1].get("children", [])] == ["leek", "apple"]
                      and [leaf["id"] for leaf in apple["children"][0]["children"]] == ["pear"], str(found["appleOnVegetables"]))
        water = (found["waterOnFruit"] or {}).get("centre", {})
        harness.check(f"Water dropped on Fruit becomes Fruit's smaller branch with no list of its own, {frame_name} frame",
                      [branch["id"] for branch in water.get("children", [])] == ["fruit", "veg"]
                      and water["children"][0]["children"][-1] == {"id": "water", "label": "Water"}, str(found["waterOnFruit"]))
        leek = (found["leekOnFood"] or {}).get("centre", {})
        harness.check(f"Leek dropped on the centre becomes a branch with an empty list, {frame_name} frame",
                      leek.get("children", [{}])[-1:] == [{"id": "leek", "label": "Leek", "children": []}]
                      and leek["children"][1]["children"] == [], str(found["leekOnFood"]))
        pear = (found["pearOnApple"] or {}).get("centre", {})
        harness.check(f"Pear dropped on Apple stands right after it, {frame_name} frame",
                      [leaf["id"] for leaf in pear.get("children", [{}])[0].get("children", [])] == ["apple", "pear"], str(found["pearOnApple"]))
        harness.check(f"Fruit, which has smaller branches of its own, cannot hang under Vegetables, {frame_name} frame",
                      found["fruitOnVegetables"] is None, str(found["fruitOnVegetables"]))
