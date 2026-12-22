"""What a teacher can set on the flowchart and the state machine: each setting is read from the page's own picture, so a
setting the page ignores fails here. The pages are opened in headless Chromium (`support/page_probe.py`); set
`D2V_PAGES_UNDER_TEST` to a copy of the pages as they were to see each test fail on them."""

from support import harness
from support.page_probe import ACCENT, CROSS, EDGE, STROKES, make_case, probe, rgb, theme

FLOW_SCRIPT = """
  const groups = [...document.querySelectorAll("#stage svg:not(svg svg) > g")];
  const labels = [...document.querySelectorAll("#stage .graph-label")].map((element) => {
    const box = element.getBoundingClientRect();
    return {text: element.textContent, left: box.left, top: box.top, width: box.width, height: box.height,
            fontSize: parseFloat(getComputedStyle(element).fontSize)};
  });
  const lit = groups.map((group) => ({filter: getComputedStyle(group).filter,
    strokes: [...group.querySelectorAll("path")].map((path) => getComputedStyle(path).stroke)}));
  const paths = groups.map((group) => [...group.querySelectorAll("path")].map((path) => ({
    stroke: path.getAttribute("stroke"), width: path.getAttribute("stroke-width"), dash: path.getAttribute("stroke-dasharray"),
    part: path.dataset.part || null, d: path.getAttribute("d")})));
  const circles = [...document.querySelectorAll("#stage svg:not(svg svg) > circle")].map((circle) => ({r: circle.getAttribute("r"), fill: circle.getAttribute("fill")}));
  return {hasNested: groups.map((group) => group.querySelector("g") !== null), paths, lit, labels, circles};
"""

CHAIN = {"direction": "right",
         "nodes": [{"id": "a", "label": "Start", "shape": "start"}, {"id": "b", "label": "Check", "shape": "decision"},
                   {"id": "c", "label": "Done", "shape": "end"}],
         "edges": [{"from": "a", "to": "b"}, {"from": "b", "to": "c", "label": "yes"}]}
CHAIN_EVENTS = [(1, {"action": "show", "targets": ["a", "a->b", "b", "b->c", "c"]}), (2, {"action": "highlight", "targets": ["b"]}),
                (2, {"action": "send", "targets": ["a->b"]})]
MACHINE = {"direction": "right",
           "states": [{"id": "red", "label": "Red"}, {"id": "green", "label": "Green"}, {"id": "amber", "label": "Amber"}],
           "transitions": [{"from": "red", "to": "green", "event": "go"}, {"from": "green", "to": "amber", "event": "slow"},
                           {"from": "amber", "to": "red", "event": "stop"}]}
MACHINE_EVENTS = [(1, {"action": "show", "targets": ["red", "red->green", "green", "green->amber", "amber", "amber->red"]}),
                  (2, {"action": "enter", "targets": ["green"]}), (2, {"action": "transition", "targets": ["green->amber"]})]


def test_a_flowchart_arrow_takes_a_colour_a_dash_and_plain_lines_defect():
    # Defect: every flowchart arrow was one grey line with a head; a green yes and a red no, a dashed optional path and a
    # plain line could not be drawn. Fix: an arrow's `colour` and `dashed`, and `look.directed` false for no heads.
    coloured = {**CHAIN, "edges": [{"from": "a", "to": "b", "colour": "success"}, {"from": "b", "to": "c", "label": "yes", "colour": "#112233", "dashed": True}]}
    plain = {**CHAIN, "look": {"directed": False}}
    base, mixed, headless = probe([make_case("flowchart", data, CHAIN_EVENTS, FLOW_SCRIPT) for data in (CHAIN, coloured, plain)])
    if not (base and mixed and headless):
        return
    harness.check("an arrow with no setting is the look's grey with a head, as before",
                  [path["stroke"] for path in base["paths"][0]] == [EDGE, EDGE] and all(path["dash"] is None for path in base["paths"][0]), str(base["paths"][0]))
    harness.check("an arrow's colour is a name of the look", mixed["paths"][0][0]["stroke"] == STROKES["success"], str(mixed["paths"][0]))
    harness.check("an arrow's colour can be one of the teacher's own, and its head has it too",
                  [path["stroke"] for path in mixed["paths"][1]] == ["#112233", "#112233"], str(mixed["paths"][1]))
    harness.check("a dashed arrow's line is dashed and its head is not", bool(mixed["paths"][1][0]["dash"]) and mixed["paths"][1][1]["dash"] is None,
                  str(mixed["paths"][1]))
    harness.check("an arrow that is not dashed stays solid", mixed["paths"][0][0]["dash"] is None, str(mixed["paths"][0]))
    harness.check("with arrowheads off each arrow is a line of one path", [len(group) for group in headless["paths"][:2]] == [1, 1],
                  str(headless["paths"][:2]))


