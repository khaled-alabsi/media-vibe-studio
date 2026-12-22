"""Each line of the `chapter` card has a size of its own: a word too wide for the card makes its own line smaller, never the others."""

from support import harness
from support.page_probe import TALL, WIDE, make_case, probe

EVENTS = [(1, {"action": "show", "targets": ["card"]}), (2, {"action": "show", "targets": ["subtitle"]})]
SHORT = {"label": "Part 2", "title": "Bread", "subtitle": "how dough rises"}
LONG_WORD = "Donaudampfschifffahrtsgesell"

SIZE_SCRIPT = """
  const read = (name) => {
    const element = document.querySelector(`.chapter-${name}`);
    return {size: Math.round(parseFloat(getComputedStyle(element).fontSize)), isWhole: element.scrollWidth <= element.clientWidth, right: element.getBoundingClientRect().right};
  };
  return {label: read("label"), title: read("title"), subtitle: read("subtitle")};
"""


def test_a_long_word_makes_only_its_own_line_smaller_defect():
    # Defect: in a tall video one long word in the title made the label and the line under it as small as itself. Fix: each line shrinks alone.
    for frame_name, frame in (("tall", TALL), ("wide", WIDE)):
        short, long = probe([make_case("chapter", data, EVENTS, SIZE_SCRIPT, time=6, resolution=frame) for data in (SHORT, {**SHORT, "title": LONG_WORD})])
        if not short or not long:
            continue
        harness.check(f"{frame_name}: the long title stands whole on its card", long["title"]["isWhole"] and long["title"]["right"] <= frame[0], str(long["title"]))
        for name in ("label", "subtitle"):
            harness.check(f"{frame_name}: the {name} keeps its size", long[name]["size"] == short[name]["size"], f"{short[name]} {long[name]}")


def test_a_long_word_under_the_title_leaves_the_title_large_defect():
    # Defect: the line under the title let a long word out of the card. Fix: it shrinks by itself, and the title stays as large.
    short, long = probe([make_case("chapter", data, EVENTS, SIZE_SCRIPT, time=6, resolution=TALL) for data in (SHORT, {**SHORT, "subtitle": LONG_WORD * 2})])
    if not short or not long:
        return
    harness.check("the line stands whole", long["subtitle"]["isWhole"], str(long["subtitle"]))
    harness.check("the title keeps its size", long["title"]["size"] == short["title"]["size"], f"{short['title']} {long['title']}")
