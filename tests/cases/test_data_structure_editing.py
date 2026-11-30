"""Editing a data structure on the live view: each drawn cell and counter carries the mark the studio picks it by, a drag of a
cell onto another cell's place gives the new order of the starting values, a stack says which cell is its top, and the form
hides the words that do nothing for the chosen kind. Each page is read from its own picture. Set `D2V_PAGES_UNDER_TEST` to a
copy of the pages as they were to see each test fail on them."""

import json

import config
from support import harness
from support.page_probe import LATE, TALL, WIDE, make_case, probe

MARKS_SCRIPT = """
  const rectOf = (element) => { const rect = element.getBoundingClientRect(); return {left: rect.left, top: rect.top, width: rect.width, height: rect.height}; };
  return {
    cells: [...document.querySelectorAll(".cell")].map((element) => ({text: element.textContent, field: element.getAttribute("data-field"),
                                                                       textField: element.getAttribute("data-field-text"),
                                                                       opacity: Number(getComputedStyle(element).opacity), ...rectOf(element)})),
    counters: [...document.querySelectorAll(".counter")].map((element) => ({text: element.textContent, field: element.getAttribute("data-field"),
                                                                             textField: element.getAttribute("data-field-text"), ...rectOf(element)})),
    tops: [...document.querySelectorAll(".top-label")].map((element) => ({text: element.textContent, opacity: Number(getComputedStyle(element).opacity),
                                                                          ...rectOf(element)})),
  };
"""

# the tap on a cell reads its mark, a drag of a cell onto another cell's place asks the page for the new values
DRAG_SCRIPT = """
  const centreOf = (field) => {
    const rect = document.querySelector(`.cell[data-field="${field}"]`).getBoundingClientRect();
    return {x: rect.left + rect.width / 2, y: rect.top + rect.height / 2};
  };
  const dragOnto = (from, to) => {
    const at = centreOf(to);
    return window.D2V.readDrag(from, {dx: 0, dy: 0, x: at.x, y: at.y});
  };
  const counter = document.querySelector(".counter");
  const counterRect = counter ? counter.getBoundingClientRect() : null;
  return {
    canDrag: window.D2V.canDrag(),
    forwards: dragOnto("values.0", "values.2"),
    backwards: dragOnto("values.3", "values.0"),
    onItself: dragOnto("values.1", "values.1"),
    onEmptyRoom: window.D2V.readDrag("values.0", {dx: 0, dy: 0, x: 3, y: 3}),
    counterDragged: counterRect ? window.D2V.readDrag("counters.0", {dx: 0, dy: 0, ...centreOf("values.2")}) : "no counter",
  };
"""

ARRAY = {"kind": "array", "values": [7, 3, 7, 9], "counters": [{"id": "swaps", "label": "Swaps", "value": 0}]}
ARRAY_EVENTS = [(1, {"action": "show"}), (2, {"action": "swap", "targets": [0, 1]}), (2, {"action": "count", "targets": ["swaps", 1]})]
STACK = {"kind": "stack", "values": [1, 2, 3]}
SHOWN_EARLY = 2.5                                  # animation 1 has settled, animation 2 has not begun
SORT = {"kind": "array", "values": [4, 8, 15, 16], "counters": [{"id": "swaps", "label": "Swaps", "value": 0}]}
SORT_EVENTS = [(1, {"action": "show"}), (2, {"action": "swap", "targets": [0, 1]})]


def read_both_frames(data, event_list, script=MARKS_SCRIPT, time=LATE):
    """Give me what the page reads in a wide frame and in a tall frame."""

    return probe([make_case("data_structure", data, event_list, script, time=time, resolution=frame) for frame in (WIDE, TALL)])


