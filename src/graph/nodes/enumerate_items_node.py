"""Phase 1: the planner's outline, asked until it validates, written to `01_outline.json` and frozen into the store.

Its scenes are the items every later phase loops over, so it is validated hardest and its failure STOPS the run.

A phase that this run was not asked for is READ from its file instead of run, and a missing file is
refused by name. That is the whole mechanism behind `--phase` and `--from`.

A fresh outline writes its phase line to `performance.jsonl` (`services/performance_log_service.py`).
"""

from __future__ import annotations

from langchain_core.runnables import RunnableConfig

import config as app_config
from graph.graph_state import RunState
from graph.nodes.chain_attempt_loop import chain_attempt_loop_runner
from graph.nodes.retry_loop import attempt_request_builder
from models import output_contract
from models.job_retry_context import JobRetryContext
from models.run_context import RunContext
from models.run_errors import BadTarget
from services import call_log_service
from services import chain_dispatch_service
from services import dry_run_service
from services import performance_log_service
from services import phase_file_service
from services import run_input_service
from services import run_resume_service
from services import validation_service
from services import video_format_service
from utils import chain_response_utils
from validators import loop_items_validator

PHASE = "enumerate"
PHASE_NUMBER = output_contract.PHASE_NUMBERS[PHASE]
# The item loop is the one reader of this phase's queue.
WORK_PHASE_NUMBER = output_contract.PHASE_NUMBERS["work"]

# Which validator judges this phase's file on disk, with no call behind it. NOT the phase.
ENUMERATE_KIND = "enumerate"
# The planner's call: its message builder, schema, record writer and validator.
OUTLINE_KIND = "outline"
# The role whose model plans the scenes.
OUTLINE_ROLE = "planner"


def _mark_failed(ctx: RunContext,
                 state: RunState,
                 reason: str) -> dict:
    ctx.log.error(f"phase {PHASE_NUMBER} failed: {reason}")
    ctx.store.set_phase(PHASE, "failed")

    return {"phases": {**state.get("phases", {}), PHASE: "failed"}}


def _finish_phase(ctx: RunContext,
                  state: RunState) -> dict:
    """Freeze what is on disk into the store and hand the item loop its queue. Both ways into a
    finished phase 1 end here, the fresh enumeration and the file read back, because there is one
    answer to "phase 1 is done, now what"."""

    # The store is seeded ONCE per run. A resume finds its items already there, with the statuses
    # they reached, and seeding again would reset every finished item to pending.
    if not ctx.store.list_items():
        try:
            enumerated = loop_items_validator.read_loop_items(ctx.paths)
        except (OSError, ValueError) as exc:
            return _mark_failed(ctx, state, f"re-reading the accepted enumeration: {exc}")
        ctx.store.seed_items([{**entry, "status": "skipped" if entry["ignored"] else entry.get("status", "pending")}
                              for entry in ctx.ignore.apply(enumerated.get("items", []))])
    # An item whose record is in the item phase's file is written, whatever the store says: that record is what the
    # item phase produces, and asking for it again pays for every one twice. An item named on the command line is
    # asked again. Done on every pass, not only when the store is first seeded.
    items = ctx.store.list_items()
    for slug in run_resume_service.list_written_slugs(ctx.paths):
        if slug in items and items[slug].get("status") == "pending" and slug not in (ctx.selected_slugs or []):
            ctx.store.set_item_status(slug, "written", attempts=0)
    ctx.store.set_phase(PHASE, "complete")
    ctx.log.info(f"phase {PHASE_NUMBER}: {len(ctx.store.list_items())} scene(s)")

    # An item phase the run records complete is not run again unless items are named: `--from` past items left
    # without records is the operator's decision, and a later plain `--resume` keeps it. Named items are queued
    # whatever their status, an accepted one included.
    is_work_done = ctx.store.get_phase("work") == "complete" and not ctx.selected_slugs
    queue = [] if is_work_done else ctx.store.list_pending_queue(ctx.selected_slugs or None)

    return {"phases": {**state.get("phases", {}), PHASE: "complete"}, "queue": queue}


