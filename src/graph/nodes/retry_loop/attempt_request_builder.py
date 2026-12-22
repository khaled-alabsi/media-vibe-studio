# <!-- sync: seed/graph.nodes.retry_loop.attempt_request_builder v1 -->
"""The one place an attempt's request is assembled from the run, the job and the attempt state.

Two callers - the worker node and the validate node - need the same `AttemptRequest` for the same
attempt, and a dry run or a `verify` needs one with no job behind it. Assembling it here means no
caller pairs one job's kind with another's inputs, and what was asked is one loggable object.
"""

from __future__ import annotations

from models.attempt_request import AttemptRequest
from run_state.job_retry_context import JobRetryContext
from run_state.run_context import RunContext

__all__ = ["build_attempt_request", "build_standalone_request"]


def build_standalone_request(ctx: RunContext,
                             job_kind: str,
                             inputs: dict | None = None) -> AttemptRequest:
    """A one-off request with no job behind it - a dry run rendering what a worker WOULD be sent, or a
    verify judging disk right now. Attempt 1, no findings, nothing to repair."""

    return AttemptRequest(job_kind=job_kind,
                          attempt=1,
                          repository=ctx.repository,
                          module=ctx.module,
                          paths=ctx.paths,
                          ignore=ctx.ignore,
                          inputs=inputs or {})


def build_attempt_request(ctx: RunContext,
                          job: JobRetryContext,
                          state: dict) -> AttemptRequest:
    """This attempt, as data: the run facts a prompt is written from, the job's own description, and
    what the last attempt got wrong. The one place the three meet, so no caller assembles them by
    hand and none can pass a mismatched pair."""

    # a repair attempt is its own kind: its own request, answer schema and record writer, the same checks after
    is_repairing = bool(state.get("is_repairing")) and job.repair_kind is not None

    return AttemptRequest(job_kind=job.repair_kind if is_repairing else job.job_kind,
                          attempt=state["attempt"],
                          repository=ctx.repository,
                          module=ctx.module,
                          paths=ctx.paths,
                          ignore=ctx.ignore,
                          inputs=job.inputs,
                          findings=state.get("findings", []),
                          sent_back_findings=job.first_findings,
                          is_repairing=state.get("is_repairing", False),
                          was_rolled_back=state.get("was_rolled_back", False))
