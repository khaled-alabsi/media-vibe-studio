"""The `sankey` page marks each box (its bar and its name) and each band with its place in the scene's data (`nodes.2`,
`links.1`), so a tap on them opens that box or flow in the studio's form, and a box dragged onto another box adds a flow
between them. Set `D2V_PAGES_UNDER_TEST` to a copy of the pages as they were to see each test fail on them."""

from support import harness
from support.page_probe import TALL, WIDE, make_case, probe

BUDGET = {"nodes": [{"id": "pay", "name": "Salary"}, {"id": "rent", "name": "Rent"}, {"id": "food", "name": "Food"}, {"id": "save", "name": "Savings"}],
          "links": [{"from": "pay", "to": "rent", "value": 1200}, {"from": "pay", "to": "food", "value": 500}, {"from": "pay", "to": "save", "value": 300}],
          "unit": "EUR"}
EVENTS = [(1, {"action": "show"}), (2, {"action": "flow"})]

SCRIPT = """
  const fields = [...document.querySelectorAll("[data-field]")].map((element) => element.getAttribute("data-field"));
  const middleOf = (field) => {
    const box = document.querySelector(`rect[data-field="${field}"]`).getBoundingClientRect();
    return {x: box.left + box.width / 2, y: box.top + box.height / 2};
  };
  const drop = (field, onField) => {
    const from = middleOf(field);
    const to = middleOf(onField);
    return window.D2V.canDrag() ? window.D2V.readDrag(field, {dx: to.x - from.x, dy: to.y - from.y, x: to.x, y: to.y}) : "no drag";
  };
  const added = (values) => (values && values.links ? values.links.slice(3) : values);
  return {fields: [...new Set(fields)].sort(), rentToSave: added(drop("nodes.1", "nodes.3")), payToRent: drop("nodes.0", "nodes.2") && added(drop("nodes.0", "nodes.1")),
          rentToPay: added(drop("nodes.1", "nodes.0"))};
"""


def test_the_sankey_marks_its_boxes_and_bands_and_a_box_dragged_onto_another_adds_a_flow():
    for frame_name, found in zip(("wide", "tall"), probe([make_case("sankey", BUDGET, EVENTS, SCRIPT, time=6, resolution=frame) for frame in (WIDE, TALL)])):
        if not found:
            continue
        harness.check(f"each box and each band is marked with its place, {frame_name} frame",
                      found["fields"] == ["links.0", "links.1", "links.2", "nodes.0", "nodes.1", "nodes.2", "nodes.3"], str(found["fields"]))
        harness.check(f"Rent dragged onto Savings adds a flow as large as the smallest, {frame_name} frame",
                      found["rentToSave"] == [{"from": "rent", "to": "save", "value": 300}], str(found["rentToSave"]))
        harness.check(f"a second flow between Salary and Rent is not added, {frame_name} frame", found["payToRent"] is None, str(found["payToRent"]))
        harness.check(f"a flow back from Rent into Salary is not added, {frame_name} frame", found["rentToPay"] is None, str(found["rentToPay"]))
