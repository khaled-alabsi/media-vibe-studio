"""The `split_title` page: its halves fill the whole screen, wide and tall, and each half is picked by a click and coloured from there. Set
`D2V_PAGES_UNDER_TEST` to a copy of the pages as they were to see each test fail on them."""

from support import harness
from support.page_probe import STROKES, TALL, WIDE, make_case, probe, rgb

CARD = {"part": "Part 2", "title": "Bread at night", "line": "What the bakers do while the town sleeps"}
SHOW = [(1, {"action": "show"})]
# the edge of the two halves together, the band's words, and what a click near each half's outer corner lands on
SCRIPT = """
  const [left, right] = [".is-left", ".is-right"].map((name) => document.querySelector(name).getBoundingClientRect());
  const title = document.querySelector(".st-title").getBoundingClientRect();
  const pick = (x, y) => document.elementFromPoint(x, y)?.closest("[data-field]")?.getAttribute("data-field") ?? "nothing";
  return {edges: [left.left, Math.min(left.top, right.top), right.right, Math.max(left.bottom, right.bottom)].map(Math.round),
          titleEdges: [title.left, title.right].map(Math.round),
          picked: [pick(40, 60), pick(innerWidth - 40, innerHeight - 60)],
          colours: [".is-left", ".is-right"].map((name) => getComputedStyle(document.querySelector(name)).backgroundColor)};
"""


def test_the_two_halves_reach_every_edge_of_the_screen_defect():
    # Defect: in a tall video the two halves stood in the middle of the screen, with the look's page empty above and below them.
    # Fix: the halves are drawn on the whole screen, and the band with the words stays where nothing covers it.
    for frame_name, frame, found in zip(("wide", "tall"), (WIDE, TALL), probe([make_case("split_title", CARD, SHOW, SCRIPT, resolution=frame) for frame in (WIDE, TALL)])):
        if found:
            harness.check(f"the halves reach every edge, {frame_name} frame", found["edges"] == [0, 0, *frame], str(found["edges"]))
            harness.check(f"the title stays on the screen, {frame_name} frame", 0 <= found["titleEdges"][0] < found["titleEdges"][1] <= frame[0], str(found["titleEdges"]))


def test_a_click_on_a_half_picks_its_colour_defect():
    # Defect: a click on a half did nothing, and its colours were folded away in the form. Fix: a half is marked with its colour's box, which
    # takes the look's own colours by name.
    named = {**CARD, "left_colour": "success", "right_colour": "#112233"}
    for found in probe([make_case("split_title", named, SHOW, SCRIPT)]):
        if found:
            harness.check("a click on each half picks its colour", found["picked"] == ["left_colour", "right_colour"], str(found["picked"]))
            harness.check("a half takes a colour of the look by its name, or one of its own", found["colours"] == [rgb(STROKES["success"]), "rgb(17, 34, 51)"], str(found["colours"]))
