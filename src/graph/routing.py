"""Every conditional edge. Pure functions of state, so each is a one-line unit test.

The return annotations are the documentation. Keep them exact.

A phase-file pipeline routes on TWO things: what the queue holds, and which phases this run was
asked for. `done` is the edge out of the graph for a run told to stop before the last phase.
"""

from __future__ import annotations

from typing import Literal

from graph.graph_state import RunState
from models import output_contract

WORK_PHASE_NUMBER = output_contract.PHASE_NUMBERS["work"]
FINALIZE_PHASE_NUMBER = output_contract.PHASE_NUMBERS["finalize"]


def _is_selected(state: RunState,
                 number: int) -> bool:
    return state.get("first_phase", 1) <= number <= state.get("last_phase", FINALIZE_PHASE_NUMBER)


def _route_past_the_loop(state: RunState) -> Literal["finalize", "done"]:
    return "finalize" if _is_selected(state, FINALIZE_PHASE_NUMBER) else "done"


def route_after_enumerate(state: RunState) -> Literal["script", "failed"]:
    """Phase 1's failure stops the run: every later phase is built on its output."""

    if state.get("phases", {}).get("enumerate") != "complete":
        return "failed"

    return "script"


def route_after_script(state: RunState) -> Literal["narrate", "failed"]:
    """Without a script there is nothing to speak or to draw."""

    if state.get("phases", {}).get("script") != "complete":
        return "failed"

    return "narrate"


def route_after_narrate(state: RunState) -> Literal["direct", "failed"]:
    """Without measured animation times there is nothing to plan or time; with them, on to the director."""

    if state.get("phases", {}).get("narrate") != "complete":
        return "failed"

    return "direct"


def route_after_direct(state: RunState) -> Literal["work_one", "finalize", "done", "failed"]:
    """Without the director's plan no scene can be designed; with it, into the scene loop or past it."""

    # The edge INTO the loop carries the same emptiness check as the loop-back edge. An empty queue is
    # the normal state of a dry run and of a resume where every item is terminal, and entering the
    # loop node without a guaranteed item is an IndexError.

    if state.get("phases", {}).get("direct") != "complete":
        return "failed"
    if _is_selected(state, WORK_PHASE_NUMBER) and state.get("queue"):
        return "work_one"

    return _route_past_the_loop(state)


def route_queue(state: RunState) -> Literal["work_one", "finalize", "done"]:
    """The item loop. Guarded exactly as `route_after_enumerate` is, so neither admits an empty queue."""

    if state.get("is_drained"):
        return _route_past_the_loop(state)
    if _is_selected(state, WORK_PHASE_NUMBER) and state.get("cursor", 0) < len(state.get("queue", [])):
        return "work_one"

    return _route_past_the_loop(state)
