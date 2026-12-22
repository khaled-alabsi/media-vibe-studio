# <!-- sync: seed/models.job_retry_context v1 -->
"""What ONE JOB's retry loop needs that `RunContext` does not already hold.

`JobRetryContext` describes the **job**, as DATA: which role runs it, which kind of prompt and
validator it uses, which phase it belongs to, what to snapshot, and the facts its phase computed.
Nothing else, and nothing callable - the prompt and the validator are looked up by kind in
`services/prompt_service.py` and `steps/validation_service.py`.

**It never re-declares a field `RunContext` already holds.** The repository, the output root, the run
directory, the store, the budget, the control check and the model all live on the run context, and
the driver takes both - `run_attempt_loop(ctx, job, ...)`. Copying those seven in here looks like
decoupling and is not: it is a second declaration of the same seven facts, retyped at every
construction site, and it makes this carrier answer two questions at once - "what handles does the
run have?" and "what is this step's job?".

`JobRetryHandles` is the per-attempt scratch - the open attempt directory and the snapshot. The JOB
holds it, so a validator that needs this attempt's snapshot reads it from here and `validate()` takes
no argument that three of four jobs would ignore. Reassigned every attempt, discarded with the job.
It is deliberately NOT module-level state keyed by attempt number: that shape breaks the moment two
items run concurrently, and it makes a single node impossible to test in isolation.

Carriers only. The request an attempt is built from is assembled in
`graph/nodes/retry_loop/attempt_request_builder.py`, which is why this module can be imported by name. It sits beside the
log and the snapshot its handles are typed with, above the plain data classes of `models/`.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from agent_client.agent_result import AgentRunResult
from run_state.artifact_snapshot_service import Snapshot
from run_state.attempt_log_service import AttemptLog

__all__ = ["JobRetryContext", "JobRetryHandles", "JobRetryOutcome"]


@dataclass
class JobRetryContext:
    """One job's description. Passed alongside `RunContext`, never built by copying out of it."""

    role: str
    phase: str
    # Which prompt builder and which validator this job uses - see `services/prompt_service.py`.
    # NOT the phase: two steps of one phase share a phase name and have nothing else in common.
    job_kind: str
    # what to snapshot before, and capture after, each attempt
    snapshot_targets: list[Path]
    # The facts this phase computed that its prompt or its validator needs. Data, never a
    # callback: what a prompt was built from is then loggable and comparable across attempts.
    inputs: dict = field(default_factory=dict)
    # This job's per-attempt handles: the log, the snapshot and the worker result the
    # attempt writes. A validator that needs the snapshot reads it from here.
    handles: JobRetryHandles = field(default_factory=lambda: JobRetryHandles())
    should_restore_on_reject: bool = False
    # The kind an attempt after a refusal uses when `repair_target` (the last answer's file) is on disk: the worker
    # edits that answer instead of writing it again. None: every attempt is asked whole.
    repair_kind: str | None = None
    repair_target: Path | None = None
    # Why the first attempt is asked, when a later step judged an answer already accepted (the final critic sending a
    # scene back with its own finding). Empty: the first attempt starts from the last life's refusal, if any.
    first_findings: list[dict] = field(default_factory=list)


@dataclass
class JobRetryHandles:
    """One attempt's non-state handles."""

    log: AttemptLog | None = None
    snapshot: Snapshot | None = None
    result: AgentRunResult | None = None


@dataclass
class JobRetryOutcome:
    is_accepted: bool
    attempts: int
    findings: list[dict] = field(default_factory=list)
    summary: str = ""
    decision: str = "exhausted"
