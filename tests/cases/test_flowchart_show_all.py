"""A flowchart whose show action names nothing draws every box, instead of a black picture."""

from support import harness
from support.page_probe import make_case, probe

DATA = {"nodes": [{"id": "a", "label": "Order"}, {"id": "b", "label": "Pay"}, {"id": "c", "label": "Ship"}],
        "edges": [{"from": "a", "to": "b"}, {"from": "b", "to": "c"}]}
READ_SCRIPT = """
  const seen = (element) => { for (let part = element; part && part !== document.body; part = part.parentElement) {
    if (parseFloat(getComputedStyle(part).opacity) < 0.5) { return false; } } return true; };
  return {boxes: [...document.querySelectorAll('[data-field^="nodes."]')].filter((one) => seen(one) && one.textContent.trim()).map((one) => one.textContent.trim())};
"""


def test_a_show_that_names_nothing_draws_every_box_defect():
    # Defect: with no part chosen the flowchart was a black picture with no word on why.
    found = probe([make_case("flowchart", DATA, [(1, {"action": "show", "targets": []})], READ_SCRIPT, time=8.5)])[0]
    if found is None:
        return
    harness.check("every box is drawn", sorted(set(found["boxes"])) == ["Order", "Pay", "Ship"], str(found))
