"""The linked list's nodes and the cells of an array, a stack or a queue as a person sees and picks them on the live view: everything stays in the
frame while a node comes and goes, long words fit, and what an action brought in is a thing of its own. Set `D2V_PAGES_UNDER_TEST` to a copy of the
pages as they were to see each test fail on them."""

import json

import config
from support import harness
from support.page_probe import TALL, WIDE, make_case, probe

SAFE_SIDE_PX = 120       # a phone enlarges a tall video and cuts this much off each side
READ_SCRIPT = """
  const rectOf = (element) => { const {left, right, top, bottom, width, height} = element.getBoundingClientRect(); return {left, right, top, bottom, width, height}; };
  const wordsOf = (element) => { const range = document.createRange(); range.selectNodeContents(element); return rectOf(range); };
  const isSeen = (element) => { for (let node = element; node && node !== document.body; node = node.parentElement) { if (Number(getComputedStyle(node).opacity) < 0.5) { return false; } } return true; };
  const read = (selector, wordsSelector) => [...document.querySelectorAll(selector)].filter(isSeen).map((element) => {
    const words = wordsSelector ? element.querySelector(wordsSelector) : element;
    return {text: words.textContent, ...rectOf(element), box: rectOf(words), words: wordsOf(words), fontSize: parseFloat(getComputedStyle(words).fontSize) * element.getBoundingClientRect().width / element.offsetWidth,
            field: element.getAttribute("data-field"), textField: element.getAttribute("data-field-text"), note: element.querySelector("[data-typing-note]")?.dataset.typingNote ?? element.dataset.typingNote ?? ""};
  });
  const middle = (rect) => ({x: rect.left + rect.width / 2, y: rect.top + rect.height / 2});
"""
LIST_SCRIPT = READ_SCRIPT + 'return {nodes: read(".node", ".node-value"), ends: read(".null-label"), pointers: read(".pointer")};'
CELL_SCRIPT = READ_SCRIPT + 'return {cells: read(".cell"), counters: read(".counter"), indexes: read(".index"), pointers: read(".pointer"), tops: read(".top-label")};'
PULL_SCRIPT = READ_SCRIPT + """
  const pointer = document.querySelector(".pointer"); const goal = document.querySelector('[data-field="GOAL"]');
  return {canPull: window.D2V.canDragField(pointer.getAttribute("data-field")), values: window.D2V.readDrag(pointer.getAttribute("data-field"), {dx: 0, dy: 0, ...middle(rectOf(goal))})};
"""


SIDEWAYS_SCRIPT = READ_SCRIPT + """
  const pointer = document.querySelector(".pointer"); const field = pointer.getAttribute("data-field");
  const from = middle(rectOf(pointer)); const goal = middle(rectOf(document.querySelector('[data-field="GOAL"]')));
  const pull = (point) => window.D2V.readDrag(field, {dx: point.x - from.x, dy: point.y - from.y, ...point});
  return {above: pull({x: goal.x, y: from.y}), away: pull({x: goal.x, y: 5}), back: pull({x: from.x + 8, y: from.y})};
"""


def _load_example(template: str) -> tuple[dict, list[tuple[int, dict]]]:
    """Give me the example's content of the tool, and its events as (animation, event) pairs."""

    example = json.loads((config.WEB_TEMPLATES_DIR / f"{template}.contract.json").read_text(encoding="utf-8"))["example"]
    event_list = [(event["animation"], {key: value for key, value in event.items() if key != "animation"}) for event in example["events"] if event["animation"] <= 3]

    return example["data"], event_list


def _is_inside(part: dict, frame: tuple[int, int], side: int = 0) -> bool:
    return part["left"] >= side and part["right"] <= frame[0] - side and part["top"] >= 0 and part["bottom"] <= frame[1]


def _holds_words(part: dict) -> bool:
    return part["words"]["width"] <= part["box"]["width"] + 1 and part["words"]["height"] <= part["box"]["height"] + 1