def test_a_state_machine_state_takes_a_shape_and_a_start_and_an_end_mark_defect():
    # Defect: every state was a rounded pill and the first and last state could not be marked. Fix: a state's `shape`, and
    # `kind` start (a small dot with an arrow into the state) and end (a double border).
    shaped = {**MACHINE, "states": [{"id": "red", "label": "Red", "shape": "decision", "kind": "start"},
                                    {"id": "green", "label": "Green", "shape": "step"},
                                    {"id": "amber", "label": "Amber", "kind": "end"}]}
    base, marked = probe([make_case("state_machine", data, MACHINE_EVENTS, FLOW_SCRIPT) for data in (MACHINE, shaped)])
    if not (base and marked):
        return
    base_states, (first, second, third) = base["paths"][3:], marked["paths"][3:]      # three moves first, then the states
    harness.check("a state with no shape is the rounded pill it was, with one outline and no mark",
                  [len(group) for group in base_states] == [1, 1, 1] and all("A" in group[0]["d"] for group in base_states), str(base_states))
    harness.check("a state can be a diamond (four straight sides)", "A" not in first[0]["d"] and first[0]["d"].count("L") == 3, first[0]["d"])
    harness.check("a state can be a box (rounded corners with curves, no arcs)", "Q" in second[0]["d"] and "A" not in second[0]["d"], second[0]["d"])
    harness.check("the start state has a mark, a dot with an arrow into it", any(path["part"] == "start-mark" for path in first), str(first))
    harness.check("the end state has a double border", any(path["part"] == "end-ring" for path in third), str(third))
    harness.check("a state that is neither has no mark", not any(path["part"] for path in second), str(second))


def test_the_graph_look_sets_the_lit_step_the_dot_the_width_and_the_hand_drawn_lines_defect():
    # Defect: the lit step was always accent coloured with a 14 px glow, the travelling dot one size, every line 3 px wide
    # and wobbly in the hand-drawn looks. Fix: `look` holds the lit colour, the glow, the dot's colour and size, the line
    # width and whether lines are hand-drawn.
    look = {"lit_colour": "danger", "glow": False, "dot_colour": "#00ff00", "dot_size": "large"}
    base, styled, thick, thin, wobbly = probe([make_case("flowchart", data, CHAIN_EVENTS, FLOW_SCRIPT)
                                               for data in ({**CHAIN}, {**CHAIN, "look": look}, {**CHAIN, "look": {"line_width": "thick"}},
                                                            {**CHAIN, "look": {"line_width": "thin"}}, {**CHAIN, "look": {"hand_drawn": "always"}})])
    if not (base and styled and thick and thin and wobbly):
        return
    node_b = lambda found: found["lit"][2 + 1]                            # two arrows first, the second box is the diamond
    harness.check("the lit step is the look's highlight colour with a glow, as before",
                  rgb(ACCENT) in node_b(base)["strokes"] and "14px" in node_b(base)["filter"], str(node_b(base)))
    harness.check("the lit step takes the colour the teacher named", set(node_b(styled)["strokes"]) == {rgb(CROSS)}, str(node_b(styled)))
    harness.check("the glow can be turned off", "14px" not in node_b(styled)["filter"], str(node_b(styled)))
    harness.check("the travelling dot is the highlight colour and 14 px as before",
                  base["circles"] == [{"r": "14", "fill": ACCENT}], str(base["circles"]))
    harness.check("the dot takes its own colour and size", styled["circles"] == [{"r": "22", "fill": "#00ff00"}], str(styled["circles"]))
    harness.check("a line is 3 px wide as before", base["paths"][0][0]["width"] == "3", str(base["paths"][0]))
    harness.check("a thick line is 5 px and a thin one 2 px, the arrow's head and a box's outline with it",
                  [thick["paths"][0][0]["width"], thick["paths"][0][1]["width"], thick["paths"][2][0]["width"]] == ["5", "5", "5"]
                  and [thin["paths"][0][0]["width"], thin["paths"][2][0]["width"]] == ["2", "2"], str([thick["paths"][0], thin["paths"][0]]))
    harness.check("lines are plain in the dark look and hand-drawn when the teacher asks", not base["hasNested"][0] and wobbly["hasNested"][0],
                  str([base["hasNested"], wobbly["hasNested"]]))
    whiteboard = {**theme.STYLES["whiteboard"], "NAME": "whiteboard"}
    drawn_default, drawn_never = probe([make_case("flowchart", data, CHAIN_EVENTS, FLOW_SCRIPT, style=whiteboard)
                                        for data in ({**CHAIN}, {**CHAIN, "look": {"hand_drawn": "never"}})])
    if drawn_default and drawn_never:
        harness.check("the whiteboard look draws by hand unless the teacher says never", drawn_default["hasNested"][0] and not drawn_never["hasNested"][0],
                      str([drawn_default["hasNested"], drawn_never["hasNested"]]))