def test_a_tap_on_a_cell_with_the_same_value_as_another_picks_that_cell_defect():
    # Defect: the cells carried no mark, so the studio matched a tap by the cell's number and picked the first of two equal
    # values, and the counters could not be picked at all. Fix: each cell is marked with the place of its value in the
    # scene's data (`values.N`, the place the cell started in, also after a swap moved it) and each counter with `counters.N`.
    found_list = read_both_frames(ARRAY, ARRAY_EVENTS)
    for frame_name, found in zip(("wide", "tall"), found_list):
        if not found:
            continue
        field_list = [cell["field"] for cell in found["cells"]]
        harness.check(f"every cell is marked with its own place in the values, {frame_name} frame",
                      sorted(field_list) == ["values.0", "values.1", "values.2", "values.3"], str(field_list))
        harness.check(f"each cell's mark names the value it shows, {frame_name} frame",
                      all(ARRAY["values"][int(cell["field"].split(".")[1])] == int(cell["text"]) for cell in found["cells"]), str(found["cells"]))
        harness.check(f"the words of a cell are marked with the cell's own place, {frame_name} frame",
                      all(cell["textField"] == cell["field"] for cell in found["cells"]), str(found["cells"]))
        harness.check(f"every marked cell has a box, {frame_name} frame", all(cell["width"] > 0 and cell["height"] > 0 for cell in found["cells"]),
                      str(found["cells"]))
        harness.check(f"the counter is marked with its place and its name, {frame_name} frame",
                      [(counter["field"], counter["textField"]) for counter in found["counters"]] == [("counters.0", "counters.0.label")],
                      str(found["counters"]))
    if found_list[0]:
        by_place = [cell["field"] for cell in sorted(found_list[0]["cells"], key=lambda cell: cell["left"])]
        harness.check("after a swap the cell that moved to the front keeps the mark of the place it started in",
                      by_place == ["values.1", "values.0", "values.2", "values.3"], str(by_place))


def test_a_cell_pushed_by_an_action_is_not_marked_as_a_starting_value():
    # a pushed cell is no entry of `values`, so a mark for it would name a value the form does not hold
    found_list = read_both_frames(STACK, [(1, {"action": "show"}), (2, {"action": "push", "targets": [4]})])
    for frame_name, found in zip(("wide", "tall"), found_list):
        if not found:
            continue
        harness.check(f"a pushed cell carries no mark, {frame_name} frame",
                      sorted(cell["field"] for cell in found["cells"] if cell["field"]) == ["values.0", "values.1", "values.2"]
                      and len(found["cells"]) == 4, str(found["cells"]))


def test_a_stack_names_its_top_cell_defect():
    # Defect: a stack showed its cells piled up and never said which end is the top. Fix: the word "top" stands beside the top
    # cell of a stack, and moves with a push and a pop; an array and a queue do not draw it.
    early_list = read_both_frames(STACK, [(1, {"action": "show"}), (2, {"action": "push", "targets": [4]}), (3, {"action": "pop"})],
                                  time=SHOWN_EARLY)
    pushed_list = read_both_frames(STACK, [(1, {"action": "show"}), (2, {"action": "push", "targets": [4]})])
    popped_list = read_both_frames(STACK, [(1, {"action": "show"}), (2, {"action": "pop"})])
    other_list = probe([make_case("data_structure", {"kind": kind, "values": [1, 2, 3]}, [(1, {"action": "show"})], MARKS_SCRIPT) for kind in ("array", "queue")])
    for frame_name, early, pushed, popped in zip(("wide", "tall"), early_list, pushed_list, popped_list):
        if not (early and pushed and popped):
            continue
        for case_name, found in (("before the push", early), ("after a push", pushed), ("after a pop", popped)):
            harness.check(f"the stack says top once, {case_name}, {frame_name} frame",
                          [(top["text"], top["opacity"]) for top in found["tops"]] == [("top", 1.0)], str(found["tops"]))
            highest = min((cell for cell in found["cells"] if cell["opacity"] > 0.5), key=lambda cell: cell["top"])
            top = found["tops"][0]
            harness.check(f"top stands beside the highest cell of the pile, {case_name}, {frame_name} frame",
                          top["left"] >= highest["left"] + highest["width"] and abs((top["top"] + top["height"] / 2) - (highest["top"] + highest["height"] / 2)) < 2,
                          f"top {top}, highest cell {highest}")
    harness.check("an array and a queue draw no top word", all(found and found["tops"] == [] for found in other_list), str(other_list))


