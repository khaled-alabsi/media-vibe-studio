"""The program work that follows a call, by job kind: for a scene's spec, compile, render, measure and review it."""

from __future__ import annotations

from typing import Callable

from models.attempt_request import AttemptRequest
from models.run_context import RunContext
from services import fact_check_service
from services import scene_build_service

# kind -> the program step run after its call and before its validator; None for a kind whose record is judged as
# written. An unknown kind raises: a job wired to no row would skip its build and be judged on stale files.
POST_CALL_STEPS: dict[str, Callable[[RunContext, AttemptRequest], None] | None] = {
    "outline": None,
    "script": fact_check_service.check_script_facts,         # the fact critic reads each script answer
    "direct": None,
    "visualize": scene_build_service.build_scene,
    "enhance": scene_build_service.build_scene,              # the edited spec is built exactly as a whole one
}

__all__ = ["POST_CALL_STEPS", "run_post_call_step"]


def run_post_call_step(ctx: RunContext,
                       request: AttemptRequest) -> None:
    """Run the kind's post-call step, when it has one."""

    if request.job_kind not in POST_CALL_STEPS:
        raise KeyError(f"no post-call row for chain job kind {request.job_kind!r}")
    step = POST_CALL_STEPS[request.job_kind]
    if step is not None:
        step(ctx, request)
