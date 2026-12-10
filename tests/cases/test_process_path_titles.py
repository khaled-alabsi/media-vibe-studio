"""A process path's step names stay inside their cards."""

from support import harness
from support.page_probe import TALL, WIDE, make_case, probe

DATA = {"steps": [{"id": "ask", "title": "Request"}, {"id": "approve", "title": "Approval", "note": "by amount"},
                  {"id": "order", "title": "Order"}, {"id": "paid", "title": "Paid"}],
        "branches": [{"id": "reject", "from": "approve", "title": "Rejected", "label": "no", "kind": "bad"}]}
SHOWN = [(1, {"action": "show", "targets": ["ask", "approve", "order", "paid"]}), (2, {"action": "show", "targets": ["reject"]})]
# by how many pixels each title reaches past the room its card's padding leaves
OVER_SCRIPT = """
  return [...document.querySelectorAll(".pp-card")].map((card) => {
    const style = getComputedStyle(card);
    const room = card.clientWidth - parseFloat(style.paddingLeft) - parseFloat(style.paddingRight);
    return Math.max(0, Math.round(card.querySelector(".pp-title").scrollWidth - room));
  });
"""


def test_a_step_name_never_runs_into_its_card_edge_defect():
    # Defect: in a tall video "Approval" filled its card from edge to edge. Fix: the names shrink together until each fits.
    cases = [make_case("process_path", DATA, SHOWN, OVER_SCRIPT, time=8.5, resolution=size) for size in (TALL, WIDE)]
    for frame_name, found in zip(("tall", "wide"), probe(cases)):
        if found is None:
            continue
        harness.check(f"every name fits inside its card, {frame_name} frame", len(found) == 5 and not any(found), str(found))