def _build_outline_job(ctx: RunContext) -> JobRetryContext:
    """The planner's call as data: what it reads, what it writes, which instruction and validator it uses."""

    run_input = run_input_service.read_run_input(ctx.paths.output_root)
    inputs = {"run_input": run_input, "allowed": video_format_service.find_worker_templates(run_input)}

    return JobRetryContext(role=OUTLINE_ROLE, phase=PHASE, job_kind=OUTLINE_KIND,
                           snapshot_targets=[ctx.paths.loop_items, call_log_service.build_call_log_path(ctx.paths, PHASE)],
                           inputs=inputs)


def _enumerate_fresh(ctx: RunContext,
                     state: RunState) -> dict:
    """Ask the planner for the outline until it validates, then freeze its scenes into the store."""

    ctx.log.info("")
    ctx.log.info(f"phase {PHASE_NUMBER}: planning the scenes")
    try:
        job = _build_outline_job(ctx)
    except BadTarget as missing:
        return _mark_failed(ctx, state, str(missing))
    outcome = chain_attempt_loop_runner.run_chain_attempt_loop(
        ctx, job, slug=None, label="outline",
        max_attempts=ctx.store.read_budget("maxAttempts", app_config.settings.budgets.max_attempts))
    if not outcome.is_accepted:
        refused = phase_file_service.set_aside_refused(ctx.paths, PHASE_NUMBER)
        kept = f"; the refused outline is kept as {refused.name}" if refused is not None else ""
        return _mark_failed(ctx, state, f"the outline was rejected {outcome.attempts} time(s): {outcome.summary}{kept}")

    return _finish_phase(ctx, state)


def _render_outline_request(ctx: RunContext,
                            state: RunState) -> dict:
    """A dry run with no outline yet: render what the planner would be sent, and stop before the scenes."""

    request = attempt_request_builder.build_standalone_request(ctx, OUTLINE_KIND, inputs=_build_outline_job(ctx).inputs)
    system_text, human_text = chain_response_utils.render_prompt_as_text(chain_dispatch_service.build_messages(request))
    dry_run_service.describe_dry_run(ctx, PHASE, None, system_text, human_text)

    return {"phases": {**state.get("phases", {}), PHASE: "complete"}, "queue": []}


def enumerate_node(state: RunState,
                   config: RunnableConfig) -> dict:
    ctx: RunContext = config["configurable"]["ctx"]
    is_asked_for = state["first_phase"] <= PHASE_NUMBER <= state["last_phase"]
    is_finished_in_this_run = ctx.store.get_phase(PHASE) == "complete"

    # STEP 0: a run that asks for neither this phase nor the item loop has no use for the item list.
    # `--phase` on a LATER phase then needs only that phase's own input file, and is not refused for
    # a file it would never read.
    is_queue_needed = state["first_phase"] <= WORK_PHASE_NUMBER <= state["last_phase"]
    if not is_asked_for and not is_queue_needed:
        return {"phases": {**state.get("phases", {}), PHASE: "complete"}, "queue": []}

    # STEP 1: a phase this run was not asked for, or already finished, or is only rehearsing, is READ
    # from its file. What is on DISK decides, judged by exactly what a fresh enumeration is judged by.
    if not is_asked_for or is_finished_in_this_run or state.get("is_dry_run"):
        on_disk = validation_service.validate_or_report_crash(
            ctx, attempt_request_builder.build_standalone_request(ctx, ENUMERATE_KIND))
        if on_disk.is_acceptable:
            ctx.log.info(f"phase {PHASE_NUMBER}: reading {output_contract.LOOP_ITEMS_FILE} from disk")

            return _finish_phase(ctx, state)
        if state.get("is_dry_run"):
            return _render_outline_request(ctx, state)

        return _mark_failed(ctx, state,
                            f"{phase_file_service.build_phase_file_path(ctx.paths, PHASE_NUMBER)} is missing "
                            f"or invalid ({on_disk.render_summary()}). It is written by phase {PHASE_NUMBER}: "
                            f"run `--phase {PHASE_NUMBER}` first.")

    # STEP 2: enumerate in plain code, write and judge the numbered file, and log how long it took
    handles = performance_log_service.start_unit(ctx, PHASE, None)
    update = _enumerate_fresh(ctx, state)
    performance_log_service.record_phase(ctx, PHASE, update["phases"][PHASE], handles)

    return update
