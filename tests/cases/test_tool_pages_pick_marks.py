"""Every thing a scene tool page draws carries the mark the studio picks it by (set with the kit's `markField`): `data-field`
(the path of the item in the scene's data, list numbers counted from 0) on the element that draws the whole item and on the
element that holds its words, and `data-field-text` on the element that holds the item's own words. Each page is read from its own picture in a wide and in a tall frame. Set `D2V_PAGES_UNDER_TEST` to a copy
of the pages as they were to see each test fail on them."""

from support import harness
from support.page_probe import TALL, WIDE, make_case, probe

MARKS_SCRIPT = """
  const sizeOf = (element) => {
    const rect = element.getBoundingClientRect();
    return {width: rect.width, height: rect.height};
  };
  // a row may open the words it holds (the ground of a terminal's line): the words themselves are the innermost mark of their box
  const isInnermost = (element) => ![...element.querySelectorAll("[data-field-text]")].some((inner) => inner.getAttribute("data-field-text") === element.getAttribute("data-field-text"));
  return {
    fields:[...document.querySelectorAll("[data-field]")].map((element) => ({path: element.getAttribute("data-field"), ...sizeOf(element)})),
    texts: [...document.querySelectorAll("[data-field-text]")].filter(isInnermost).map((element) => ({path: element.getAttribute("data-field-text"), text: element.textContent,
                                                                                   item: element.getAttribute("data-field")})),
    pieceCount: document.querySelectorAll("[data-piece]").length,
  };
"""

FUNCTION_PLOT = {"x_range": [-3, 3], "curves": [{"id": "a", "label": "f", "formula": "x^2"},
                                                {"id": "b", "label": "g", "formula": "sin(x)", "formula_text": "sin x"}]}
FUNCTION_PLOT_EVENTS = [(1, {"action": "draw", "targets": ["a", "b"]}), (2, {"action": "formula", "targets": ["a", "b"]})]

TREE = {"direction": "down",
        "root": {"id": "root", "label": "Root",
                 "children": [{"id": "a", "label": "Left", "children": [{"id": "c", "label": "Leaf"}]},
                              {"id": "b", "label": "Right", "note": "a note"}]}}
TREE_EVENTS = [(1, {"action": "show", "targets": ["root", "a", "b", "c"]})]

STATE_MACHINE = {"direction": "right",
                 "states": [{"id": "idle", "label": "Idle", "kind": "start"}, {"id": "busy", "label": "Busy"},
                            {"id": "done", "label": "Done", "kind": "end"}],
                 "transitions": [{"from": "idle", "to": "busy", "event": "go"}, {"from": "busy", "to": "done", "event": "finish"},
                                 {"from": "busy", "to": "idle", "event": "stop"}]}
STATE_MACHINE_EVENTS = [(1, {"action": "show", "targets": ["idle", "busy", "done", "idle->busy", "busy->done", "busy->idle"]})]

GANTT = {"span": 10, "unit": "day",
         "tasks": [{"id": "t1", "name": "Design", "start": 0, "length": 3},
                   {"id": "t2", "name": "Build", "start": 3, "length": 4, "after": ["t1"]},
                   {"id": "t3", "name": "Test", "start": 7, "length": 2, "after": ["t2"]}]}
GANTT_EVENTS = [(1, {"action": "show"}), (2, {"action": "grow"})]

TERMINAL = {"title": "bash", "prompt": "$",
            "lines": [{"id": "l1", "kind": "command", "text": "ls -la"}, {"id": "l2", "kind": "output", "text": "total 8"},
                      {"id": "l3", "kind": "error", "text": "no such file"}]}
TERMINAL_EVENTS = [(1, {"action": "type", "targets": ["l1", "l2", "l3"]})]


def read_both_frames(template, data, event_list):
    """Give me what the page of `template` marks, in a wide frame and in a tall frame (None for a frame whose page failed)."""

    return probe([make_case(template, data, event_list, MARKS_SCRIPT, resolution=frame) for frame in (WIDE, TALL)])


