"""A duel's row names stand on the middle line whatever their length, so a name never covers a side's bar or number."""

from support import harness
from support.page_probe import TALL, WIDE, make_case, probe

DATA = {"left": {"name": "Tea"}, "right": {"name": "Coffee"},
        "rows": [{"id": "r", "label": "Caffeine per cup in mg", "left_value": 40, "right_value": 95},
                 {"id": "s", "label": "Cups a day", "left_value": 3, "right_value": 2},
                 {"id": "t", "label": "Price", "left_value": 30, "right_value": 50}]}
SHOWN = [(1, {"action": "show"}), (2, {"action": "reveal"})]
# how far each row name's middle is from the frame's middle line
OFF_SCRIPT = """
  const middle = document.documentElement.clientWidth / 2;
  return [...document.querySelectorAll(".dr-label")].map((label) => {
    const box = label.getBoundingClientRect();
    return Math.round(box.left + box.width / 2 - middle);
  });
"""


def test_every_row_name_of_a_duel_stands_on_the_middle_line_defect():
    # Defect: a name of some widths ("Cups a day") stood with its left edge on the middle line and covered the right side's
    # bar and number: the animation read the name's own centring as pixels and wrote over it. Fix: the page centres it itself.
    cases = [make_case("duel_rows", DATA, SHOWN, OFF_SCRIPT, time=8.5, resolution=size) for size in (WIDE, TALL)]
    for frame_name, found in zip(("wide", "tall"), probe(cases)):
        if found is None:
            continue
        harness.check(f"every row name is centred on the middle line, {frame_name} frame",
                      len(found) == 3 and all(abs(off) <= 2 for off in found), str(found))
