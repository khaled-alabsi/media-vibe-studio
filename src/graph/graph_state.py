"""The state contracts. The test for a field: does a LATER node or routing function read it?

If not, it is a local variable. Nothing here holds a formatted prompt, a model name, a temperature
or a path that could be derived: those belong to config, to the prompt layer, or to a local.

The chain-pipeline form of the base state. It adds the two numbers a phase-file pipeline routes on,
`first_phase` and `last_phase`, which the run command sets from `--phase`, `--from` and `--to`.
"""

from __future__ import annotations

from typing import Annotated, Literal, TypedDict

ItemStatus = Literal["pending", "analyzed", "written", "skipped", "blocked"]
Decision = Literal["accepted", "retry", "exhausted", "stopped"]


class RunState(TypedDict, total=False):
    """The outer graph's contract. Every field names its reader."""

    phases: dict[str, str]                                  # read by routing: did phase 1 complete?
    queue: list[str]                                        # read by the work node and by routing
    cursor: int                                             # read by the work node and by routing
    first_phase: int                                        # read by every phase node: run it, or read its file?
    last_phase: int                                         # read by routing: where does this run stop?

    written: Annotated[list[str], lambda a, b: a + b]       # read by the run command's closing report
    blocked: Annotated[list[str], lambda a, b: a + b]       # read by the run command's closing report
    is_drained: bool                                        # read by routing
    is_dry_run: bool                                        # read by every phase node


def new_run_state(first_phase: int,
                  last_phase: int,
                  is_dry_run: bool = False) -> RunState:
    """The state a run starts from. The contract's own module is the one place that knows it, so a
    field added here reaches every caller."""

    return RunState(
        phases={},
        queue=[],
        cursor=0,
        first_phase=first_phase,
        last_phase=last_phase,
        written=[],
        blocked=[],
        is_drained=False,
        is_dry_run=is_dry_run,
    )


class AttemptState(TypedDict, total=False):
    """One attempt's subgraph. `findings` is what the runner reads and the retry message quotes."""

    slug: str
    phase: str
    label: str
    attempt: int
    max_attempts: int
    is_repairing: bool
    was_rolled_back: bool
    findings: list[dict]
    checks_run: list[str]
    decision: Decision
    summary: str
    tool_calls: int
    model_calls: int
    duration_s: float
    limit_hit: str
