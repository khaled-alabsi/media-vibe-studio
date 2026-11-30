"""Mermaid and sequence source turned into graphs, and graphs laid out: what the storyboarder's text becomes."""

from support import harness

from models.diagram_graph import SourceLineSpec
from models.visual_errors import DiagramSyntaxError
from services import diagram_layout_service
from utils import mermaid_parse_utils
from utils import sequence_parse_utils


def _refusal(source: str) -> str:
    try:
        mermaid_parse_utils.parse_mermaid(source)
    except DiagramSyntaxError as refused:
        return str(refused)

    return ""


def test_a_diamonds_label_fits_inside_its_outline_with_two_lines_and_an_icon_defect():
    # Defect: a diamond was 1.4x as wide and 1.6x as tall as its padded label, so a two-line label, or one under an
    # icon, poked its corners through the outline.
    service = diagram_layout_service
    for lines, has_icon in ((["Approved?"], False), (["Payment", "approved?"], False), (["Approved?"], True),
                            (["Is the order", "paid in full?"], True)):
        width, height = service._compute_node_size(lines, "diamond", has_icon)
        text_width = max(len(line) for line in lines) / service.CHARS_PER_UNIT
        text_height = service.LINE_HEIGHT * len(lines) + (service.ICON_ROW_HEIGHT if has_icon else 0.0)
        share = text_width / width + text_height / height
        harness.check(f"{lines} {'with' if has_icon else 'without'} icon stays inside", share < 0.95, f"{share:.2f}")


def test_a_circle_reaches_its_labels_corners_and_no_further_defect():
    # Defect: a circle was as wide as its padded box's widest side, so a one-word circle stood about three boxes tall.
    service = diagram_layout_service
    box_width, box_height = service._compute_node_size(["Kafka"], "box", False)
    side, _ = service._compute_node_size(["Kafka"], "circle", False)
    harness.check("a one-word circle is at most 1.6 boxes tall", side <= 1.6 * box_height, f"{side:.2f} vs {box_height:.2f}")
    for lines, has_icon in ((["Kafka"], False), (["Consumer", "group"], False), (["Broker"], True)):
        side, _ = service._compute_node_size(lines, "circle", has_icon)
        text_width = max(len(line) for line in lines) / service.CHARS_PER_UNIT
        text_height = service.LINE_HEIGHT * len(lines) + (service.ICON_ROW_HEIGHT if has_icon else 0.0)
        harness.check(f"{lines} reaches no corner past the circle", (text_width ** 2 + text_height ** 2) ** 0.5 < side,
                      f"{side:.2f}")


def test_a_shrunk_diagram_still_leaves_room_for_a_full_size_arrow_label_defect():
    # Defect: a diagram scaled to 0.64 to fit the frame kept "build me an app" at full size in a gap scaled down with
    # the layout, so the label ran over the next box. Fix: the layout is redone with the label's room grown by 1/scale.
    fan = "\n".join(f"  O --> S{n}[Sub-agent {n}]" for n in range(1, 7))
    graph = mermaid_parse_utils.parse_mermaid(f"flowchart LR\n  M[Max] -->|build me an app| O[Orchestrator]\n{fan}")
    layout = diagram_layout_service.compute_graph_layout(graph)
    harness.check("the diagram had to shrink", layout["scale"] < 1, str(layout["scale"]))
    boxes = {node["id"]: node for node in layout["nodes"]}
    gap = (boxes["O"]["x"] - boxes["O"]["width"] / 2) - (boxes["M"]["x"] + boxes["M"]["width"] / 2)
    label_width = len("build me an app") / diagram_layout_service.CHARS_PER_UNIT * 22 / 28   # edge label size
    harness.check("the gap between the boxes holds the label", gap >= label_width, f"gap {gap:.2f}, label {label_width:.2f}")


def test_a_turkish_or_german_arrow_label_is_laid_out_on_any_system_defect():
    # Defect: on Windows the graph text went to Graphviz in the ANSI code page, which has no "ş", so a Turkish arrow
    # label stopped the layout before dot ran. Fix: the text goes to dot as UTF-8, which dot reads, on every system.
    graph = mermaid_parse_utils.parse_mermaid("flowchart LR\n  A[Sipariş] -->|ödeme başarılı| B[Größe prüfen]")
    layout = diagram_layout_service.compute_graph_layout(graph)
    labels = [edge["label"] for edge in layout["edges"]]
    harness.check("the arrow keeps its Turkish label", labels == ["ödeme başarılı"], str(labels))
    harness.check("both boxes are laid out", sorted(node["id"] for node in layout["nodes"]) == ["A", "B"],
                  str(layout["nodes"]))


