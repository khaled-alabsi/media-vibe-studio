"""Phase 2: the scriptwriter's narration for every scene, asked until it validates, written to `02_script.json`.

A run that did not ask for this phase reads the file from disk when a later phase it runs needs it, judged by the same
validator, and fails by name when it is missing.
"""

from __future__ import annotations

import dataclasses
import json

from langchain_core.runnables import RunnableConfig

import config as app_config
from graph.graph_state import RunState
from graph.nodes.chain_attempt_loop import chain_attempt_loop_runner
from graph.nodes.retry_loop import attempt_request_builder
from models import output_contract
from models.job_retry_context import JobRetryContext
from models.run_context import RunContext
from schemas import creative_record
from services import call_log_service
from services import chain_dispatch_service
from services import creative_service
from services import dry_run_service
from services import narration_service
from services import performance_log_service
from services import phase_file_service
from services import run_input_service
from services import validation_service
from utils import chain_response_utils

PHASE = "script"
PHASE_NUMBER = output_contract.PHASE_NUMBERS[PHASE]
# The later phases that read this phase's file: the narration, the director's check and the scene loop.
READER_PHASE_NUMBERS = tuple(output_contract.PHASE_NUMBERS[name] for name in ("narrate", "direct", "work"))
# The scriptwriter's call: its message builder, schema, record writer and validator.
SCRIPT_KIND = "script"
# Which validator judges this phase's file on disk, with no call behind it.
SCRIPT_FILE_KIND = "script-file"
# The role whose model writes the narration.
SCRIPT_ROLE = "scriptwriter"
# How many times the scriptwriter may write the one revision round before its accepted script is kept as it was.
REVISION_ATTEMPTS = 2


def _end(ctx: RunContext,
         state: RunState,
         status: str) -> dict:
    ctx.store.set_phase(PHASE, status)

    return {"phases": {**state.get("phases", {}), PHASE: status}}


def _build_script_job(ctx: RunContext) -> JobRetryContext:
    run_input = run_input_service.read_run_input(ctx.paths.output_root)
    inputs = {"run_input": run_input, "outline": json.loads(ctx.paths.loop_items.read_text(encoding="utf-8")),
              "pace": dataclasses.asdict(narration_service.build_pace(run_input["language"]))}
    script_path = phase_file_service.build_phase_file_path(ctx.paths, PHASE_NUMBER)

    return JobRetryContext(role=SCRIPT_ROLE, phase=PHASE, job_kind=SCRIPT_KIND,
                           snapshot_targets=[script_path, call_log_service.build_call_log_path(ctx.paths, PHASE)],
                           inputs=inputs)


def _rewrite_script(ctx: RunContext,
                    ideas: dict) -> None:
    """Ask the scriptwriter once more, with the accepted script and the ideas for its content and structure, checked by
    code and the fact critic like any script. A script they refuse is set aside and the accepted script, with its fact
    check, is put back, so the phase never ends with less than it had."""

    output_root = ctx.paths.output_root
    script_path = output_root / output_contract.SCRIPT_FILE
    fact_check_path = output_root / output_contract.FACT_CHECK_FILE
    accepted_script = script_path.read_bytes()
    accepted_fact_check = fact_check_path.read_bytes() if fact_check_path.is_file() else None
    job = _build_script_job(ctx)
    job.inputs["revision"] = {"script": json.loads(accepted_script),
                              "proposals": creative_service.pick_proposals(ideas, creative_record.SCRIPTWRITER_STAGE)}
    ctx.log.info(f"phase {PHASE_NUMBER}: the scriptwriter revises the script with the creative worker's ideas")
    total = ctx.store.count_attempts(PHASE, None)
    used = ctx.store.count_attempts_this_life(PHASE, None)
    outcome = chain_attempt_loop_runner.run_chain_attempt_loop(
        ctx, job, slug=None, label="script revision", max_attempts=used + REVISION_ATTEMPTS)
    if outcome.is_accepted:
        creative_service.write_script_revision(output_root, ideas, creative_service.REVISION_DONE)
        ctx.log.info("  the revised script is the script")
        return
    script_path.write_bytes(accepted_script)
    if accepted_fact_check is None:
        fact_check_path.unlink(missing_ok=True)
    else:
        fact_check_path.write_bytes(accepted_fact_check)
    creative_service.write_script_revision(output_root, ideas, creative_service.REVISION_KEPT)
    ctx.log.warning(f"  the revision was refused {outcome.attempts - total} time(s): {outcome.summary}; "
                    f"the accepted script is kept")


