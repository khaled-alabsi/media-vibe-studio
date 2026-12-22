# <!-- sync: seed/services.validation_service v1 -->
"""Every job's validation, in one place, keyed by the kind of job.

The only thing that decides whether work was done, and it decides it from bytes on disk after the
worker is gone. Keyed by KIND for the same reason the prompt service is.

`snapshot` is the pre-attempt copy of whatever the job may overwrite. A validator that compares an
artifact against the scaffold that was there before this attempt reads it; it is absent outside a
run, which is why every caller may pass `None`.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Callable

import config
from models import output_kind
from models.attempt_request import AttemptRequest
from models.scene_check_request import SceneCheckRequest
from models.validation_report import ValidationReport
from run_state.artifact_snapshot_service import Snapshot
from run_state.run_context import RunContext
from services import run_input_service
from services import video_format_service
from validators import direction_validator
from validators import final_video_validator
from validators import outline_validator
from validators import scene_validator
from validators import script_validator
from validators import still_image_validator
from validators import timing_validator


# kind -> (ctx, request, snapshot) -> ValidationReport
#
# Every adapter below takes the same three arguments because the TABLE does, not because each
# validator wants them: a validator is a pure function over bytes on disk, so it takes the paths it
# reads and plain values, and an adapter that ignores the request or the snapshot is saying exactly
# that.
def _validate_outline_file(ctx: RunContext,
                           request: AttemptRequest,
                           snapshot: Snapshot | None) -> ValidationReport:
    """The outline on disk, read back with no call behind it."""

    run_input = run_input_service.read_run_input(ctx.paths.output_root)

    return outline_validator.validate_outline_file(ctx.paths, run_input,
                                                   video_format_service.find_allowed_templates(run_input))


def _validate_outline_attempt(ctx: RunContext,
                              request: AttemptRequest,
                              snapshot: Snapshot | None) -> ValidationReport:
    run_input = run_input_service.read_run_input(ctx.paths.output_root)

    return outline_validator.validate_outline_attempt(ctx.paths, run_input,
                                                      video_format_service.find_worker_templates(run_input))


def _validate_script_file(ctx: RunContext,
                          request: AttemptRequest,
                          snapshot: Snapshot | None) -> ValidationReport:
    return script_validator.validate_script_file(ctx.paths, run_input_service.read_run_input(ctx.paths.output_root))


def validate_script_by_code(ctx: RunContext) -> ValidationReport:
    """The script file judged by code alone (animations, markup, language), with no critic's word: what refuses a script
    before the critic is worth asking."""

    return script_validator.validate_script_file(ctx.paths, run_input_service.read_run_input(ctx.paths.output_root))


def _validate_script_attempt(ctx: RunContext,
                             request: AttemptRequest,
                             snapshot: Snapshot | None) -> ValidationReport:
    return script_validator.validate_script_attempt(ctx.paths, run_input_service.read_run_input(ctx.paths.output_root))


def _validate_timing(ctx: RunContext,
                     request: AttemptRequest,
                     snapshot: Snapshot | None) -> ValidationReport:
    return timing_validator.validate_timing_file(ctx.paths)


def _validate_direction_file(ctx: RunContext,
                             request: AttemptRequest,
                             snapshot: Snapshot | None) -> ValidationReport:
    """The director's plan on disk, read back with no call behind it."""

    run_input = run_input_service.read_run_input(ctx.paths.output_root)

    return direction_validator.validate_direction_file(ctx.paths, video_format_service.find_allowed_templates(run_input))


def _validate_direction_attempt(ctx: RunContext,
                                request: AttemptRequest,
                                snapshot: Snapshot | None) -> ValidationReport:
    run_input = run_input_service.read_run_input(ctx.paths.output_root)

    return direction_validator.validate_direction_attempt(ctx.paths,
                                                          video_format_service.find_worker_templates(run_input))


def has_scene_refused_before(run_dir: Path,
                             slug: str,
                             code: str) -> bool:
    """Say whether an earlier attempt of this scene, in this run, was refused with a finding of `code`."""

    for validation_file in (run_dir / "work" / slug).glob("attempt-*/validation.json"):
        try:
            findings = json.loads(validation_file.read_text(encoding="utf-8")).get("findings", [])
        except (OSError, ValueError):
            continue
        if any(finding.get("code") == code for finding in findings):
            return True

    return False


def is_cast_refusal_binding(run_dir: Path,
                            slug: str,
                            findings: list[dict]) -> bool:
    """Say whether casting may refuse this scene's attempt: not when an attempt of the scene was refused for a picture
    before in this run (`findings` are the ones this attempt was told)."""

    return not (any(finding.get("code") == "CAST_REFUSED" for finding in findings)
                or has_scene_refused_before(run_dir, slug, "CAST_REFUSED"))


