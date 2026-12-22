"""A duel in a tall video fills the screen: its halves reach both sides, and its bars are long enough to compare."""

from support import harness
from support.page_probe import TALL, make_case, probe

DATA = {"left": {"name": "Tea"}, "right": {"name": "A longer coffee name"},
        "rows": [{"id": "r", "label": "Caffeine per cup in mg", "left_value": 40, "right_value": 95,
                  "left_text": "40 mg", "right_text": "95 mg"},
                 {"id": "s", "label": "Cups a day", "left_value": 3, "right_value": 2}]}
SHOWN = [(1, {"action": "show"}), (2, {"action": "reveal"})]
# on the screen: how wide the two halves are together, the longest bar, and whether any name, bar or number lies on another
READ_SCRIPT = """
  const boxes = (selector) => [...document.querySelectorAll(selector)].map((element) => element.getBoundingClientRect());
  const halves = boxes(".dr-half");
  const things = [...boxes(".dr-label"), ...boxes(".dr-bar"), ...boxes(".dr-text")];
  const lies = (a, b) => a.left < b.right - 1 && b.left < a.right - 1 && a.top < b.bottom - 1 && b.top < a.bottom - 1;
  return {halves: Math.round(halves[1].right - halves[0].left),
          bar: Math.round(Math.max(...boxes(".dr-bar").map((box) => box.width))),
          covered: things.filter((a, at) => things.slice(at + 1).some((b) => lies(a, b))).length,
          outside: [...things, ...boxes(".dr-name")].filter((box) => box.left < 118 || box.right > 962).length};      // a phone's player cuts 120 px at each side
"""


def test_two_rows_use_the_height_of_a_tall_video_defect():
    # Defect: a tall duel of two rows ended at the middle of the screen, thin bars above an empty lower half.
    # Fix: few rows get more room each, thicker bars and larger words, and each name stays close above its bars.
    script = READ_SCRIPT.replace("return {", """return {
          lowest: Math.round(Math.max(...boxes(".dr-bar").map((box) => box.bottom))),
          gap: Math.round(boxes(".dr-bar")[0].top - boxes(".dr-label")[0].bottom), """)
    found = probe([make_case("duel_rows", DATA, SHOWN, script, time=8.5, resolution=TALL)])[0]
    if found is None:
        return
    harness.check("the last row stands well below the middle of the screen", found["lowest"] >= 1150, str(found))
    harness.check("a name stands close above its own bars", 0 <= found["gap"] <= 60, str(found))
    harness.check("no name, bar or number lies on another or past the screen", found["covered"] == 0 and found["outside"] == 0, str(found))


def test_two_rows_use_the_height_of_a_wide_video_defect():
    # Defect: a wide duel of two rows stood in the upper third, over an empty rest of the screen.
    # Fix: few rows get more room each, thicker bars and larger words.
    script = READ_SCRIPT.replace("return {", "return {lowest: Math.round(Math.max(...boxes('.dr-bar').map((box) => box.bottom))), ").replace("< 118", "< 0").replace("> 962", "> 1920")
    found = probe([make_case("duel_rows", DATA, SHOWN, script, time=8.5)])[0]
    if found is None:
        return
    harness.check("the last row stands below the middle of the screen", found["lowest"] >= 590, str(found))
    harness.check("no name, bar or number lies on another or past the screen", found["covered"] == 0 and found["outside"] == 0, str(found))


def test_fourteen_rows_in_a_tall_video_stay_readable_defect():
    # Defect: with the most rows a duel takes, the names and numbers were 20 px letters on a 1080 px wide screen.
    data = {"left": {"name": "Tea"}, "right": {"name": "Coffee"},
            "rows": [{"id": f"r{at}", "label": f"Measure number {at + 1}", "left_value": 40 + at, "right_value": 95 - at,
                      "left_text": f"{40 + at} mg", "right_text": f"{95 - at} mg"} for at in range(14)]}
    script = """
      const size = (selector) => Math.min(...[...document.querySelectorAll(selector)].map((one) => parseFloat(getComputedStyle(one).fontSize)));
    """ + READ_SCRIPT.replace("return {", "return {label: size('.dr-label'), number: size('.dr-text'), ")
    found = probe([make_case("duel_rows", data, SHOWN, script, time=8.5, resolution=TALL)])[0]
    if found is None:
        return
    harness.check("names and numbers have letters of 28 px or more", found["label"] >= 28 and found["number"] >= 28, str(found))
    harness.check("no name, bar or number lies on another or past the screen",
                  found["covered"] == 0 and found["outside"] == 0, str(found))


def test_a_tall_duel_fills_the_screen_defect():
    # Defect: a tall video shrank the wide layout into a narrow column with bars a few pixels long. Fix: the tall layout
    # puts each row's name above its bars.
    found = probe([make_case("duel_rows", DATA, SHOWN, READ_SCRIPT, time=8.5, resolution=TALL)])[0]
    if found is None:
        return
    harness.check("the halves reach both sides of the screen", found["halves"] >= 1078, str(found))
    harness.check("the longest bar is long enough to compare", found["bar"] >= 220, str(found))
    harness.check("no name, bar or number lies on another or past the screen",
                  found["covered"] == 0 and found["outside"] == 0, str(found))
