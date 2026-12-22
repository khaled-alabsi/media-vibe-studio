"""The `tree` page keeps its words readable before it refuses a tree: long names take two lines and the levels move closer. A box let go in the
free room beside a sibling takes that place. Set `D2V_PAGES_UNDER_TEST` to a copy of the pages as they were to see each test fail on them."""

from support import harness
from support.page_probe import TALL, WIDE, make_case, probe, probe_results

KITCHEN = {"direction": "down", "root": {"id": "head", "label": "Head chef", "children": [
    {"id": "serve", "label": "Serving team", "children": [{"id": "wash", "label": "Dishwashing volunteers"}, {"id": "lead", "label": "Volunteer coordinator"}]},
    {"id": "prep", "label": "Prep team", "children": [{"id": "soup", "label": "Soup station"}]}]}}
SHOW_KITCHEN = [(1, {"action": "show", "targets": ["head", "serve", "prep", "wash", "lead", "soup"]})]


def _make_chain(depth: int) -> dict:
    node = {"id": f"n{depth}", "label": f"Step {depth}"}
    return {**node, "children": [_make_chain(depth + 1)]} if depth < 6 else node


SIZE_SCRIPT = """
  const list = [...document.querySelectorAll(".tree-label")];
  const zoom = (element) => element.getBoundingClientRect().width / element.offsetWidth;
  return {letter: Math.min(...list.map((element) => parseFloat(getComputedStyle(element).fontSize) * zoom(element))),
          words: list.map((element) => element.textContent.replace(/\\s+/g, " "))};
"""

# a box let go in the free room before, after and far under its siblings
BESIDE_SCRIPT = """
  const rectOf = (field) => document.querySelector(`.tree-label[data-field="${field}"]`).getBoundingClientRect();
  const [first, second] = [rectOf("root.children.0"), rectOf("root.children.1")];
  const read = (field, x, y) => window.D2V.readDrag(field, {dx: 0, dy: 0, x, y});
  const order = (answer) => answer && answer.root.children.map((child) => child.id);
  const middle = second.top + second.height / 2;
  return {before: order(read("root.children.1", first.left - 12, middle)), note: read("root.children.1", first.left - 12, middle)?.note,
          stays: read("root.children.1", second.right + 12, middle), far: read("root.children.1", first.left - 12, innerHeight - 4)};
"""


def test_a_small_tall_tree_with_long_names_is_drawn_defect():
    # Defect: six boxes with one long name were refused in a tall video, and no box was named. Fix: a long name takes two lines when the tree
    # would get too small.
    (found,) = probe([make_case("tree", KITCHEN, SHOW_KITCHEN, SIZE_SCRIPT, resolution=TALL)])
    if found:
        harness.check("every name is whole", "Dishwashing volunteers" in found["words"], str(found["words"]))
        harness.check("the words stay large enough for a phone", found["letter"] >= 28, str(found["letter"]))


def test_a_deep_wide_tree_keeps_readable_words_defect():
    # Defect: six levels in a wide video were drawn with words about 20 px high, with most of the picture empty. Fix: the levels move closer first.
    (found,) = probe([make_case("tree", {"direction": "down", "root": _make_chain(1)}, [(1, {"action": "show", "targets": [f"n{number}" for number in range(1, 7)]})],
                                SIZE_SCRIPT, resolution=WIDE)])
    if found:
        harness.check("the words of a deep tree are at least 28 px high", found["letter"] >= 28, str(found["letter"]))


def test_a_tree_too_large_names_its_longest_name_defect():
    # Defect: the refusal said "shorten the names" and not which one. Fix: it says the longest.
    wide_children = [{"id": f"c{number}", "label": f"Kitchen helper {number}", "children": [{"id": f"d{number}{place}", "label": f"Late shift group {place}"} for place in range(5)]}
                     for number in range(5)]
    wide_children[2]["children"][3]["label"] = "Dishwashing volunteers"
    (result,) = probe_results([make_case("tree", {"direction": "down", "root": {"id": "r", "label": "Kitchen", "children": wide_children}},
                                         [(1, {"action": "show", "targets": ["r"]})], "return 1;", resolution=TALL)])
    harness.check("the refusal names the longest name", "Dishwashing volunteers" in result.get("error", ""), str(result))


def test_a_box_let_go_beside_a_sibling_takes_that_place_defect():
    # Defect: a box pulled into the free room beside a sibling said "it cannot stand there". Fix: it takes that place in the order.
    (found,) = probe([make_case("tree", KITCHEN, SHOW_KITCHEN, BESIDE_SCRIPT, resolution=WIDE)])
    if found:
        harness.check("the second box let go before the first one comes first", found["before"] == ["prep", "serve"], str(found))
        harness.check("the note says where it went", found["note"] == "“Prep team” moved before “Serving team”", str(found["note"]))
        harness.check("a box let go where it already stands changes nothing", found["stays"] is None, str(found["stays"]))
        harness.check("a box let go far from its row changes nothing", found["far"] is None, str(found["far"]))