def test_nodes_edges_labels_and_shapes_are_read():
    graph = mermaid_parse_utils.parse_mermaid('flowchart LR\n  A[Till] -->|order| B[(Ledger book)]\n'
                                              '  B -.-> C((Done))\n  C --- D{Paid?}')
    shapes = {node_id: node.shape for node_id, node in graph.nodes.items()}
    harness.check("shapes", shapes == {"A": "box", "B": "cylinder", "C": "circle", "D": "diamond"}, str(shapes))
    edges = [(edge.edge_id, edge.label, edge.is_dashed, edge.has_arrow) for edge in graph.edges]
    harness.check("edges", edges == [("A->B", "order", False, True), ("B->C", "", True, True), ("C->D", "", False, False)],
                  str(edges))


def test_a_quoted_label_with_a_line_break_stays_one_label():
    graph = mermaid_parse_utils.parse_mermaid('flowchart TB\n  A["First line\nsecond line"] --> B')
    harness.check("two lines of one label", graph.nodes["A"].lines == ["First line", "second line"],
                  str(graph.nodes["A"].lines))
    harness.check("TD and TB both read top to bottom", graph.direction == "TB")


def test_a_node_listed_in_a_subgraph_after_an_edge_named_it_joins_the_subgraph_defect():
    # Defect: a node an edge mentioned before its subgraph listed it stayed outside the group.
    # Fix: the first subgraph that lists a group-less node takes it.
    graph = mermaid_parse_utils.parse_mermaid('flowchart LR\n  P --> Q\n  subgraph G["Group"]\n    Q[Inside]\n  end')
    harness.check("Q is in G", graph.nodes["Q"].group_id == "G" and graph.groups["G"].child_ids == ["Q"],
                  str(graph.groups["G"]))


def test_a_repeated_edge_keeps_one_id_and_its_label_defect():
    # Defect: `A -->|x| B` then `A --> B & C` made two edges with the id A->B.
    # Fix: one edge per ordered pair; a later mention may only add a missing label.
    graph = mermaid_parse_utils.parse_mermaid('flowchart LR\n  A -->|x| B\n  A --> B & C')
    harness.check("unique edge ids", [edge.edge_id for edge in graph.edges] == ["A->B", "A->C"], str(graph.edges))
    harness.check("the label kept", graph.edges[0].label == "x")


def test_state_diagrams_map_start_and_end():
    graph = mermaid_parse_utils.parse_mermaid('stateDiagram-v2\n  [*] --> Idle\n  Idle --> Busy : start\n  Busy --> [*]')
    harness.check("start and end states", [edge.edge_id for edge in graph.edges] == ["start->Idle", "Idle->Busy", "Busy->end"])


def test_broken_source_is_refused_by_line_with_the_form_to_use():
    harness.check("an unknown header", "flowchart LR" in _refusal("graph XY\nA-->B"))
    harness.check("a dangling arrow names line 2", "line 2" in _refusal("flowchart LR\nA -->"))
    harness.check("an unclosed subgraph", "never closed" in _refusal("flowchart LR\nsubgraph T\nA"))
    harness.check("a stray end", "closes no open subgraph" in _refusal("flowchart LR\nA\nend"))
    harness.check("an unclosed label", "never closes" in _refusal("flowchart LR\nA[Open --> B"))


def test_sequence_participants_and_messages_in_both_dialects():
    mermaid = sequence_parse_utils.parse_sequence('sequenceDiagram\n  participant R as Reader\n  R->>D: borrow\n'
                                                  '  D-->>R: due date')
    harness.check("mermaid participants", mermaid.participants == [{"id": "R", "label": "Reader"},
                                                                   {"id": "D", "label": "D"}], str(mermaid.participants))
    harness.check("mermaid kinds", [m["kind"] for m in mermaid.messages] == ["call", "reply"])
    plantuml = sequence_parse_utils.parse_sequence('@startuml\nparticipant "Web Client" as C\nparticipant S as "Server"\n'
                                                   'C -> S : hello\nS <-- C : flipped\n@enduml')
    harness.check("message ids in order", [m["id"] for m in plantuml.messages] == ["m1", "m2"])
    harness.check("a reversed arrow is turned round", plantuml.messages[1]["from"] == "C", str(plantuml.messages[1]))


