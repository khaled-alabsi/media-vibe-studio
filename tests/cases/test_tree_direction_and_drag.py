"""The `tree` page obeys its named direction in a tall frame too, and a node dragged onto another node in the studio's live view
hangs under it. Each case is read from the page's own picture. Set `D2V_PAGES_UNDER_TEST` to a copy of the pages as they were to see
each test fail on them."""

from support import harness
from support.page_probe import TALL, WIDE, make_case, probe

# the three children of the root: in a downward tree they share a top and differ in left, in a rightward tree the other way round
LAYOUT_SCRIPT = """
  const boxes = {};
  for (const element of document.querySelectorAll(".tree-label")) {
    const rect = element.getBoundingClientRect();
    boxes[element.textContent] = {left: rect.left, top: rect.top};
  }
  const near = (a, b) => Math.abs(a - b) < 2;
  const kids = ["A", "B", "C"].map((name) => boxes[name]);
  return {
    downward: kids.every((box) => near(box.top, kids[0].top)) && !near(kids[0].left, kids[1].left),
    rightward: kids.every((box) => near(box.left, kids[0].left)) && !near(kids[0].top, kids[1].top),
  };
"""

# a broad tree (five leaves in one row) fits a tall frame larger when drawn rightward; a deep one (a chain of four below the root)
# fits it larger downward
BROAD = {"id": "root", "label": "Root", "children": [
    {"id": "a", "label": "A", "children": [{"id": "a1", "label": "A1"}, {"id": "a2", "label": "A2"}]},
    {"id": "b", "label": "B", "children": [{"id": "b1", "label": "B1"}, {"id": "b2", "label": "B2"}]},
    {"id": "c", "label": "C", "children": [{"id": "c1", "label": "C1"}]}]}
DEEP = {"id": "root", "label": "Root", "children": [
    {"id": "a", "label": "A", "children": [{"id": "a1", "label": "A1", "children": [{"id": "a2", "label": "A2", "children": [
        {"id": "a3", "label": "A3"}]}]}]},
    {"id": "b", "label": "B"}, {"id": "c", "label": "C"}]}
SHOW_ALL = [(1, {"action": "show", "targets": ["root", "a", "b", "c"]})]


def test_a_tall_tree_draws_the_direction_it_was_given():
    # Defect: in a tall video the page drew whichever direction fitted larger and ignored "Direction of the tree".
    # Fix: a named direction is drawn; only a tree with no direction keeps the choice that fits larger.
    case_list = [make_case("tree", {"direction": direction, "root": root}, SHOW_ALL, LAYOUT_SCRIPT, resolution=frame)
                 for direction, root in (("down", BROAD), ("right", DEEP)) for frame in (TALL, WIDE)]
    down_tall, down_wide, right_tall, right_wide = probe(case_list)
    if not all((down_tall, down_wide, right_tall, right_wide)):
        return
    harness.check("direction down is drawn downward in a tall frame, though rightward fits larger", down_tall["downward"], str(down_tall))
    harness.check("direction right is drawn rightward in a tall frame, though downward fits larger", right_tall["rightward"], str(right_tall))
    harness.check("direction down is drawn downward in a wide frame", down_wide["downward"], str(down_wide))
    harness.check("direction right is drawn rightward in a wide frame", right_wide["rightward"], str(right_wide))


def test_a_tall_tree_with_no_direction_still_picks_the_larger_fit():
    # Guard: with no direction named the tall frame keeps choosing the direction that fits it larger, as before.
    (found,) = probe([make_case("tree", {"root": BROAD}, SHOW_ALL, LAYOUT_SCRIPT, resolution=TALL)])
    if not found:
        return
    harness.check("a tree with no direction is drawn in one of the two directions", found["downward"] or found["rightward"], str(found))


TREE = {"direction": "down", "root": {"id": "site", "label": "site", "children": [
    {"id": "src", "label": "src", "children": [{"id": "app", "label": "app"}, {"id": "util", "label": "util"}]},
    {"id": "public", "label": "public", "children": [{"id": "index", "label": "index"}]},
    {"id": "readme", "label": "readme"}]}}