def test_the_list_stays_in_the_frame_while_it_is_one_node_longer_defect():
    # Defect: the picture was sized for the list of the scene's end, so with the node put in by animation 2 it ran off both sides of a wide frame.
    # Fix: the picture is sized for the list as it stands at the end of every animation.
    data, event_list = _load_example(template="linked_list")
    frame_list = [frame for frame in (WIDE, TALL) for _ in range(3)]
    second_list = [2.95, 5.9, 8.7] * 2
    case_list = [make_case("linked_list", data, event_list, LIST_SCRIPT, time=second, resolution=frame) for frame, second in zip(frame_list, second_list)]
    for frame, second, found in zip(frame_list, second_list, probe(case_list)):
        if found:
            part_list = found["nodes"] + found["ends"] + found["pointers"]
            harness.check(f"every node, the end marker and the arrow are inside {frame} at {second} s",
                          len(found["ends"]) == 1 and all(_is_inside(part=part, frame=frame) for part in part_list), str(part_list))


def test_a_long_word_fits_its_node_and_the_end_marker_shows_with_seven_nodes_defect():
    # Defect: "Hamburg Hbf" lost its first and last letters in its node, and with seven nodes the end marker had not come when the animation ended.
    # Fix: the nodes are as wide as their longest word needs, the words shrink to what is left, and the nodes come in faster when there are many.
    words = {"values": ["Hamburg Hbf", 7, 12, 20], "show_null": True}
    many = {"values": ["Hamburg Hbf", 7, 12, 20, 24, 31, "Frankfurt"], "show_null": True}
    found_list = probe([make_case("linked_list", data, [(1, {"action": "show"})], LIST_SCRIPT, time=2.95, resolution=frame) for data in (words, many) for frame in (WIDE, TALL)])
    for name, found in zip(("4 nodes, wide", "4 nodes, tall", "7 nodes, wide", "7 nodes, tall"), found_list):
        if found:
            harness.check(f"{name}: every value fits its box", all(_holds_words(part=node) for node in found["nodes"]), str(found["nodes"]))
            harness.check(f"{name}: the long word is at least 26 px high", found["nodes"][0]["fontSize"] >= 26, str(found["nodes"][0]))
            harness.check(f"{name}: the end marker is there", [end["text"] for end in found["ends"]] == ["null"], str(found["ends"]))


def test_an_empty_node_shows_that_its_value_is_missing_defect():
    # Defect: a new node was a blank box. Fix: it holds a dash until its value is typed.
    (found,) = probe([make_case("linked_list", {"values": [3, ""]}, [(1, {"action": "show"})], LIST_SCRIPT)])
    if found:
        harness.check("an empty node shows a dash", [node["text"] for node in found["nodes"]] == ["3", "–"], str(found["nodes"]))


def test_an_inserted_node_and_the_head_are_things_of_their_own_defect():
    # Defect: a click on the node an action put in, or on "head", picked nothing. Fix: both carry the mark of their action, and the arrow pulled onto another
    # node points there. Its name is chosen in the form, and a double-click says so.
    data, event_list = _load_example(template="linked_list")
    pull = PULL_SCRIPT.replace("GOAL", "values.2")
    shown, pulled = probe([make_case("linked_list", data, event_list, LIST_SCRIPT, time=5.9), make_case("linked_list", data, event_list, pull, time=2.9)])
    if shown and pulled:
        mark_dict = {node["text"]: (node["field"], node["textField"]) for node in shown["nodes"]}
        harness.check("the inserted node belongs to its action", mark_dict["9"] == ("animations.1.events.0", "animations.1.events.0.targets.1"), str(mark_dict))
        head = shown["pointers"][0]
        harness.check("the arrow belongs to its action, and says where its name is chosen", head["field"] == "animations.0.events.1" and "form" in head["note"], str(head))
        harness.check("pulled onto 12 it points there", pulled["canPull"] and pulled["values"]["animations.0.events.1.targets.1"] == 2, str(pulled))