def check_marks(template, found_list, expected_field_list, expected_text_dict, ignore_text_list=()):
    """Every expected item is marked, no other item is, every marked element has a box, and every expected text sits on one
    element that also names its item (the item's path is the text's path without its last part)."""

    for frame_name, found in zip(("wide", "tall"), found_list):
        if not found:
            continue
        field_list = sorted({entry["path"] for entry in found["fields"]})
        harness.check(f"the {template} page marks every item and no other, {frame_name} frame",
                      field_list == sorted(expected_field_list), f"marked {field_list}, wanted {sorted(expected_field_list)}")
        harness.check(f"each {template} text names its item, {frame_name} frame",
                      all(entry["item"] == entry["path"].rsplit(".", 1)[0] for entry in found["texts"]), str(found["texts"]))
        harness.check(f"every marked {template} item has a box, {frame_name} frame",
                      all(entry["width"] > 0 and entry["height"] > 0 for entry in found["fields"]), str(found["fields"]))
        text_dict = {}
        for entry in found["texts"]:
            word_list = text_dict.setdefault(entry["path"], [])
            if entry["text"].strip():                        # a line's see-through strip names the words' box and holds none
                word_list.append(entry["text"])
        harness.check(f"each {template} text is marked on one element, {frame_name} frame",
                      sorted(text_dict) == sorted(expected_text_dict) and all(len(text_list) == 1 for text_list in text_dict.values()),
                      f"marked {sorted(text_dict)}, wanted {sorted(expected_text_dict)}")
        for path, wanted in expected_text_dict.items():
            held = next(iter(text_dict.get(path, [])), "")
            harness.check(f"the {template} text {path} holds the item's words, {frame_name} frame",
                          held == wanted if path not in ignore_text_list else wanted in held, f"held {held!r}, wanted {wanted!r}")
        harness.check(f"the {template} page does not use data-piece, {frame_name} frame", found["pieceCount"] == 0, str(found["pieceCount"]))


def test_a_function_plot_marks_each_curve_and_its_words():
    found_list = read_both_frames("function_plot", FUNCTION_PLOT, FUNCTION_PLOT_EVENTS)
    check_marks("function_plot", found_list, ["curves.0", "curves.1"],
                {"curves.0.label": "f", "curves.1.label": "g", "curves.0.formula": " = x²", "curves.1.formula_text": " = sin x"},
                ignore_text_list=("curves.0.formula", "curves.1.formula_text"))


def test_a_tree_marks_each_node_and_its_words():
    found_list = read_both_frames("tree", TREE, TREE_EVENTS)
    check_marks("tree", found_list, ["root", "root.children.0", "root.children.0.children.0", "root.children.1"],
                {"root.label": "Root", "root.children.0.label": "Left", "root.children.0.children.0.label": "Leaf",
                 "root.children.1.label": "Right", "root.children.1.note": "a note"})


def test_a_state_machine_marks_each_state_and_each_move():
    found_list = read_both_frames("state_machine", STATE_MACHINE, STATE_MACHINE_EVENTS)
    check_marks("state_machine", found_list, ["states.0", "states.1", "states.2", "transitions.0", "transitions.1", "transitions.2"],
                {"states.0.label": "Idle", "states.1.label": "Busy", "states.2.label": "Done",
                 "transitions.0.event": "go", "transitions.1.event": "finish", "transitions.2.event": "stop"})


def test_a_gantt_marks_each_task_and_its_name():
    found_list = read_both_frames("gantt", GANTT, GANTT_EVENTS)
    check_marks("gantt", found_list, ["tasks.0", "tasks.1", "tasks.2"],
                {"tasks.0.name": "Design", "tasks.1.name": "Build", "tasks.2.name": "Test"})


def test_a_terminal_marks_each_line_and_its_words():
    found_list = read_both_frames("terminal", TERMINAL, TERMINAL_EVENTS)
    check_marks("terminal", found_list, ["lines.0", "lines.1", "lines.2"],
                {"lines.0.text": "ls -la", "lines.1.text": "total 8", "lines.2.text": "no such file"})
