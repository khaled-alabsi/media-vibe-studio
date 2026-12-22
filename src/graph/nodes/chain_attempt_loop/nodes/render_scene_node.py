"""After the call and before the validator: run the kind's program step (for a scene: compile, render, review).

Everything it produces is a file the validator reads; it decides nothing itself.
"""

from __future__ import annotations

import json
from pathlib import Path

from langchain_core.runnables import RunnableConfig

from graph.graph_state import AttemptState
from graph.nodes.retry_loop import attempt_request_builder
from models import output_contract
from run_state.job_retry_context import JobRetryContext
from run_state.run_context import RunContext
from steps import post_call_service
from validators import scene_validator


def render_scene_node(state: AttemptState,
                      config: RunnableConfig) -> dict:
    ctx: RunContext = config["configurable"]["ctx"]
    job: JobRetryContext = config["configurable"]["job"]
    request = attempt_request_builder.build_attempt_request(ctx, job, state)
    try:
        post_call_service.run_post_call_step(ctx, request)
    except (OSError, RuntimeError, ValueError) as failed:
        # the error goes into the render report the check reads, so the repair is told the cause: written only to
        # the console, the repair saw "the scene was never rendered" and a fix telling it to fix "the part the error
        # names", which it was never shown
        ctx.log.error(f"      build     failed: {type(failed).__name__}: {failed}")
        slug = str(request.inputs.get("slug") or "")
        if slug:
            report_path = (Path(ctx.paths.output_root) / output_contract.SCENES_DIR_NAME / slug
                           / scene_validator.RENDER_REPORT_FILE)
            report_path.parent.mkdir(parents=True, exist_ok=True)
            report_path.write_text(json.dumps({"ok": False, "error": f"the scene could not be built: "
                                                                     f"{type(failed).__name__}: {str(failed)[:400]}"}),
                                   encoding="utf-8")

    return {}
