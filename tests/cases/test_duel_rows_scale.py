"""A duel's rows of different units are each drawn to their own scale; rows of one unit share theirs."""

from support import harness
from support.page_probe import WIDE, make_case, probe

DATA = {"left": {"name": "Tea"}, "right": {"name": "Coffee"},
        "rows": [{"id": "a", "label": "Caffeine", "left_value": 40, "right_value": 100, "left_text": "40 mg", "right_text": "100 mg"},
                 {"id": "b", "label": "Cups a day", "left_value": 4, "right_value": 2},
                 {"id": "c", "label": "Tannin", "left_value": 25, "right_value": 50, "left_text": "25 mg", "right_text": "50 mg"}]}
SHOWN = [(1, {"action": "show"}), (2, {"action": "reveal"})]
# every bar's drawn width, row by row, left then right
WIDTHS_SCRIPT = """return [...document.querySelectorAll(".dr-bar, .dr-solid")].map((bar) => parseFloat(bar.style.width));"""


def test_rows_of_another_unit_are_not_drawn_as_slivers_defect():
    # Defect: every row shared one scale, so "4 cups" beside "100 mg" was a bar a few pixels long. Fix: rows whose words
    # name the same unit share a scale, and each other unit has its own.
    cases = [make_case("duel_rows", {**DATA, **look}, SHOWN, WIDTHS_SCRIPT, time=8.5, resolution=WIDE)
             for look in ({}, {"look": "plain"})]
    for look, widths in zip(("split", "plain"), probe(cases)):
        if widths is None:
            continue
        full = widths[1]
        shares = [round(width / full, 2) for width in widths]
        harness.check(f"each unit's largest value is a full bar and rows of one unit keep their proportion, {look} look",
                      shares == [0.4, 1.0, 1.0, 0.5, 0.25, 0.5], str(shares))