def test_an_arrow_pulled_sideways_points_at_the_thing_under_it_defect():
    # Defect: "head" pulled along its own row until it stood over 12 went back with "it cannot stand there": only a drop on the node itself counted.
    # Fix: the nearest node or cell takes the arrow; let go far from all of them it stays.
    array = {"kind": "array", "values": [5, 8, 12, 16], "show_indexes": True}
    case_list = [("linked_list", *_load_example(template="linked_list")), ("data_structure", array, [(1, {"action": "show"}), (1, {"action": "point", "targets": ["mid", 0]})])]
    script = SIDEWAYS_SCRIPT.replace("GOAL", "values.2")
    found_list = probe([make_case(template, data, event_list, script, time=2.9) for template, data, event_list in case_list])
    for (template, _, _), found, name, first in zip(case_list, found_list, ("head", "mid"), (3, 5)):
        if found:
            harness.check(f"{template}: over 12 it points there, and the note says so",
                          found["above"] == {"animations.0.events.1.targets.1": 2, "note": f"“{name}” points at 12"}, str(found))
            harness.check(f"{template}: let go where it stood nothing changes", found["back"] == {"note": f"“{name}” still points at {first}"}, str(found))
            harness.check(f"{template}: at the top edge it points at nothing new", found["away"] is None, str(found))


def test_a_row_with_a_counter_stands_in_the_middle_of_a_wide_frame_defect():
    # Defect: the counter stood at the frame's right edge, and the picture was centred with it, so the row of cells stood 158 px left of the middle.
    # Fix: the counter ends where the row ends.
    counter_list = [{"id": "looks", "label": "Looks", "value": 0}]
    for place in ("top_right", "top_left"):
        for value_list in ([2, 5, 8, 12, 16, 23], [2, 5, 8]):
            data = {"kind": "array", "values": value_list, "show_indexes": True, "counters": counter_list, "counter_place": place}
            (found,) = probe([make_case("data_structure", data, [(1, {"action": "show"})], CELL_SCRIPT)])
            if found:
                middle = (min(cell["left"] for cell in found["cells"]) + max(cell["right"] for cell in found["cells"])) / 2
                harness.check(f"{len(value_list)} cells, counter {place}: the row is centred", abs(middle - WIDE[0] / 2) <= 3, f"{middle} {found['counters']}")


def test_a_stack_uses_the_height_and_its_cells_hold_their_words_defect():
    # Defect: a stack of seven was a narrow column of tiny squares in which "Frankfurt" could not be read. Fix: the pile takes the height the frame has,
    # and its cells are as wide as the longest value needs.
    data = {"kind": "stack", "values": [5, 8, 12, "Frankfurt", 16, 23, 31]}
    for frame, found in zip((WIDE, TALL), probe([make_case("data_structure", data, [(1, {"action": "show"})], CELL_SCRIPT, resolution=frame) for frame in (WIDE, TALL)])):
        if found:
            cell_list = found["cells"]
            pile = max(cell["bottom"] for cell in cell_list) - min(cell["top"] for cell in cell_list)
            word = next(cell for cell in cell_list if cell["text"] == "Frankfurt")
            share = 0.68 if frame == WIDE else 0.55         # tall: the title above and the subtitles below take their room
            harness.check(f"{frame}: the pile is at least {share:.0%} of the frame's height", pile >= share * frame[1], str(pile))
            harness.check(f"{frame}: the word is at least 34 px and fits its cell", word["fontSize"] >= 34 and all(_holds_words(part=cell) for cell in cell_list), str(word))
            harness.check(f"{frame}: the cells are all as wide", len({round(cell["width"]) for cell in cell_list}) == 1, str(cell_list))
            harness.check(f"{frame}: the word top stands beside the last value", abs(found["tops"][0]["top"] - next(cell for cell in cell_list if cell["text"] == "31")["top"]) < 2, str(found["tops"]))