def _validate_scene(ctx: RunContext,
                    request: AttemptRequest,
                    snapshot: Snapshot | None) -> ValidationReport:
    """One scene's attempt. Every major fault the reviewer sees refuses it, on every attempt: a scene whose attempts run
    out on one is blocked and reported by name, never put into the video with the fault."""

    slug = str(request.inputs.get("slug") or "")
    check = SceneCheckRequest(slug=slug,
                              scene_duration=float(request.inputs["timing"]["duration"]),
                              fps=config.settings.video.fps, min_text_px=config.settings.render.min_text_px,
                              is_cast_binding=is_cast_refusal_binding(ctx.run_dir, slug, request.findings))

    return scene_validator.validate_scene(ctx.paths, check)


def validate_rerendered_scene(ctx: RunContext,
                              request: AttemptRequest) -> ValidationReport:
    """Judge a scene rendered again from its spec on disk with the scene step's own checks; no call wrote the spec, and
    a review on disk is the one asked for with this render, so a major issue in it refuses the scene."""

    check = SceneCheckRequest(slug=str(request.inputs["slug"]),
                              scene_duration=float(request.inputs["timing"]["duration"]),
                              fps=config.settings.video.fps, min_text_px=config.settings.render.min_text_px,
                              has_model_call=False)

    return scene_validator.validate_scene(ctx.paths, check)


def _validate_final_video(ctx: RunContext,
                          request: AttemptRequest,
                          snapshot: Snapshot | None) -> ValidationReport:
    """The finished file: the still picture of an image run, or the video or animation of any other."""

    video = config.settings.video
    run_input = run_input_service.read_run_input(ctx.paths.output_root)
    if run_input["outputKind"] == output_kind.IMAGE:
        return still_image_validator.validate_still_image(ctx.paths, video.width, video.height)
    width, height = video_format_service.read_canvas(video_format_service.read_format(run_input))

    return final_video_validator.validate_final_video(ctx.paths, width, height, video.fps,
                                                      config.settings.output_kinds.gif_width)


# Keyed by KIND, never by phase: two steps of one phase validate different files. A kind with no row
# here RAISES rather than defaulting - see `validate`.
VALIDATORS: dict[str, Callable[[RunContext, AttemptRequest, Snapshot | None], ValidationReport]] = {
    "enumerate": _validate_outline_file,
    "outline": _validate_outline_attempt,
    "script": _validate_script_attempt,
    "script-file": _validate_script_file,
    "timing": _validate_timing,
    "direct": _validate_direction_attempt,
    "direct-file": _validate_direction_file,
    "visualize": _validate_scene,
    "enhance": _validate_scene,
    "finalize": _validate_final_video,
}

# A crashed check, reported as a finding so it reads as a playbook bug rather than the artifact's
# fault. `retry_loop_runner._UNREPAIRABLE` carries it: no repair of the artifact fixes a broken check.
CRASH_CODE = "ITEMS_VALIDATOR_CRASHED"

__all__ = ["validate", "validate_or_report_crash", "validate_rerendered_scene", "CRASH_CODE", "VALIDATORS"]


def validate(ctx: RunContext,
             request: AttemptRequest,
             snapshot: Snapshot | None = None) -> ValidationReport:
    """Judge what is on disk for one attempt, launching nothing."""

    # An unknown kind raises rather than defaulting: a job wired to a validator that does not exist
    # would otherwise report every attempt as clean, which is the one failure this whole design exists
    # to prevent.

    validator = VALIDATORS.get(request.job_kind)
    if validator is None:
        raise KeyError(f"no validator for job kind {request.job_kind!r}")

    return validator(ctx, request, snapshot)


def validate_or_report_crash(ctx: RunContext,
                             request: AttemptRequest,
                             snapshot: Snapshot | None = None) -> ValidationReport:
    """`validate`, with a crashing validator turned into a REJECTION under `CRASH_CODE`."""

    # A validator sees whatever a model chose to write, so it will eventually meet a shape its author
    # did not imagine - and an exception raised inside a node propagates out of the graph and discards
    # every item still queued behind the one that tripped it. Every call from a node comes through
    # here; `validate` itself is for a caller that WANTS the exception, such as a test.

    try:
        return validate(ctx, request, snapshot)
    except Exception as exc:  # noqa: BLE001 - a broken validator must not end the run
        ctx.log.error(f"the validator for {request.job_kind!r} crashed: {type(exc).__name__}: {exc}")
        report = ValidationReport(subject=str(request.inputs.get("slug") or request.job_kind))
        report.add(CRASH_CODE, f"{type(exc).__name__}: {exc}",
                   fix="this is a playbook bug, not an artifact problem")

        return report
