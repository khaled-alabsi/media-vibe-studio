# <!-- sync: seed/cases.test_graph_topology v1 -->
"""Compiling proves the nodes exist. The render proves they are wired as designed.

A template, not seed: it names the generated graph's nodes, and a playbook that renames or adds a
node updates the names here in the same change.
"""

from support import harness

from graph.graph_assembly import build_graph_for_inspection

NODES = ("enumerate", "work_one", "finalize")
LOOP_NODE = "work_one"


def test_the_graph_compiles():
    harness.check("the graph compiles", build_graph_for_inspection() is not None)


def test_every_designed_node_is_present():
    rendered = build_graph_for_inspection().get_graph().draw_mermaid()
    for node in NODES:
        harness.check(f"node {node!r} is in the compiled graph", node in rendered)


def test_the_item_loop_is_a_real_cycle():
    """The loop node must loop back to itself, or items are processed once and the queue is ignored."""

    edges = build_graph_for_inspection().get_graph().edges
    self_edges = [e for e in edges if e.source == LOOP_NODE and e.target == LOOP_NODE]
    harness.check(f"{LOOP_NODE} cycles back to itself", bool(self_edges),
                  "without this the loop processes one item and stops")


def test_enumeration_can_reach_the_end_directly():
    """A failed enumeration must terminate the run, not fall through into the loop."""

    edges = build_graph_for_inspection().get_graph().edges
    harness.check("enumerate can reach __end__",
                  any(e.source == "enumerate" and e.target == "__end__" for e in edges))


def test_the_plan_can_skip_the_loop_when_the_queue_is_empty():
    edges = build_graph_for_inspection().get_graph().edges
    harness.check("direct can go straight to finalize",
                  any(e.source == "direct" and e.target == "finalize" for e in edges),
                  "an empty queue must bypass the scene loop")


def test_the_phases_before_the_loop_are_chained_in_order():
    edges = {(e.source, e.target) for e in build_graph_for_inspection().get_graph().edges}
    for pair in (("enumerate", "script"), ("script", "narrate"), ("narrate", "direct"), ("direct", "work_one")):
        harness.check(f"{pair[0]} -> {pair[1]}", pair in edges, str(sorted(edges)))


def test_draw_mermaid_needs_no_optional_dependency():
    """draw_ascii() needs `grandalf`; the default suite must not depend on it."""

    rendered = build_graph_for_inspection().get_graph().draw_mermaid()
    harness.check("draw_mermaid works without extra packages", rendered.strip().startswith("---"))