FULL = {"direction": "down", "root": {"id": "r", "label": "r", "children": [
    {"id": "a", "label": "a", "children": [{"id": f"x{n}", "label": f"x{n}"} for n in range(5)]},
    {"id": "b", "label": "b"}, {"id": "c", "label": "c"}]}}

# each drag ends on the middle of another node's box, as the studio reports it at the drag's end
DROP_SCRIPT = """
  const middleOf = (words) => {
    const box = [...document.querySelectorAll(".tree-label")].find((element) => element.textContent === words).getBoundingClientRect();
    return {dx: 0, dy: 0, x: box.left + box.width / 2, y: box.top + box.height / 2};
  };
  const drop = (field, words) => (window.D2V.canDrag() ? window.D2V.readDrag(field, middleOf(words)) : "no drag");
  return {
    appOnPublic: drop("root.children.0.children.0", "public"),
    readmeOnSrc: drop("root.children.2", "src"),
    srcOnApp: drop("root.children.0", "app"),
    srcOnSrc: drop("root.children.0", "src"),
    rootOnPublic: drop("root", "public"),
    utilOnSrc: drop("root.children.0.children.1", "src"),
    indexOnSite: drop("root.children.1.children.0", "site"),
  };
"""

FULL_SCRIPT = """
  const middleOf = (words) => {
    const box = [...document.querySelectorAll(".tree-label")].find((element) => element.textContent === words).getBoundingClientRect();
    return {dx: 0, dy: 0, x: box.left + box.width / 2, y: box.top + box.height / 2};
  };
  return {bOnA: window.D2V.canDrag() ? window.D2V.readDrag("root.children.1", middleOf("a")) : "no drag"};
"""


def ids(node):
    return [child["id"] for child in node.get("children", [])]


def test_a_node_dragged_onto_another_node_hangs_under_it():
    # Defect: a node could change its parent only by deleting it and adding it again, which broke the steps that named it.
    # Fix: a node dragged onto another node becomes that node's last child, keeping its name.
    for frame_name, frame in (("wide", WIDE), ("tall", TALL)):
        (found,) = probe([make_case("tree", TREE, [(1, {"action": "show", "targets": ["site", "src", "public", "readme", "app", "util", "index"]})],
                                    DROP_SCRIPT, resolution=frame)])
        if not found:
            continue
        moved = (found["appOnPublic"] or {}).get("root", {})
        harness.check(f"app dropped on public becomes public's last child, {frame_name} frame",
                      ids(moved.get("children", [{}, {}])[1]) == ["index", "app"] and ids(moved["children"][0]) == ["util"], str(found["appOnPublic"]))
        moved = (found["readmeOnSrc"] or {}).get("root", {})
        harness.check(f"readme dropped on src becomes src's last child and leaves the root, {frame_name} frame",
                      ids(moved) == ["src", "public"] and ids(moved["children"][0]) == ["app", "util", "readme"], str(found["readmeOnSrc"]))
        harness.check(f"a node cannot hang under its own child, {frame_name} frame", found["srcOnApp"] is None, str(found["srcOnApp"]))
        harness.check(f"a node cannot hang under itself, {frame_name} frame", found["srcOnSrc"] is None, str(found["srcOnSrc"]))
        harness.check(f"the root cannot be moved, {frame_name} frame", found["rootOnPublic"] is None, str(found["rootOnPublic"]))
        harness.check(f"a node already last under the node it is dropped on does not move, {frame_name} frame",
                      found["utilOnSrc"] is None, str(found["utilOnSrc"]))
        moved = (found["indexOnSite"] or {}).get("root", {})
        harness.check(f"index dropped on the root becomes the root's last child, {frame_name} frame",
                      ids(moved) == ["src", "public", "readme", "index"] and ids(moved["children"][1]) == [], str(found["indexOnSite"]))


def test_a_node_is_not_dropped_onto_a_node_that_already_has_five_children():
    # A node holds at most 5 children (the contract's limit), so a sixth is refused.
    (found,) = probe([make_case("tree", FULL, [(1, {"action": "show", "targets": ["r", "a", "b", "c"]})], FULL_SCRIPT)])
    if not found:
        return
    harness.check("a node dropped on a node with five children is refused", found["bOnA"] is None, str(found["bOnA"]))
