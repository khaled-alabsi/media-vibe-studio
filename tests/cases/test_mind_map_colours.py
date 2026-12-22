"""The `mind_map` page draws a branch and its smaller branches in the colour the branch names, and keeps room between a lit idea and its
neighbours. Set `D2V_PAGES_UNDER_TEST` to a copy of the pages as they were to see each test fail on them."""

from support import harness
from support.page_probe import STROKES, WIDE, make_case, probe, rgb

SLEEP = {"centre": {"id": "sleep", "label": "Better sleep", "children": [
    {"id": "light", "label": "Morning light", "colour": "warning", "children": []},
    {"id": "coffee", "label": "Caffeine", "children": [{"id": "noon", "label": "Before noon"}]},
    {"id": "screen", "label": "Screens at night", "colour": "#aa3366", "children": [{"id": "clicks", "label": "clicks"}, {"id": "open", "label": "Open curtains"}]},
    {"id": "cool", "label": "Cool bedroom", "children": [{"id": "deg", "label": "18 degrees"}]}]}}
EVENTS = [(1, {"action": "show", "targets": ["sleep", "light", "coffee", "screen", "cool", "noon", "clicks", "open", "deg"]}), (2, {"action": "highlight", "targets": ["screen"]})]
SCRIPT = """
  const list = [...document.querySelectorAll(".mind-label")];
  const boxes = list.map((element) => element.getBoundingClientRect());
  const touching = [];
  boxes.forEach((a, first) => boxes.slice(first + 1).forEach((b, after) => {
    const [gapX, gapY] = [Math.max(a.left, b.left) - Math.min(a.right, b.right), Math.max(a.top, b.top) - Math.min(a.bottom, b.bottom)];
    if (Math.max(gapX, gapY) < 12) { touching.push([list[first].textContent, list[first + 1 + after].textContent, Math.round(Math.max(gapX, gapY))]); }
  }));
  return {touching, colours: Object.fromEntries(list.map((element) => [element.textContent, getComputedStyle(element).borderTopColor]))};
"""


def test_a_branch_takes_its_own_colour_and_a_lit_one_keeps_clear_defect():
    # Defect: a branch had no colour of its own, and a lit idea, drawn larger, lay on the smaller branch beside it. Fix: a branch names its
    # colour, its smaller branches take it, and the ideas of a wide map stand further apart.
    (found,) = probe([make_case("mind_map", SLEEP, EVENTS, SCRIPT, resolution=WIDE)])
    if found:
        harness.check("a branch is drawn in the colour it names", found["colours"]["Morning light"] == rgb(STROKES["warning"]), str(found["colours"]))
        harness.check("a smaller branch takes its branch's own colour", found["colours"]["Open curtains"] == "rgb(170, 51, 102)", str(found["colours"]))
        harness.check("a branch with no colour keeps the one of its place", found["colours"]["Caffeine"] == rgb(STROKES["secondary"]), str(found["colours"]))
        harness.check("no idea touches another while one is lit", found["touching"] == [], str(found["touching"]))