def test_a_plantuml_participant_line_is_read_not_skipped_as_a_par_block_defect():
    # Defect: `participant` starts with the block keyword `par`, so every participant line was skipped.
    # Fix: block keywords are matched as whole words.
    chart = sequence_parse_utils.parse_sequence('@startuml\nparticipant "Web Client" as C\nC -> S : hi\n@enduml')
    harness.check("the label came through", chart.participants[0] == {"id": "C", "label": "Web Client"},
                  str(chart.participants))


def test_nodes_inside_a_left_to_right_group_keep_their_source_order_top_down_defect():
    # Defect: Graphviz stacks a cluster's nodes in reverse declaration order left to right, so Partition 2 was on top.
    # Fix: cluster members are written reversed for LR and RL layouts.
    graph = mermaid_parse_utils.parse_mermaid('flowchart LR\n  P --> A\n  P --> B\n  P --> C\n'
                                              '  subgraph G["Group"]\n    A\n    B\n    C\n  end')
    nodes = diagram_layout_service.compute_graph_layout(graph)["nodes"]
    order = [node["id"] for node in sorted(nodes, key=lambda node: -node["y"]) if node["id"] in "ABC"]
    harness.check("A above B above C", order == ["A", "B", "C"], str(order))


def test_a_layout_fits_the_content_area_and_names_every_part():
    graph = mermaid_parse_utils.parse_mermaid('flowchart LR\n  A[Start] --> B[Middle] --> C[End]\n'
                                              '  subgraph G["Group"]\n    B\n  end')
    data = diagram_layout_service.compute_graph_layout(graph, {"A": "secondary"})
    xs = [node["x"] + sign * node["width"] / 2 for node in data["nodes"] for sign in (-1, 1)]
    harness.check("inside x from -6.6 to 6.6", min(xs) >= -6.61 and max(xs) <= 6.61, str(xs))
    harness.check("the style reaches its node", {n["id"]: n["style"] for n in data["nodes"]}["A"] == "secondary")
    harness.check("edge ids and arrow tips", all(edge["tip"] for edge in data["edges"])
                  and {edge["id"] for edge in data["edges"]} == {"A->B", "B->C"}, str(data["edges"]))
    harness.check("the group lists its node", data["groups"][0]["children"] == ["B"], str(data["groups"]))


def test_a_source_line_carries_its_number_and_text():
    where = SourceLineSpec(number=3, text="  A --> ")
    harness.check("the carrier", (where.number, where.text) == (3, "  A --> "))


TALL_FRAME = (1080, 1920)
WIDE_FRAME = (1920, 1080)
TWO_INTO_ONE = "flowchart TB\n  A[Skill file] --> C[Agent]\n  B[Project rules] --> C"
CRITIC_CHAIN = ("flowchart TB\n  S[Subagent] --> C1[Critic 1]\n  C1 --> C2[Critic 2]\n  C2 --> C3[Critic 3]\n"
                "  C3 --> C4[Critic 4]\n  C4 --> C5[Critic 5]")


def _measure_drawn_height(layout: dict) -> float:
    """Give me the height, in layout units, from the top of the highest box to the bottom of the lowest."""

    top = max(node["y"] + node["height"] / 2 for node in layout["nodes"])
    bottom = min(node["y"] - node["height"] / 2 for node in layout["nodes"])

    return top - bottom


def _measure_tall_area_height() -> float:
    """Give me the height, in layout units, of the area a tall diagram is drawn in: its width times the area's shape."""

    service = diagram_layout_service
    content_width = service.FRAME_HEIGHT_UNITS * TALL_FRAME[0] / TALL_FRAME[1] - service.FRAME_SIDE_MARGINS

    return content_width * service.TALL_AREA_HEIGHT_PX / (TALL_FRAME[0] - 2 * service.TALL_SIDE_MARGIN_PX)