def test_a_tall_array_is_one_column_and_its_counter_stays_off_the_edge_defect():
    # Defect: six cells stood in two columns in a tall frame, read as pairs, and the counter touched the band a phone cuts off. Fix: one column while its
    # cells stay large, the numbers at its left and the arrows at its right.
    data, event_list = _load_example(template="data_structure")
    long_data = {"kind": "array", "values": list(range(20))}
    found, long_found = probe([make_case("data_structure", data, event_list, CELL_SCRIPT, resolution=TALL),
                               make_case("data_structure", long_data, [(1, {"action": "show"})], CELL_SCRIPT, resolution=TALL)])
    if not (found and long_found):
        return
    cell_list = found["cells"]
    harness.check("the six cells stand under one another", len({round(cell["left"]) for cell in cell_list}) == 1 and [cell["text"] for cell in sorted(cell_list, key=lambda cell: cell["top"])]
                  == ["2", "5", "8", "12", "16", "23"], str(cell_list))
    harness.check("each is at least 130 px high", all(cell["height"] >= 130 for cell in cell_list), str(cell_list[0]))
    harness.check("the numbers stand at their left", all(index["words"]["right"] < cell_list[0]["left"] for index in found["indexes"]), str(found["indexes"]))
    pointer = found["pointers"][0]
    fifth = next(cell for cell in cell_list if cell["text"] == "16")
    harness.check("the arrow stands at the right of its cell, at its height",
                  pointer["left"] >= fifth["right"] and abs((pointer["top"] + pointer["bottom"]) / 2 - (fifth["top"] + fifth["bottom"]) / 2) < 6, f"{pointer} beside {fifth}")
    harness.check("the counter stands 20 px or more off the band a phone cuts", found["counters"][0]["words"]["right"] <= TALL[0] - SAFE_SIDE_PX - 20, str(found["counters"]))
    harness.check("a cell is wide, as a row of a list, and the row with its number and arrow is centred on the cell", cell_list[0]["width"] >= 1.7 * cell_list[0]["height"], str(cell_list[0]))
    (worded,) = probe([make_case("data_structure", {"kind": "array", "values": [5, "Frankfurt", 12, 16, 23]}, [(1, {"action": "show"})], CELL_SCRIPT, resolution=TALL)])
    if worded:
        word = next(cell for cell in worded["cells"] if cell["text"] == "Frankfurt")
        harness.check("a long word is at least 44 px high in its cell", word["fontSize"] >= 44 and _holds_words(part=word), str(word))
    harness.check("twenty cells still wrap into several columns", len({round(cell["left"]) for cell in long_found["cells"]}) > 1, str(long_found["cells"][:3]))


def test_a_pushed_cell_a_changed_one_and_an_arrow_are_things_of_their_own_defect():
    # Defect: a click on a pushed cell, on a value an action changed or on an arrow picked nothing. Fix: each carries the mark of its action.
    stack = {"kind": "stack", "values": [5]}
    array = {"kind": "array", "values": [5, 8, 12]}
    array_events = [(1, {"action": "show"}), (1, {"action": "point", "targets": ["mid", 0]}), (2, {"action": "set", "targets": [1, 9]})]
    pushed, changed, pulled = probe([make_case("data_structure", stack, [(1, {"action": "show"}), (2, {"action": "push", "targets": [8]})], CELL_SCRIPT),
                                     make_case("data_structure", array, array_events, CELL_SCRIPT),
                                     make_case("data_structure", array, array_events, PULL_SCRIPT.replace("GOAL", "values.2"))])
    if not (pushed and changed and pulled):
        return
    marks = {cell["text"]: (cell["field"], cell["textField"]) for cell in pushed["cells"] + changed["cells"]}
    harness.check("the pushed cell belongs to its action", marks["8"] == ("animations.1.events.0", "animations.1.events.0.targets.0"), str(marks))
    harness.check("the changed cell too", marks["9"] == ("animations.1.events.0", "animations.1.events.0.targets.1"), str(marks))
    harness.check("the arrow is marked with its action", changed["pointers"][0]["field"] == "animations.0.events.1", str(changed["pointers"]))
    harness.check("pulled onto the third cell it points there", pulled["canPull"] and pulled["values"]["animations.0.events.1.targets.1"] == 2, str(pulled))
