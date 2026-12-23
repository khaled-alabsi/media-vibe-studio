"""Editing a linked list on the live view: each node drawn from the starting values carries the mark the studio picks it by
(`values.N`), a node dropped on another node's place gives the new order of the values, and the action menu speaks in
everyday words. Each page is read from its own picture in a wide and a tall frame. Set `D2V_PAGES_UNDER_TEST` to a copy of
the pages as they were to see each test fail on them."""

import json

import config
from support import harness
from support.page_probe import TALL, WIDE, make_case, probe

MARKS_SCRIPT = """
  return {
    nodes: [...document.querySelectorAll(".node")].map((element) => ({text: element.querySelector(".node-value").textContent,
      field: element.getAttribute("data-field"), textField: element.getAttribute("data-field-text"),
      left: element.getBoundingClientRect().left, top: element.getBoundingClientRect().top})),
    pieceCount: document.querySelectorAll("[data-piece]").length,
  };
"""

# a drop given as the studio gives it: the drag's end in the page's own pixels, at the centre of another node
DRAG_SCRIPT = """
  const centreOf = (field) => {
    const rect = document.querySelector(`.node[data-field="${field}"]`).getBoundingClientRect();
    return {x: rect.left + rect.width / 2, y: rect.top + rect.height / 2};
  };
  const dragOnto = (from, to) => window.D2V.readDrag(from, {dx: 0, dy: 0, ...centreOf(to)});
  return {
    canDrag: window.D2V.canDrag(),
    forwards: dragOnto("values.0", "values.2"),
    backwards: dragOnto("values.3", "values.1"),
    onItself: dragOnto("values.1", "values.1"),
    onEmptyRoom: window.D2V.readDrag("values.0", {dx: 0, dy: 0, x: 3, y: 3}),
  };
"""

LIST = {"values": [3, 7, 12, 20], "show_null": True}
SHOWN = [(1, {"action": "show"})]
INSERTED = [(1, {"action": "show"}), (2, {"action": "insert", "targets": [2, 9]})]


def read_both_frames(data, event_list, script, time=None):
    """Give me what the page reads in a wide frame and in a tall frame."""

    extra = {} if time is None else {"time": time}
    return probe([make_case("linked_list", data, event_list, script, resolution=frame, **extra) for frame in (WIDE, TALL)])


def test_each_starting_node_is_marked_with_its_place_in_the_values_defect():
    # Defect: the page marked nothing, so a tap on a node picked nothing. Fix: each node drawn from `values` is marked
    # `values.N`, its words too; a node an insert brings is no entry of `values` and carries the mark of its action.
    for frame_name, found in zip(("wide", "tall"), read_both_frames(LIST, INSERTED, MARKS_SCRIPT)):
        if not found:
            continue
        starting_list = [node for node in found["nodes"] if node["field"].startswith("values.")]
        marked = sorted(node["field"] for node in starting_list)
        harness.check(f"every starting node is marked once, {frame_name} frame", marked == ["values.0", "values.1", "values.2", "values.3"], str(found["nodes"]))
        harness.check(f"each mark names the value its node shows, {frame_name} frame",
                      all(str(LIST["values"][int(node["field"].split(".")[1])]) == node["text"] for node in starting_list), str(found["nodes"]))
        harness.check(f"a node's words carry its own place, {frame_name} frame", all(node["textField"] == node["field"] for node in starting_list), str(found["nodes"]))
        harness.check(f"the inserted node carries the mark of its action, {frame_name} frame",
                      [(node["text"], node["field"]) for node in found["nodes"] if node not in starting_list] == [("9", "animations.1.events.0")], str(found["nodes"]))
        harness.check(f"the page does not use data-piece, {frame_name} frame", found["pieceCount"] == 0, str(found["pieceCount"]))


def test_a_node_dropped_on_another_node_gives_the_new_order_defect():
    # Defect: the order changed only by retyping the values. Fix: a node dropped on another node's place moves there.
    for frame_name, found in zip(("wide", "tall"), read_both_frames(LIST, SHOWN, DRAG_SCRIPT)):
        if not found:
            continue
        harness.check(f"the page offers a drag, {frame_name} frame", found["canDrag"] is True, str(found))
        harness.check(f"the first node dropped on the third gives 7, 12, 3, 20, {frame_name} frame",
                      found["forwards"] == {"values": [7, 12, 3, 20]}, str(found["forwards"]))
        harness.check(f"the last node dropped on the second gives 3, 20, 7, 12, {frame_name} frame",
                      found["backwards"] == {"values": [3, 20, 7, 12]}, str(found["backwards"]))
        harness.check(f"a node dropped on itself writes nothing, {frame_name} frame", found["onItself"] is None, str(found["onItself"]))
        harness.check(f"a node dropped on empty room writes nothing, {frame_name} frame", found["onEmptyRoom"] is None, str(found["onEmptyRoom"]))


def test_a_drag_is_refused_once_an_insert_has_moved_the_nodes():
    # after an insert the drawn order is no longer the order of `values`, so a drop there would name the wrong place
    for frame_name, found in zip(("wide", "tall"), read_both_frames(LIST, INSERTED, DRAG_SCRIPT)):
        if not found:
            continue
        harness.check(f"a drag after an insert writes nothing, {frame_name} frame", found["forwards"] is None, str(found["forwards"]))


def test_the_linked_list_actions_have_everyday_titles():
    contract = json.loads((config.WEB_TEMPLATES_DIR / "linked_list.contract.json").read_text(encoding="utf-8"))
    titles = {name: action.get("menu_title", "") for name, action in contract["actions"].items()}
    harness.check("every linked list action has a menu title in everyday words", all(title and "_" not in title for title in titles.values()), str(titles))
    harness.check("the menu titles differ", len(set(titles.values())) == len(titles), str(titles))
