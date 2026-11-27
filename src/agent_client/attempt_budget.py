# <!-- sync: seed/agent_client.attempt_budget v1 -->
"""One attempt's budget: how much a worker may spend before the orchestrator takes over.

A carrier, so the four numbers travel together and a caller cannot pass three of them. It is here
rather than in `models/` because `agent_client/` is the portable half - it must drop into the next
playbook without dragging this playbook's model layer behind it.

Named for what it bounds. `AttemptBudget` said nothing about limits of WHAT, and the module that held it
also held a deadline, two exception types and three middleware factories.
"""

from __future__ import annotations

from dataclasses import dataclass


__all__ = ["AttemptBudget"]


@dataclass(frozen=True)
class AttemptBudget:
    model_calls: int
    tool_calls: int
    # Sized against the SUM of the call budgets with margin, never against either one alone:
    # `create_agent`'s internal graph burns more than one recursion step per round trip, so a
    # limit that looks generous beside `model_calls` saturates at a fraction of it and fails with
    # a raw GraphRecursionError instead of the graceful stop the call-budget middleware produces.
    recursion_limit: int
    attempt_timeout_s: int
    # The same tool call (name and arguments) this many times within its last 2x calls ends the
    # attempt as a limit. 0 disables it.
    repeat_limit: int = 6

    @classmethod
    def from_budgets(cls,
                     budgets) -> "AttemptBudget":
        """Build from any object exposing the four budget fields."""

        # Takes the object rather than importing a playbook's `settings`: the toolkit must not know
        # where a playbook keeps its configuration, or it stops being droppable into the next one.

        return cls(model_calls=budgets.model_calls, tool_calls=budgets.tool_calls,
                   recursion_limit=budgets.recursion_limit,
                   attempt_timeout_s=budgets.attempt_timeout_s)
