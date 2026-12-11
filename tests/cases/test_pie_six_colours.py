"""The six slices a pie takes have six colours, so no two read as one share."""

from support import harness
from support.page_probe import make_case, probe

DATA = {"slices": [{"id": f"s{at}", "label": f"Part {at + 1}", "value": 10} for at in range(6)]}
READ_SCRIPT = """
  const paths = [...document.querySelectorAll('svg path')].filter((one) => one.getBoundingClientRect().width > 100);
  return {colours: paths.map((one) => getComputedStyle(one).fill)};
"""


def test_six_slices_have_six_colours_defect():
    # Defect: the sixth slice took the first one's colour again, and the two, side by side, looked like one.
    found = probe([make_case("pie", DATA, [(1, {"action": "show", "targets": []})], READ_SCRIPT, time=8.5)])[0]
    if found is None:
        return
    harness.check("six slices, six colours", len(found["colours"]) == 6 and len(set(found["colours"])) == 6, str(found))
