"""Render the messages, record exactly what was sent, make ONE model call, and put what came back on
disk: the call log always, the record only when an answer parsed.

Everything this node returns is a process fact. None of it decides whether the work was done.
"""

from __future__ import annotations

import time

from langchain_core.runnables import RunnableConfig

import config as app_config
from graph.graph_state import AttemptState
from graph.nodes.retry_loop import attempt_request_builder
from run_state.job_retry_context import JobRetryContext
from run_state.run_context import RunContext
from services import call_log_service
from steps import chain_dispatch_service
from utils import chain_response_utils

# How a reply ends when it was stopped before its answer: at the host's output limit, or by the program's loop check
_LIMIT_FINISHES = ("length", chain_response_utils.LOOPED)


def _read_window(ctx: RunContext,
                 role: str) -> int | None:
    """The context window this role's model is loaded with, so the unit's line can say how full a call made it."""

    if role in ctx.role_windows:
        return ctx.role_windows[role]

    return app_config.settings.resolve_model_for(role).num_ctx if role in app_config.ROLES else None


def invoke_chain_node(state: AttemptState,
                      config: RunnableConfig) -> dict:
    ctx: RunContext = config["configurable"]["ctx"]
    job: JobRetryContext = config["configurable"]["job"]
    log = job.handles.log
    name = state.get("slug") or job.phase

    # STEP 1: render this attempt's messages and record exactly what is about to be sent
    request = attempt_request_builder.build_attempt_request(ctx, job, state)
    messages = chain_dispatch_service.build_messages(request)
    system_text, human_text = chain_response_utils.render_prompt_as_text(messages)
    log.write_system_prompt(system_text)
    log.write_human_message(human_text)
    log.write_invocation({"role": job.role, "jobKind": request.job_kind, "phase": job.phase, "slug": state.get("slug"),
                          "attempt": state["attempt"],
                          "model": type(ctx.model).__name__ if ctx.model is not None else f"role:{job.role}"})

    # STEP 2: make the one call this attempt is
    result = chain_dispatch_service.invoke_chain(ctx.model, job.role, request.job_kind, messages, log.directory)

    # STEP 3: put the whole call on disk BEFORE anything judges it, then the record if one parsed.
    # The call log is written even when the call raised: it is the only evidence of why.
    call_log_service.write_call_log(call_log_service.build_call_log_path(ctx.paths, name), {
        "phase": job.phase, "slug": state.get("slug"), "attempt": state["attempt"], "role": job.role,
        "request": {"system": system_text, "human": human_text},
        "response": result.as_call_log()})
    # `startedAtS` is what a phase with no unit lines finds its calls by; without it phases 1 and 2 printed "no model
    # call" though each had made one
    call_log_service.append_call_metrics(ctx.run_dir, {
        "phase": job.phase, "slug": state.get("slug"), "attempt": state["attempt"],
        "startedAtS": round(time.time() - result.duration_s, 3), **result.as_speed_dict(),
        "durationS": round(result.duration_s, 1), "finishReason": result.finish_reason,
        "windowTokens": _read_window(ctx, job.role)})
    if result.parsed is not None:
        chain_dispatch_service.write_record(request, result.parsed)
    job.handles.result = result

    return {"model_calls": 1, "tool_calls": 0, "duration_s": result.duration_s,
            "limit_hit": result.finish_reason if result.finish_reason in _LIMIT_FINISHES else ""}