def write_script_node(state: RunState,
                      config: RunnableConfig) -> dict:
    ctx: RunContext = config["configurable"]["ctx"]
    is_asked_for = state["first_phase"] <= PHASE_NUMBER <= state["last_phase"]
    is_needed = any(state["first_phase"] <= number <= state["last_phase"] for number in READER_PHASE_NUMBERS)

    # STEP 1: a phase not asked for is read from disk when a later phase needs it, and skipped when none does
    if not is_asked_for or ctx.store.get_phase(PHASE) == "complete":
        if not is_asked_for and not is_needed:
            return {"phases": {**state.get("phases", {}), PHASE: "complete"}}
        on_disk = validation_service.validate_or_report_crash(
            ctx, attempt_request_builder.build_standalone_request(ctx, SCRIPT_FILE_KIND))
        if on_disk.is_acceptable:
            ctx.log.info(f"phase {PHASE_NUMBER}: reading {output_contract.SCRIPT_FILE} from disk")
            return _end(ctx, state, "complete")
        ctx.log.error(f"phase {PHASE_NUMBER} failed: {output_contract.SCRIPT_FILE} is missing or invalid "
                      f"({on_disk.render_summary()}); run `--phase {PHASE_NUMBER}` first")
        return _end(ctx, state, "failed")

    # STEP 2: a dry run renders what the scriptwriter would be sent, and calls nothing
    if state.get("is_dry_run"):
        if not ctx.paths.loop_items.is_file():
            ctx.log.info(f"phase {PHASE_NUMBER}: [dry-run] no outline yet, so no script request to render")
            return {"phases": {**state.get("phases", {}), PHASE: "complete"}}
        request = attempt_request_builder.build_standalone_request(ctx, SCRIPT_KIND, inputs=_build_script_job(ctx).inputs)
        messages = chain_dispatch_service.build_messages(request)
        dry_run_service.describe_dry_run(ctx, PHASE, None, *chain_response_utils.render_prompt_as_text(messages))
        if (ctx.paths.output_root / output_contract.SCRIPT_FILE).is_file():
            creative_messages_list = chain_dispatch_service.build_messages(creative_service.build_creative_request(ctx))
            dry_run_service.describe_dry_run(ctx, creative_service.CREATIVE_ROLE, None,
                                             *chain_response_utils.render_prompt_as_text(creative_messages_list))
        return {"phases": {**state.get("phases", {}), PHASE: "complete"}}

    # STEP 3: ask until the script validates, or the budget is spent
    ctx.log.info("")
    ctx.log.info(f"phase {PHASE_NUMBER}: writing the narration")
    handles = performance_log_service.start_unit(ctx, PHASE, None)
    outcome = chain_attempt_loop_runner.run_chain_attempt_loop(
        ctx, _build_script_job(ctx), slug=None, label="script",
        max_attempts=ctx.store.read_budget("maxAttempts", app_config.settings.budgets.max_attempts))
    status = "complete" if outcome.is_accepted else "failed"
    if outcome.is_accepted:
        # STEP 4: the creative worker reads the accepted script once; the scriptwriter's part of its ideas is one more round
        ideas = creative_service.find_ideas(ctx)
        if ideas is not None and ideas["scriptRevision"] == creative_service.REVISION_PENDING:
            _rewrite_script(ctx, ideas)
    else:
        ctx.log.error(f"phase {PHASE_NUMBER} failed: the script was rejected {outcome.attempts} time(s): {outcome.summary}")
        refused = phase_file_service.set_aside_refused(ctx.paths, PHASE_NUMBER)
        if refused is not None:
            ctx.log.error(f"  the refused script is kept as {refused.name}")
    performance_log_service.record_phase(ctx, PHASE, status, handles)

    return _end(ctx, state, status)
