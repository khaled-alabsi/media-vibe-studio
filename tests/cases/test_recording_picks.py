"""The tools that play a recording inside a drawing, in the studio: the recording, the words over it and each line is a thing of its own.
Set `D2V_PAGES_UNDER_TEST` to a copy of the pages as they were to see each test fail on them."""

from support import harness
from support.page_probe import TALL, WIDE, make_case, probe

FILM = "sample:screen-recording.mp4"
ARCADE = {"marquee": "Game night", "games": [{"id": "snake", "name": "Snake Rush", "src": FILM}, {"id": "long", "name": "Lighthouse Keeper II", "src": FILM}],
          "credit": {"lines": ["Made by", "Claude Haiku 5.5"], "effect": "type"}}
READ_ARCADE = """
  const read = (element) => [element.getAttribute("data-field"), element.getAttribute("data-field-text")];
  const sizeOf = (element) => parseFloat(getComputedStyle(element).fontSize) / parseFloat(getComputedStyle(document.querySelector(".am-machine")).width) * 1000;
  const inside = (outer, inner) => inner.getBoundingClientRect().right <= outer.getBoundingClientRect().right + 1;
  const [first, second] = [...document.querySelectorAll(".am-name")];
  return {films: [...document.querySelectorAll(".am-film")].map(read), lines: [...document.querySelectorAll(".am-credit-line")].map(read),
          sizes: [sizeOf(first), sizeOf(second)], fits: inside(document.querySelector(".am-glass"), second),
          sparkIndex: Number(getComputedStyle(document.querySelector(".am-spark")).zIndex) || 0, wordsIndex: Number(getComputedStyle(document.querySelector(".am-credit-line")).zIndex) || 0};
"""


def test_the_arcade_machine_marks_its_film_and_its_credit_lines_defect():
    # Defect: a click on the playing recording picked nothing, and the credit's lines were one thing. Fix: each is marked, the film with its own box.
    for frame_name, frame in (("wide", WIDE), ("tall", TALL)):
        found = probe([make_case("arcade_machine", ARCADE, [(1, {"action": "select", "targets": ["snake"]}), (2, {"action": "credits"})], READ_ARCADE, resolution=frame)])[0]
        harness.check(f"a film opens its recording, never the game's name, {frame_name}", found["films"] == [["games.0", "games.0.src"], ["games.1", "games.1.src"]], str(found["films"]))
        harness.check(f"each credit line is a thing of its own, {frame_name}", found["lines"] == [["credit.lines.0", "credit.lines.0"], ["credit.lines.1", "credit.lines.1"]], str(found["lines"]))
        harness.check(f"the sparks fly behind the words, {frame_name}", found["sparkIndex"] < found["wordsIndex"], str(found))


def test_one_long_name_leaves_the_other_names_large_defect():
    # Defect: a name of 20 letters made every name of the menu small. Fix: only the long name gets smaller letters.
    found = probe([make_case("arcade_machine", ARCADE, [(1, {"action": "show"})], READ_ARCADE)])[0]
    harness.check("the short name keeps its size", found["sizes"][0] > 38, str(found["sizes"]))
    harness.check("the long name is smaller and stays on the glass", found["sizes"][1] < found["sizes"][0] and found["fits"], str(found))
