"""What a teacher can set on the tree: each setting is read from the page's own picture, so a setting the page ignores
fails here. Set `D2V_PAGES_UNDER_TEST` to a copy of the pages as they were to see each test fail on them."""

from support import harness
from support.page_probe import ACCENT, CROSS, STROKES, make_case, probe, rgb

TREE_SCRIPT = """
  const px = (value) => parseFloat(value);
  const boxes = [...document.querySelectorAll("#stage > .tree-label")].map((element) => {
    const rect = element.getBoundingClientRect();
    const style = getComputedStyle(element);
    return {text: element.textContent, left: rect.left, top: rect.top, width: rect.width, height: rect.height,
            fontSize: px(style.fontSize), radius: px(style.borderTopLeftRadius), border: px(style.borderTopWidth),
            borderColour: style.borderTopColor, background: style.backgroundColor, colour: style.color, opacity: px(style.opacity),
            childFonts: [...element.children].map((child) => px(getComputedStyle(child).fontSize))};
  });
  const branches = [...document.querySelectorAll("#stage > svg > path")].map((path) => ({d: path.getAttribute("d"), width: path.getAttribute("stroke-width")}));
  const circles = [...document.querySelectorAll("#stage > svg > circle")].map((circle) => ({r: circle.getAttribute("r"), fill: circle.getAttribute("fill")}));
  return {boxes, branches, circles};
"""

TREE = {"direction": "down",
        "root": {"id": "root", "label": "Root",
                 "children": [{"id": "a", "label": "Left"}, {"id": "b", "label": "Right"}]}}
EVENTS = [(1, {"action": "show", "targets": ["root", "a", "b"]}), (3, {"action": "walk", "targets": ["root", "b"]})]


def read(data, time=None):
    return make_case("tree", data, EVENTS, TREE_SCRIPT, **({"time": time} if time else {}))


def test_a_tree_with_no_setting_is_drawn_as_it_always_was_defect():
    # Defect guard: the new settings must not change a tree that names none of them.
    (found,) = probe([read(TREE)])
    if not found:
        return
    root = found["boxes"][0]
    harness.check("a node is a box with 14 px round corners and a 3 px outline", root["radius"] == 14 and root["border"] == 3, str(root))
    harness.check("a branch is a curved line 3 px wide", all("C" in branch["d"] and branch["width"] == "3" for branch in found["branches"]), str(found["branches"]))
    harness.check("the dot is 13 px in the highlight colour", found["circles"] == [{"r": "13", "fill": ACCENT}], str(found["circles"]))
    harness.check("a walked-to node is lit in the highlight colour", found["boxes"][2]["borderColour"] == rgb(ACCENT), str(found["boxes"][2]))


def test_the_tree_node_look_changes_the_boxes_defect():
    # Defect: every node was one rounded box with a fixed outline. Fix: `look.node_shape` (rounded, pill, square, plain)
    # and `look.line_width` (thin, normal, thick).
    case_list = [read({**TREE, "look": look}) for look in ({"node_shape": "pill"}, {"node_shape": "square"}, {"node_shape": "plain"},
                                                           {"line_width": "thin"}, {"line_width": "thick"})]
    pill, square, plain, thin, thick = probe(case_list)
    if not all((pill, square, plain, thin, thick)):
        return
    harness.check("a pill's ends are fully round", pill["boxes"][0]["radius"] >= pill["boxes"][0]["height"] / 2, str(pill["boxes"][0]))
    harness.check("a square node has square corners", square["boxes"][0]["radius"] == 0, str(square["boxes"][0]))
    harness.check("plain words have no outline and no fill", plain["boxes"][0]["border"] == 0 and plain["boxes"][0]["background"] == "rgba(0, 0, 0, 0)",
                  str(plain["boxes"][0]))
    harness.check("a thin outline is 2 px and a thick one 5 px, branches too",
                  [thin["boxes"][0]["border"], thick["boxes"][0]["border"], thin["branches"][0]["width"], thick["branches"][0]["width"]] == [2, 5, "2", "5"],
                  str([thin["boxes"][0], thick["boxes"][0], thin["branches"][0], thick["branches"][0]]))


def test_the_tree_branch_style_changes_the_lines_defect():
    # Defect: every branch was an S-curve. Fix: `look.branch_style` curved, straight or right_angle.
    straight, square = probe([read({**TREE, "look": {"branch_style": style}}) for style in ("straight", "right_angle")])
    if not (straight and square):
        return
    harness.check("a straight branch is one line from the parent to the child", all(branch["d"].count("L") == 1 and "C" not in branch["d"] for branch in straight["branches"]),
                  str(straight["branches"]))
    harness.check("a right-angle branch turns twice and every part runs along an axis", all(branch["d"].count("L") == 3 for branch in square["branches"]),
                  str(square["branches"]))


