"""What a teacher can set on the linked list: each setting is read from the page's own picture, so a setting the page
ignores fails here. Set `D2V_PAGES_UNDER_TEST` to a copy of the pages as they were to see each test fail on them."""

from support import harness
from support.page_probe import ACCENT, CROSS, make_case, probe, rgb

LIST_SCRIPT = """
  const px = (value) => parseFloat(value);
  const nodes = [...document.querySelectorAll(".node")].map((element) => {
    const rect = element.getBoundingClientRect();
    return {classes: [...element.children].map((child) => child.className), left: rect.left, width: rect.width, height: rect.height,
            fontSize: px(getComputedStyle(element.querySelector(".node-value")).fontSize)};
  });
  const lines = [...document.querySelectorAll("#links polyline")].map((line) => ({points: line.getAttribute("points").split(" ").map((point) => point.split(",").map(Number)),
    width: line.getAttribute("stroke-width"), dash: line.getAttribute("stroke-dasharray"), stroke: line.getAttribute("stroke")}));
  const pointers = [...document.querySelectorAll(".pointer")].map((element) => ({text: element.firstChild.textContent,
    colour: getComputedStyle(element.firstChild).color, arrow: getComputedStyle(element.querySelector(".pointer-arrow")).borderTopColor,
    fontSize: px(getComputedStyle(element.firstChild).fontSize)}));
  const end = document.querySelector(".null-label");
  const markerSize = document.querySelector("#links marker").getAttribute("markerWidth");
  return {nodes, lines, pointers, end: end ? end.textContent : null, endSize: end ? px(getComputedStyle(end).fontSize) : null, markerSize};
"""

LIST = {"values": [3, 7, 12], "show_null": True}
EVENTS = [(1, {"action": "show"}), (2, {"action": "point", "targets": ["head", 0]}), (2, {"action": "point", "targets": ["current", 1]})]


def read(data):
    return make_case("linked_list", data, EVENTS, LIST_SCRIPT)


def test_a_linked_list_with_no_setting_is_drawn_as_it_always_was_defect():
    # Defect guard: the new settings must not change a list that names none of them.
    (found,) = probe([read(LIST)])
    if not found:
        return
    harness.check("a node is a value and a next box", all(node["classes"] == ["node-value", "node-next"] for node in found["nodes"]), str(found["nodes"]))
    harness.check("two arrows join three nodes, 4 px wide and solid", len(found["lines"]) == 2 and all(line["width"] == "4" and line["dash"] is None for line in found["lines"]),
                  str(found["lines"]))
    harness.check("the end marker says null", found["end"] == "null", str(found["end"]))
    harness.check("a pointer's name and arrow are the highlight colour", all(pointer["colour"] == rgb(ACCENT) and pointer["arrow"] == rgb(ACCENT) for pointer in found["pointers"]),
                  str(found["pointers"]))


def test_a_linked_list_can_be_doubly_linked_or_circular_defect():
    # Defect: only a singly linked list could be drawn. Fix: `kind` doubly (a prev box and an arrow back) and circular
    # (an arrow from the last node round to the first, no end marker).
    doubly, circular = probe([read({**LIST, "kind": kind}) for kind in ("doubly", "circular")])
    if not (doubly and circular):
        return
    harness.check("a doubly linked node has a prev box, a value and a next box",
                  all(node["classes"] == ["node-prev", "node-value", "node-next"] for node in doubly["nodes"]), str(doubly["nodes"]))
    harness.check("every pair of nodes has an arrow on and an arrow back", len(doubly["lines"]) == 4, str(doubly["lines"]))
    backwards = [line for line in doubly["lines"] if line["points"][0][0] > line["points"][-1][0]]
    harness.check("half of the arrows run right to left", len(backwards) == 2, str(doubly["lines"]))
    harness.check("a circular list has an arrow from the last node round to the first", len(circular["lines"]) == 3 and len(circular["lines"][-1]["points"]) == 5,
                  str(circular["lines"]))
    harness.check("a circular list has no end marker", circular["end"] is None, str(circular["end"]))
    harness.check("a circular list's nodes are single next-boxed ones", all(node["classes"] == ["node-value", "node-next"] for node in circular["nodes"]), str(circular["nodes"]))


def test_the_linked_list_end_marker_takes_the_teachers_words_defect():
    # Defect: the end marker always said "null". Fix: `end_marker_text`.
    (found,) = probe([read({**LIST, "end_marker_text": "Ende"})])
    if not found:
        return
    harness.check("the end marker says the words given", found["end"] == "Ende", str(found["end"]))


def test_the_linked_list_look_changes_the_nodes_and_the_arrows_defect():
    # Defect: the node, the arrow and the pointer names looked one way. Fix: `look.show_next_field`, `node_size`,
    # `link_width`, `link_dashed` and `pointer_colours`.
    plain, small, large, thick, dashed, coloured = probe([read({**LIST, "look": look}) for look in
        ({"show_next_field": False}, {"node_size": "small"}, {"node_size": "large"}, {"link_width": "thick"}, {"link_dashed": True},
         {"pointer_colours": {"head": "#112233", "current": "danger"}})])
    if not all((plain, small, large, thick, dashed, coloured)):
        return
    harness.check("with no next box a node is one plain box", all(node["classes"] == ["node-value"] for node in plain["nodes"]), str(plain["nodes"]))
    harness.check("small nodes are narrower than large ones", small["nodes"][0]["width"] < large["nodes"][0]["width"], str([small["nodes"][0], large["nodes"][0]]))
    harness.check("a thick arrow is 6 px and its head keeps its size", all(line["width"] == "6" for line in thick["lines"]) and abs(float(thick["markerSize"]) * 6 - 28) < 1e-6, str([thick["lines"], thick["markerSize"]]))
    harness.check("dashed arrows are dashed", all(line["dash"] for line in dashed["lines"]), str(dashed["lines"]))
    head, current = coloured["pointers"]
    harness.check("each pointer takes its own colour, its arrow too", [head["colour"], head["arrow"]] == ["rgb(17, 34, 51)"] * 2
                  and [current["colour"], current["arrow"]] == [rgb(CROSS)] * 2, str(coloured["pointers"]))


def test_the_linked_list_text_size_changes_its_words_defect():
    # Defect: the list had no size of the words. Fix: `text_size` small, normal or large.
    small, normal, large = probe([read({**LIST, "text_size": size}) for size in ("small", "normal", "large")])
    if not (small and normal and large):
        return
    for name, getter in (("values", lambda found: found["nodes"][0]["fontSize"]), ("pointer names", lambda found: found["pointers"][0]["fontSize"]),
                         ("end marker", lambda found: found["endSize"])):
        sizes = [getter(found) for found in (small, normal, large)]
        harness.check(f"the {name} are smaller when small and larger when large", sizes[0] < sizes[1] < sizes[2], str(sizes))