def test_dragging_a_cell_onto_another_cell_gives_the_new_order_of_the_values_defect():
    # Defect: a drag from one cell to another did nothing, so the starting order could only be changed by retyping values
    # in the form. Fix: the page answers a drag with the new order of `values` (the dragged value takes the place of the cell it
    # was dropped on, the ones between move over by one) and with the starting colours moved along with their cells; a drag
    # that ends on empty room, on the dragged cell itself or on a counter changes nothing.
    wide, tall = read_both_frames(SORT, SORT_EVENTS, script=DRAG_SCRIPT, time=0)
    for frame_name, found in (("wide", wide), ("tall", tall)):
        if not found:
            continue
        harness.check(f"the page lets its marked things be dragged, {frame_name} frame", found["canDrag"] is True, str(found))
        harness.check(f"the first cell dropped on the third moves to the third place, {frame_name} frame",
                      found["forwards"] == {"values": [8, 15, 4, 16]}, str(found["forwards"]))
        harness.check(f"the last cell dropped on the first moves to the front, {frame_name} frame",
                      found["backwards"] == {"values": [16, 4, 8, 15]}, str(found["backwards"]))
        harness.check(f"a cell dropped on itself changes nothing, {frame_name} frame", found["onItself"] is None, str(found["onItself"]))
        harness.check(f"a cell dropped on empty room changes nothing, {frame_name} frame", found["onEmptyRoom"] is None, str(found["onEmptyRoom"]))
        harness.check(f"a counter does not move onto a cell, {frame_name} frame", found["counterDragged"] is None, str(found["counterDragged"]))


def test_a_drag_is_refused_while_an_action_has_moved_the_cells():
    # the drawn order is then not the order of `values`, so a drop would reorder a different cell than the one it landed on
    refused, = probe([make_case("data_structure", SORT, SORT_EVENTS, DRAG_SCRIPT, time=LATE)])
    if not refused:
        return
    harness.check("a drag after a swap gives nothing", refused["forwards"] is None and refused["backwards"] is None, str(refused))


def test_the_starting_colours_move_with_their_cells():
    colours = {**SORT, "cell_colours": ["danger", "", "success"]}
    found, = probe([make_case("data_structure", colours, SORT_EVENTS, DRAG_SCRIPT, time=0)])
    if not found:
        return
    harness.check("the colours follow the cells they belong to", found["forwards"] == {"values": [8, 15, 4, 16], "cell_colours": ["", "success", "danger"]},
                  str(found["forwards"]))
    harness.check("a drag back keeps the colours with their cells", found["backwards"] == {"values": [16, 4, 8, 15], "cell_colours": ["", "danger", "", "success"]},
                  str(found["backwards"]))


def test_the_form_hides_the_words_that_do_nothing_for_the_chosen_kind_defect():
    # Defect: "Show queue end words", the two end words, "Show cell numbers" and "Number the cells from" stayed in the form for a
    # kind that never draws them. Fix: each one has a `shown_for` that names the kinds that draw it.
    contract = json.loads((config.WEB_TEMPLATES_DIR / "data_structure.contract.json").read_text(encoding="utf-8"))
    properties = contract["data_schema"]["properties"]
    for key, kind_list in (("show_end_words", ["queue"]), ("front_word", ["queue"]), ("back_word", ["queue"]),
                           ("show_indexes", ["array"]), ("index_from", ["array"])):
        harness.check(f"{key} is shown for {kind_list} only", properties[key].get("shown_for") == {"kind": kind_list}, str(properties[key].get("shown_for")))
    harness.check("the values, the counters and the colours are shown for every kind",
                  all("shown_for" not in properties[key] for key in ("kind", "values", "counters", "counter_place", "cell_colours", "text_size", "look")),
                  str([key for key in properties if "shown_for" in properties[key]]))
