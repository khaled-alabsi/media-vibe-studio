"""A slice too small for one percent says so, instead of reading as nothing."""

from support import harness
from support.page_probe import make_case, probe

DATA = {"slices": [{"id": "big", "label": "Rent", "value": 100000}, {"id": "small", "label": "Gum", "value": 1}]}
READ_SCRIPT = "return {shares: [...document.querySelectorAll('.slice-label .share')].map((one) => one.textContent.trim())};"


def test_a_tiny_slice_reads_under_one_percent_defect():
    # Defect: one huge number made every other slice read "0%", as if it held nothing.
    found = probe([make_case("pie", DATA, [(1, {"action": "show", "targets": []})], READ_SCRIPT, time=8.5)])[0]
    if found is None:
        return
    harness.check("the small slice reads under one percent", found["shares"] == ["100%", "<1%"], str(found))
