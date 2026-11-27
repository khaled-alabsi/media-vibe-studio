"""Assembly. Nothing else lives here.

Open this file and the whole run should be readable. Belongs here: nodes, edges, conditional edges,
subgraphs, compile configuration. Does not belong here: prompts, file parsing, business logic,
Pydantic definitions, provider handling.
"""

from __future__ import annotations

import logging
import tempfile
from pathlib import Path

from langgraph.graph import END, START, StateGraph

from agent_client.attempt_budget import AttemptBudget
from graph import routing
from graph.graph_state import RunState
from graph.nodes import choose_shots_node
from graph.nodes import enumerate_items_node
from graph.nodes import finalize_run_node
from graph.nodes import narrate_node
from graph.nodes import write_script_node
from graph.nodes import work_one_node
from models.run_context import RunContext
from models.run_identity import RunIdentity
from models.run_paths import RunPaths
from services.ignore_list_service import IgnoreList
from services.run_store_service import RunStore

__all__ = ["build_graph", "build_graph_for_inspection"]


def build_graph(ctx: RunContext):
    """A factory, not a module-level singleton: the context carries a live store, which is not state
    and may not be checkpointed. No node takes a factory; every one reads `ctx` off the config bound
    here."""

    builder = StateGraph(RunState)

    builder.add_node("enumerate", enumerate_items_node.enumerate_node)       # phase 1, the planner's outline
    builder.add_node("script", write_script_node.write_script_node)          # phase 2, the narration in animations
    builder.add_node("narrate", narrate_node.narrate_node)                   # phase 3, local TTS and measured animation times
    builder.add_node("direct", choose_shots_node.choose_shots_node)          # phase 4, the cast and a shot per animation
    builder.add_node("work_one", work_one_node.work_node)                    # phase 5, one scene per pass: spec, render
    builder.add_node("finalize", finalize_run_node.finalize_node)            # phase 6, the finished MP4

    builder.add_edge(START, "enumerate")
    builder.add_conditional_edges("enumerate", routing.route_after_enumerate, {"script": "script", "failed": END})
    builder.add_conditional_edges("script", routing.route_after_script, {"narrate": "narrate", "failed": END})
    builder.add_conditional_edges("narrate", routing.route_after_narrate, {"direct": "direct", "failed": END})
    builder.add_conditional_edges("direct", routing.route_after_direct,
                                  {"work_one": "work_one", "finalize": "finalize", "done": END, "failed": END})
    builder.add_conditional_edges("work_one", routing.route_queue,
                                  {"work_one": "work_one", "finalize": "finalize", "done": END})
    builder.add_edge("finalize", END)

    return builder.compile().with_config({"configurable": {"ctx": ctx}})


def build_graph_for_inspection():
    """A graph compiled with a throwaway context, for `graph.get_graph().draw_mermaid()`. Compiling
    proves the nodes exist; the render proves they are wired as designed."""

    tmp = Path(tempfile.mkdtemp())
    paths = RunPaths(repository=tmp, module="inspect", output_root_override=tmp / "out")
    identity = RunIdentity(run_id="inspect", repository=str(tmp), module="inspect",
                           output_root=str(paths.output_root))
    ctx = RunContext(repository=tmp, module="inspect", paths=paths,
                     store=RunStore.create(tmp / "run.json", identity, budgets={}, models=[]),
                     run_dir=tmp, log=logging.getLogger("inspect"), budget=AttemptBudget(1, 1, 1, 1),
                     ignore=IgnoreList())

    return build_graph(ctx)
