"""The director's phase: one plan for the whole video, asked until it validates, written to `04_direction.json`.

The plan names the cast every scene draws, each scene's template and one shot per animation. Once it is accepted, the casting
agent judges each cast member's picture and the look it chooses is written into the plan's cast (`04_casting.json` holds
its decisions). A run that did not ask for this phase reads the file from disk when the scene phase needs it, judged by
the same validator, and fails by name when it is missing; a plan written before casting existed has no `look` and is
drawn as before.
"""

from __future__ import annotations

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
from services import casting_service
from services import chain_dispatch_service
from services import creative_service
from services import dry_run_service
from services import performance_log_service
from services import phase_file_service
from services import run_input_service
from services import validation_service
from services import video_format_service
from utils import chain_response_utils

PHASE = "direct"
PHASE_NUMBER = output_contract.PHASE_NUMBERS[PHASE]
# The later phase that reads this phase's file: the scene loop.
READER_PHASE_NUMBERS = (output_contract.PHASE_NUMBERS["work"],)
# The director's call: its message builder, schema, record writer and validator.
DIRECT_KIND = "direct"
# Which validator judges this phase's file on disk, with no call behind it.
DIRECT_FILE_KIND = "direct-file"
# The role whose model plans the pictures.
DIRECT_ROLE = "director"


def _end(ctx: RunContext,
         state: RunState,
         status: str) -> dict:
    ctx.store.set_phase(PHASE, status)

    return {"phases": {**state.get("phases", {}), PHASE: status}}


def _build_direction_job(ctx: RunContext) -> JobRetryContext:
    outline = json.loads(ctx.paths.loop_items.read_text(encoding="utf-8"))
    timing = phase_file_service.read_phase_file(ctx.paths, output_contract.PHASE_NUMBERS["narrate"])
    script = phase_file_service.read_phase_file(ctx.paths, output_contract.PHASE_NUMBERS["script"])
    run_input = run_input_service.read_run_input(ctx.paths.output_root)
    inputs = {"outline": outline, "timing": timing, "allowed": video_format_service.find_worker_templates(run_input),
              "characters": script.get("characters") or [],
              "output_kind": run_input["outputKind"], "owner_request": run_input["request"],
              "ideas": creative_service.pick_proposals(creative_service.read_ideas(ctx.paths.output_root),
                                                       creative_record.DIRECTOR_STAGE)}
    direction_path = phase_file_service.build_phase_file_path(ctx.paths, PHASE_NUMBER)

    return JobRetryContext(role=DIRECT_ROLE, phase=PHASE, job_kind=DIRECT_KIND,
                           snapshot_targets=[direction_path, call_log_service.build_call_log_path(ctx.paths, PHASE)],
                           inputs=inputs)


def choose_shots_node(state: RunState,
                      config: RunnableConfig) -> dict:
    """Ask the director for the cast, each scene's template and one shot per animation, or read the plan from disk."""

    ctx: RunContext = config["configurable"]["ctx"]
    is_asked_for = state["first_phase"] <= PHASE_NUMBER <= state["last_phase"]
    is_needed = any(state["first_phase"] <= number <= state["last_phase"] for number in READER_PHASE_NUMBERS)

    # STEP 1: a phase not asked for is read from disk when a later phase needs it, and skipped when none does
    if not is_asked_for or ctx.store.get_phase(PHASE) == "complete":
        if not is_asked_for and not is_needed:
            return {"phases": {**state.get("phases", {}), PHASE: "complete"}}
        on_disk = validation_service.validate_or_report_crash(
            ctx, attempt_request_builder.build_standalone_request(ctx, DIRECT_FILE_KIND))
        if on_disk.is_acceptable:
            ctx.log.info(f"phase {PHASE_NUMBER}: reading {output_contract.DIRECTION_FILE} from disk")
            return _end(ctx, state, "complete")
        ctx.log.error(f"phase {PHASE_NUMBER} failed: {output_contract.DIRECTION_FILE} is missing or invalid "
                      f"({on_disk.render_summary()}); run `--phase {PHASE_NUMBER}` first")
        return _end(ctx, state, "failed")

    # STEP 2: a dry run renders what the director would be sent, and calls nothing
    if state.get("is_dry_run"):
        timing_path = phase_file_service.build_phase_file_path(ctx.paths, output_contract.PHASE_NUMBERS["narrate"])
        if not timing_path.is_file():
            ctx.log.info(f"phase {PHASE_NUMBER}: [dry-run] no narration timing yet, so no plan request to render")
            return {"phases": {**state.get("phases", {}), PHASE: "complete"}}
        request = attempt_request_builder.build_standalone_request(ctx, DIRECT_KIND,
                                                                   inputs=_build_direction_job(ctx).inputs)
        messages = chain_dispatch_service.build_messages(request)
        dry_run_service.describe_dry_run(ctx, PHASE, None, *chain_response_utils.render_prompt_as_text(messages))
        return {"phases": {**state.get("phases", {}), PHASE: "complete"}}

    # STEP 3: ask until the plan validates, or the budget is spent
    ctx.log.info("")
    ctx.log.info(f"phase {PHASE_NUMBER}: planning the pictures")
    handles = performance_log_service.start_unit(ctx, PHASE, None)
    outcome = chain_attempt_loop_runner.run_chain_attempt_loop(
        ctx, _build_direction_job(ctx), slug=None, label="direction",
        max_attempts=ctx.store.read_budget("maxAttempts", app_config.settings.budgets.max_attempts))
    status = "complete" if outcome.is_accepted else "failed"
    if outcome.is_accepted and app_config.settings.render.is_casting_on:
        # STEP 4: the casting agent sees each cast member's real picture and keeps only looks a viewer would name
        casting_service.choose_cast_looks(ctx)
    if not outcome.is_accepted:
        ctx.log.error(f"phase {PHASE_NUMBER} failed: the plan was rejected {outcome.attempts} time(s): {outcome.summary}")
        refused = phase_file_service.set_aside_refused(ctx.paths, PHASE_NUMBER)
        if refused is not None:
            ctx.log.error(f"  the refused plan is kept as {refused.name}")
    performance_log_service.record_phase(ctx, PHASE, status, handles)

    return _end(ctx, state, status)
