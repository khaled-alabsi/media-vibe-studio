"""Driving the chain attempt subgraph until the record is accepted or the budget is spent.

A loop here and not a cycle in the subgraph, for the agent loop's reason: attempts are counted from
the store on disk, and a cycle would make a checkpoint a second source of that count.

A rejected attempt is asked again with the findings of the attempt before it. A job with a `repair_kind` is asked
for edits to its last answer instead, when that answer is on disk: a near-miss is worth editing, not writing again.
"""

from __future__ import annotations

from typing import Literal

from agent_client.agent_errors import ControlStop
from graph.nodes.chain_attempt_loop import chain_attempt_loop_graph
from models import output_contract
from run_state.job_retry_context import JobRetryContext, JobRetryOutcome
from run_state.run_context import RunContext
from services import phase_file_service
from steps import validation_service
from utils import finding_text_utils

# the phases whose one file is the whole answer of one job: the plan and the script (the direction's file is also read
# by the casting step of the same phase, so it is set aside only when the phase ends)
WHOLE_FILE_PHASES = ("enumerate", "script")

__all__ = ["run_chain_attempt_loop"]


def _decide_next_action(findings: list[dict],
                        attempt: int,
                        max_attempts: int) -> Literal["accept", "accept_soft", "retry", "exhausted"]:
    """Acceptance first, then budget: the last attempt is accepted when all its findings are soft ones. A check that
    crashed is a fault of the program, not of the answer: no further attempt (a paid model call) can fix it."""

    if not findings:
        return "accept"
    if any(finding.get("code") == validation_service.CRASH_CODE for finding in findings):
        return "exhausted"
    if attempt >= max_attempts:
        return "accept_soft" if all(finding.get("soft") for finding in findings) else "exhausted"

    return "retry"


def _should_repair(findings: list[dict],
                   job: JobRetryContext) -> bool:
    """Whether the next attempt edits the last answer: after a refusal, for a job that can repair, with the answer on
    disk to edit."""

    return bool(findings) and job.repair_kind is not None and job.repair_target is not None \
        and job.repair_target.is_file()


def run_chain_attempt_loop(ctx: RunContext,
                           job: JobRetryContext,
                           slug: str | None,
                           label: str,
                           max_attempts: int) -> JobRetryOutcome:
    """Drive the subgraph until accepted or out of budget. The job's `first_findings`, when it has any, are why the
    first attempt is asked: a step that judged an accepted answer later sends it back with its own finding."""

    # The budget is per life of the run; the attempt numbers go on from the run's total, so no attempt's logs are
    # written over. A step blocked in one life is asked again on the resume, which is what `--resume` promises.
    total = ctx.store.count_attempts(job.phase, slug)
    used = ctx.store.count_attempts_this_life(job.phase, slug)
    if used >= max_attempts:
        return JobRetryOutcome(False, total, [], "retry budget already spent", "exhausted")

    # A new life starts from the rejection that ended the last one, so the retry knows why
    earlier = ctx.store.list_attempts_for(job.phase, slug) if used == 0 and total else []
    findings: list[dict] = list((earlier[-1].get("validation") or {}).get("findings") or []) if earlier else []
    if job.first_findings:
        findings = list(job.first_findings)
    summary = ""

    for attempt in range(total + 1, total + max_attempts - used + 1):
        # Safe to stop here: no attempt has started, so nothing is charged.
        if ctx.control_check is not None and ctx.control_check() == "stop":
            raise ControlStop(f"stopped before attempt {attempt} of {label}")

        result = chain_attempt_loop_graph.build_chain_attempt_graph(ctx, job).invoke({
            "slug": slug, "phase": job.phase, "label": label,
            "attempt": attempt, "max_attempts": max_attempts,
            "findings": findings, "is_repairing": _should_repair(findings, job), "was_rolled_back": False,
        })

        findings = result.get("findings", [])
        summary = result.get("summary", "")
        decision = _decide_next_action(findings, used + attempt - total, max_attempts)

        if decision == "accept":
            return JobRetryOutcome(True, attempt, [], summary, "accepted")
        if decision == "accept_soft":
            ctx.log.warning(f"  {label} attempt {attempt} accepted with findings that break nothing: "
                            f"{finding_text_utils.render_for_console(findings)}")
            return JobRetryOutcome(True, attempt, [], summary, "accepted")
        # Why it was rejected, on the console: without it an item asked three times reads as a slow model rather
        # than as a check to look at.
        ctx.log.warning(f"  {label} attempt {attempt} rejected: {finding_text_utils.render_for_console(findings)}")
        # the refused plan or script is moved off the accepted file's name at once: a run stopped before the next
        # attempt was resumed, found the refused script under the accepted name, and spoke its wrong fact
        if job.phase in WHOLE_FILE_PHASES and slug is None:
            phase_file_service.set_aside_refused(ctx.paths, output_contract.PHASE_NUMBERS[job.phase])
        if decision == "exhausted":
            return JobRetryOutcome(False, attempt, findings, summary, "exhausted")

    return JobRetryOutcome(False, max_attempts, findings, summary, "exhausted")