def test_a_tall_diagram_of_two_boxes_over_one_fills_the_areas_height_defect():
    # Defect: two boxes side by side pointing into one box were scaled to a tall frame's width and drawn about a third
    # of the screen high. Fix: the rows of a tall diagram are spread apart until it fills most of the area's height.
    tall_height = _measure_drawn_height(diagram_layout_service.compute_graph_layout(
        mermaid_parse_utils.parse_mermaid(TWO_INTO_ONE), None, TALL_FRAME))
    area_height = _measure_tall_area_height()
    harness.check("the tall diagram is at least 0.8 of the area's height", tall_height >= 0.8 * area_height,
                  f"{tall_height:.2f} of {area_height:.2f}")
    labelled = mermaid_parse_utils.parse_mermaid(TWO_INTO_ONE.replace("-->", "-->|reads|"))
    labelled_height = _measure_drawn_height(diagram_layout_service.compute_graph_layout(labelled, None, TALL_FRAME))
    harness.check("so is one whose arrows carry labels", labelled_height >= 0.8 * area_height,
                  f"{labelled_height:.2f} of {area_height:.2f}")
    # the lookalike the spread must leave alone: a wide frame draws the same layout as no frame at all
    wide = diagram_layout_service.compute_graph_layout(mermaid_parse_utils.parse_mermaid(TWO_INTO_ONE), None, WIDE_FRAME)
    unframed = diagram_layout_service.compute_graph_layout(mermaid_parse_utils.parse_mermaid(TWO_INTO_ONE))
    harness.check("a wide frame is laid out as before", wide == unframed, f"{wide['scale']} vs {unframed['scale']}")


def test_a_tall_chain_that_already_fills_the_height_keeps_the_default_gap_between_rows_defect():
    # Defect: (the lookalike of the spread) a diagram already as tall as its area must not have its rows pushed apart
    # as well, or it is scaled down to fit. Fix: the rows are spread only while the diagram is shorter than the area.
    service = diagram_layout_service
    layout = service.compute_graph_layout(mermaid_parse_utils.parse_mermaid(CRITIC_CHAIN), None, TALL_FRAME)
    nodes = sorted(layout["nodes"], key=lambda node: -node["y"])
    gap = nodes[0]["y"] - nodes[1]["y"]
    default_gap = nodes[0]["height"] + service.RANK_GAP * layout["scale"]      # a box's height and the default gap, scaled
    harness.check("the rows stand the default gap apart", abs(gap - default_gap) < 0.03, f"{gap:.3f} vs {default_gap:.3f}")
    harness.check("and the chain is no taller than the content area", _measure_drawn_height(layout) <= service.CONTENT_HEIGHT + 0.01)


def test_the_rows_of_a_tall_diagram_are_never_spread_further_than_the_cap_defect():
    # Defect: (the other side of the spread) one box under one box has no width to bound it, so spreading until it fills
    # the area made an arrow longer than the screen allows. Fix: the gap between rows stops at MAX_RANK_GAP.
    service = diagram_layout_service
    layout = service.compute_graph_layout(mermaid_parse_utils.parse_mermaid("flowchart TB\n  A[Start] --> B[End]"), None,
                                          TALL_FRAME)
    nodes = sorted(layout["nodes"], key=lambda node: -node["y"])
    gap = nodes[0]["y"] - nodes[1]["y"]
    longest_gap = nodes[0]["height"] + service.MAX_RANK_GAP * layout["scale"]
    harness.check("the two boxes stand no further apart than the cap", gap <= longest_gap + 0.03,
                  f"{gap:.3f} vs {longest_gap:.3f}")


def test_a_box_with_no_arrow_stands_under_a_tall_diagram_not_beside_it_defect():
    # Defect: a box with no arrow was laid out in the first row beside the chain, so a tall diagram was drawn in the
    # right half of the screen and its left half held only that box. Fix: in a tall frame the box is laid out one row
    # under the last box, by an arrow that is never drawn.
    with_lone = f"{CRITIC_CHAIN}\n  Y[Your agent]"
    tall = diagram_layout_service.compute_graph_layout(mermaid_parse_utils.parse_mermaid(with_lone), None, TALL_FRAME)
    boxes = {node["id"]: node for node in tall["nodes"]}
    chain_bottom = min(node["y"] for node_id, node in boxes.items() if node_id != "Y")
    harness.check("the lone box is under the last box of the chain", boxes["Y"]["y"] < chain_bottom,
                  f"{boxes['Y']['y']:.2f} vs {chain_bottom:.2f}")
    harness.check("and in the chain's column, not beside it", abs(boxes["Y"]["x"] - boxes["C5"]["x"]) < 0.05,
                  f"{boxes['Y']['x']:.2f} vs {boxes['C5']['x']:.2f}")
    harness.check("no unseen arrow comes out as an edge",
                  sorted(edge["id"] for edge in tall["edges"]) == ["C1->C2", "C2->C3", "C3->C4", "C4->C5", "S->C1"],
                  str([edge["id"] for edge in tall["edges"]]))
    # the lookalike it must leave alone: a wide frame keeps the box beside the chain, as before
    wide = diagram_layout_service.compute_graph_layout(mermaid_parse_utils.parse_mermaid(with_lone), None, WIDE_FRAME)
    wide_boxes = {node["id"]: node for node in wide["nodes"]}
    harness.check("a wide frame lays the lone box in the first row", abs(wide_boxes["Y"]["y"] - wide_boxes["S"]["y"]) < 0.05,
                  f"{wide_boxes['Y']['y']:.2f} vs {wide_boxes['S']['y']:.2f}")