def test_the_graph_spacing_and_box_size_change_the_picture_defect():
    # Defect: the space between the boxes and the least size of a box were constants of the kit. Fix: `look.spacing`
    # (tight, normal, roomy) and `look.box_size` (small, normal, large) on both tools.
    gap_of = lambda found: found["labels"][1]["left"] - (found["labels"][0]["left"] + found["labels"][0]["width"])
    look_list = ({"spacing": "tight"}, {}, {"spacing": "roomy"}, {"box_size": "small"}, {"box_size": "large"})
    case_list = [make_case(template, {**data, "look": look}, events, FLOW_SCRIPT)
                 for template, data, events in (("flowchart", CHAIN, CHAIN_EVENTS), ("state_machine", MACHINE, MACHINE_EVENTS)) for look in look_list]
    answers = probe(case_list)
    if not all(answers):
        return
    for name, found in zip(("flowchart", "state machine"), (answers[:5], answers[5:])):
        tight, normal, roomy, small, large = found
        harness.check(f"the {name}'s tight spacing is closer than normal and roomy is wider", gap_of(tight) < gap_of(normal) < gap_of(roomy),
                      str([gap_of(tight), gap_of(normal), gap_of(roomy)]))
        harness.check(f"the {name}'s small boxes are smaller than normal and large ones larger",
                      small["labels"][0]["height"] < normal["labels"][0]["height"] < large["labels"][0]["height"]
                      and small["labels"][0]["width"] <= normal["labels"][0]["width"] < large["labels"][0]["width"],
                      str([[label["width"], label["height"]] for label in (small["labels"][0], normal["labels"][0], large["labels"][0])]))


def test_the_state_machine_moves_take_a_colour_and_a_dash_defect():
    # Defect: a move had a cause and nothing else. Fix: a move's `colour` and `dashed`.
    coloured = {**MACHINE, "transitions": [{"from": "red", "to": "green", "event": "go", "colour": "success"},
                                           {"from": "green", "to": "amber", "event": "slow", "dashed": True, "colour": "warning"},
                                           {"from": "amber", "to": "red", "event": "stop"}]}
    base, found = probe([make_case("state_machine", data, MACHINE_EVENTS, FLOW_SCRIPT) for data in (MACHINE, coloured)])
    if not (base and found):
        return
    harness.check("a move's colour and dash are drawn", found["paths"][0][0]["stroke"] == STROKES["success"] and bool(found["paths"][1][0]["dash"])
                  and found["paths"][1][0]["stroke"] == STROKES["warning"], str(found["paths"][:2]))
    harness.check("a move with no setting is as before", [path["stroke"] for path in base["paths"][0]] == [EDGE, EDGE], str(base["paths"][0]))


def test_the_text_size_of_the_flowchart_and_the_state_machine_changes_their_words_defect():
    # Defect: neither tool had a size of the words. Fix: `text_size` small, normal or large, read once for every word.
    sizes = ("small", "normal", "large")
    case_list = [make_case(template, {**data, "text_size": size}, events, FLOW_SCRIPT)
                 for template, data, events in (("flowchart", CHAIN, CHAIN_EVENTS), ("state_machine", MACHINE, MACHINE_EVENTS)) for size in sizes]
    answers = probe(case_list)
    if not all(answers):
        return
    for name, found in zip(("flowchart", "state machine"), (answers[:3], answers[3:])):
        small, normal, large = (answer["labels"][0]["fontSize"] for answer in found)
        harness.check(f"the {name}'s words are smaller, normal and larger", small < normal < large and large / normal > 1.15 and normal / small > 1.1,
                      str([small, normal, large]))


BRANCH = {"direction": "down",
          "nodes": [{"id": "a", "label": "Ask", "shape": "start"}, {"id": "b", "label": "Small?", "shape": "decision"},
                    {"id": "c", "label": "Approved", "style": "success"}, {"id": "d", "label": "Team lead"}],
          "edges": [{"from": "a", "to": "b"}, {"from": "b", "to": "c", "label": "yes"}, {"from": "b", "to": "d", "label": "no"}]}
BRANCH_EVENTS = [(1, {"action": "show", "targets": ["a", "a->b", "b", "b->c", "c", "b->d", "d"]})]


def test_filled_boxes_are_coloured_cards_with_rounded_bends_defect():
    # Defect: the owner saw a benchmark's process chart, outlined boxes on the dark ground joined by sharp-cornered
    # lines, as "very primitive, very poor". Fix: `look.boxes` filled lays each box's own colour over it and rounds the
    # arrows' bends; outlined stays as it was.
    outlined, filled = probe([make_case("flowchart", data, BRANCH_EVENTS, FLOW_SCRIPT)
                              for data in (BRANCH, {**BRANCH, "look": {"boxes": "filled"}})])
    if not (outlined and filled):
        return
    tints = lambda found: [path for group in found["paths"] for path in group if path["part"] == "tint"]
    harness.check("an outlined chart has no tint, as before", tints(outlined) == [], str(tints(outlined)))
    harness.check("a filled chart has one tint per box", len(tints(filled)) == 4, str(tints(filled)))
    bent = lambda found: [path["d"] for group in found["paths"][:3] for path in group if " Q " in (path["d"] or "")]
    harness.check("a filled chart's bent arrow is rounded, an outlined one is not", bent(filled) and not bent(outlined),
                  str([bent(filled), bent(outlined)]))
