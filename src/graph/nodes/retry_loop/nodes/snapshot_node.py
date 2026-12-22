# <!-- sync: seed/graph.nodes.retry_loop.nodes.snapshot_node v1 -->
"""Claim this attempt's log directory and snapshot what it may overwrite.

Taken BEFORE the worker runs, which is what lets a rejected attempt be undone completely.
"""

from __future__ import annotations

from langchain_core.runnables import RunnableConfig

from graph.graph_state import AttemptState
from run_state import attempt_log_service
from run_state.artifact_snapshot_service import Snapshot
from run_state.job_retry_context import JobRetryContext
from run_state.run_context import RunContext


def snapshot_node(state: AttemptState,
                  config: RunnableConfig) -> dict:
    ctx: RunContext = config["configurable"]["ctx"]
    job: JobRetryContext = config["configurable"]["job"]

    job.handles.log = attempt_log_service.claim_attempt_dir(ctx.run_dir, job.phase, state.get("slug"),
                                    state["attempt"])
    job.handles.snapshot = (Snapshot.take(job.snapshot_targets, job.handles.log.input_snapshot)
                        if job.snapshot_targets else None)

    return {}