def test_boxes_with_no_arrow_stand_in_one_column_under_a_diagram_that_loops_or_has_groups_defect():
    # Defect: (the other cases of the lone-box fix) a loop has no box without an outgoing arrow, several lone boxes
    # would stand side by side, and a lone box inside a group must stay in it. Fix: a loop is hung from every box,
    # lone boxes are chained one under another, and a box in a group is left where its group puts it.
    loop = mermaid_parse_utils.parse_mermaid("flowchart TB\n  A[One] --> B[Two]\n  B --> A\n  X[First loner]\n  Z[Second loner]")
    boxes = {node["id"]: node for node in diagram_layout_service.compute_graph_layout(loop, None, TALL_FRAME)["nodes"]}
    harness.check("both loners are under the loop", boxes["X"]["y"] < min(boxes["A"]["y"], boxes["B"]["y"]),
                  str({key: round(node["y"], 2) for key, node in boxes.items()}))
    harness.check("the second loner is under the first, in its column",
                  boxes["Z"]["y"] < boxes["X"]["y"] and abs(boxes["Z"]["x"] - boxes["X"]["x"]) < 0.05,
                  str({key: (round(node["x"], 2), round(node["y"], 2)) for key, node in boxes.items()}))
    grouped = mermaid_parse_utils.parse_mermaid('flowchart TB\n  A[One] --> B[Two]\n  subgraph G["Group"]\n    B\n    L[Loner]\n  end')
    layout = diagram_layout_service.compute_graph_layout(grouped, None, TALL_FRAME)
    harness.check("a loner inside a group is laid out inside it",
                  {node["id"] for node in layout["nodes"]} == {"A", "B", "L"} and layout["groups"][0]["children"] == ["B", "L"],
                  str(layout["groups"]))
    only_loners = mermaid_parse_utils.parse_mermaid("flowchart TB\n  X[One]\n  Z[Two]")
    harness.check("a diagram of boxes with no arrows at all still lays out",
                  len(diagram_layout_service.compute_graph_layout(only_loners, None, TALL_FRAME)["nodes"]) == 2)


def test_dot_is_found_in_graphviz_s_windows_folder_when_it_is_not_on_the_search_path():
    # `winget install Graphviz.Graphviz` puts dot in "C:\Program Files\Graphviz\bin" and leaves the search path alone:
    # every diagram scene stopped with "Graphviz `dot` is not installed" on a machine that had it
    import os
    import shutil
    import tempfile
    from pathlib import Path

    folder = Path(tempfile.mkdtemp())
    (folder / "Graphviz" / "bin").mkdir(parents=True)
    (folder / "Graphviz" / "bin" / "dot.exe").write_bytes(b"")
    saved_which = shutil.which
    saved_env = {name: os.environ.get(name) for name in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA")}
    try:
        shutil.which = lambda name, *args, **kwargs: None
        for name in saved_env:
            os.environ.pop(name, None)
        harness.check("with no dot anywhere, none is found", diagram_layout_service.find_dot() is None)
        os.environ["PROGRAMFILES"] = str(folder)
        found = diagram_layout_service.find_dot()
        harness.check("dot is found in Graphviz's own folder", found == str(folder / "Graphviz" / "bin" / "dot.exe"),
                      str(found))
    finally:
        shutil.which = saved_which
        for name, value in saved_env.items():
            if value is None:
                os.environ.pop(name, None)
            else:
                os.environ[name] = value