def test_the_tree_spacing_changes_the_room_between_the_nodes_defect():
    # Defect: the room between the nodes was a constant. Fix: `look.spacing` tight, normal or roomy.
    tight, normal, roomy = probe([read({**TREE, "look": {"spacing": spacing}}) for spacing in ("tight", "normal", "roomy")])
    if not (tight and normal and roomy):
        return
    side_gap = lambda found: found["boxes"][2]["left"] - (found["boxes"][1]["left"] + found["boxes"][1]["width"])
    down_gap = lambda found: found["boxes"][1]["top"] - (found["boxes"][0]["top"] + found["boxes"][0]["height"])
    harness.check("neighbours stand closer when tight and further when roomy", side_gap(tight) < side_gap(normal) < side_gap(roomy),
                  str([side_gap(tight), side_gap(normal), side_gap(roomy)]))
    harness.check("the levels stand closer when tight and further when roomy", down_gap(tight) < down_gap(normal) < down_gap(roomy),
                  str([down_gap(tight), down_gap(normal), down_gap(roomy)]))


def test_the_tree_lit_node_and_dot_take_a_colour_and_a_size_defect():
    # Defect: the lit node and the dot were always the highlight colour, the dot always 13 px. Fix: `look.lit_colour`,
    # `look.dot_colour` and `look.dot_size`, and a node's own `style` can be a colour of the teacher's own.
    data = {**TREE, "look": {"lit_colour": "danger", "dot_colour": "#00ff00", "dot_size": "large"},
            "root": {**TREE["root"], "children": [{"id": "a", "label": "Left", "style": "#112233"}, {"id": "b", "label": "Right", "style": "success"}]}}
    shown_only = [(1, {"action": "show", "targets": ["root", "a", "b"]})]
    styled, plain = probe([read(data), make_case("tree", {**TREE, "root": data["root"]}, shown_only, TREE_SCRIPT)])
    if not (styled and plain):
        return
    harness.check("the walked-to node is lit in the colour named", styled["boxes"][2]["borderColour"] == rgb(CROSS), str(styled["boxes"][2]))
    harness.check("the dot takes its own colour and size", styled["circles"] == [{"r": "20", "fill": "#00ff00"}], str(styled["circles"]))
    harness.check("a node can be a colour of the teacher's own", plain["boxes"][1]["borderColour"] == "rgb(17, 34, 51)", str(plain["boxes"][1]))
    harness.check("a node can be a name of the look", plain["boxes"][2]["borderColour"] == rgb(STROKES["success"]), str(plain["boxes"][2]))


def test_a_tree_node_can_carry_a_second_smaller_line_defect():
    # Defect: a node held one line of text. Fix: `note`, a second smaller line (a role under a name, a size under a file).
    noted = {**TREE, "root": {**TREE["root"], "children": [{"id": "a", "label": "app.js", "note": "2 KB"}, {"id": "b", "label": "Right"}]}}
    base, found = probe([read(TREE), read(noted)])
    if not (base and found):
        return
    left, right = found["boxes"][1], found["boxes"][2]
    harness.check("the node shows its text and its note", "app.js" in left["text"] and "2 KB" in left["text"], str(left))
    harness.check("the note is smaller than the text", len(left["childFonts"]) == 2 and left["childFonts"][1] < left["childFonts"][0], str(left))
    harness.check("a node with a note is taller than one without", left["height"] > right["height"], str([left["height"], right["height"]]))
    harness.check("a node with no note is as before", base["boxes"][2]["text"] == "Right" and base["boxes"][2]["childFonts"] == [], str(base["boxes"][2]))


def test_the_tree_text_size_changes_its_words_defect():
    # Defect: the tree had no size of the words. Fix: `text_size` small, normal or large.
    small, normal, large = probe([read({**TREE, "text_size": size}) for size in ("small", "normal", "large")])
    if not (small and normal and large):
        return
    harness.check("the words are smaller when small and larger when large", small["boxes"][0]["fontSize"] < normal["boxes"][0]["fontSize"] < large["boxes"][0]["fontSize"],
                  str([found["boxes"][0]["fontSize"] for found in (small, normal, large)]))


def test_the_tree_show_takes_as_long_as_the_teacher_says_defect():
    # Defect: every node took 0.8 s to appear. Fix: a `show` event's `seconds`.
    quick, slow = probe([make_case("tree", TREE, [(1, {"action": "show", "targets": ["root", "a", "b"], **extra})], TREE_SCRIPT, time=1.2)
                         for extra in ({}, {"seconds": 2.4})])
    if not (quick and slow):
        return
    harness.check("the first node is whole after 1.2 s by default and still coming in when it takes 2.4 s", quick["boxes"][0]["opacity"] == 1 and slow["boxes"][0]["opacity"] < 1,
                  str([quick["boxes"][0]["opacity"], slow["boxes"][0]["opacity"]]))
