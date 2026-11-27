"""`mvs render-scene --output <video> --item <slug>`: one scene rendered again from its spec on disk, with no model
call, so a person, the harness or a model can edit `items/<slug>.json` and see the scene again in seconds.

Exit codes: 0 the code checks accept the scene, 1 they refuse it, 2 the line cannot be carried out (no run, no such
scene, no spec). A scene the run blocked and the checks now accept is marked written and listed in the scene phase's
file, so `run --phase 6` joins its clip instead of a text card; a refused render changes no status.
"""

from __future__ import annotations

import argparse
import time
from datetime import datetime
from pathlib import Path

from graph.nodes import work_one_node
from models import output_contract
from models.attempt_request import AttemptRequest
from models.phase_request import PhaseRequest
from models.pipeline_errors import MissingPhaseInput
from models.run_errors import BadTarget
from models.run_paths import RunPaths
from models.validation_report import ValidationReport
from cli import run_command
from services import record_file_service
from services import run_store_service
from services import scene_build_service
from services import validation_service
from utils import display_path_utils

__all__ = ["add_render_scene_arguments", "cmd_render_scene"]

EDIT_STAMP_FORMAT = "%Y%m%d-%H%M%S"                           # the time in a kept copy's folder name


def add_render_scene_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--output", dest="output_file", type=Path, required=True,
                        help="the run's video, as `run --output` names it")
    parser.add_argument("--item", dest="item_slug", required=True, metavar="SLUG",
                        help="the scene to render again from its spec, items/SLUG.json")
    parser.add_argument("--review", dest="is_reviewing", action="store_true",
                        help="also ask the reviewer about the new render (a model call); without it no model is called")
    # what `run_command.resolve_paths` and `run_command.build_run_context` read from a `run` line
    parser.set_defaults(target_file=None, is_dry_run=False)


def _open_scene_run(paths: RunPaths,
                    args: argparse.Namespace) -> run_store_service.RunStore:
    """The newest run of the folder `--output` names that holds the scene, refused by name when there is no run, no
    such scene or no spec. Not simply the newest run: a run that only joined the video again (`--phase 6`) holds no
    scenes, and after one every scene was reported missing."""

    store = run_store_service.RunStore.load_latest(paths.runs_root)
    if store is None:
        raise BadTarget(f"no run under {display_path_utils.render_path(paths.runs_root)}: "
                        f"check --output {args.output_file}")
    run_dir_list = sorted((path for path in paths.runs_root.iterdir() if path.is_dir()), reverse=True)
    store_list = [run_store_service.RunStore.load(path / output_contract.RUN_STATE_FILE) for path in run_dir_list]
    holder = next((each for each in store_list if each is not None and args.item_slug in each.list_items()), None)
    if holder is None:
        known = sorted({slug for each in store_list if each is not None for slug in each.list_items()})
        raise BadTarget(f"no run of this video has a scene {args.item_slug!r}. Its scenes: {', '.join(known)}")
    store = holder
    if not record_file_service.build_record_path(paths, args.item_slug).is_file():
        raise BadTarget(f"scene {args.item_slug} has no spec yet: "
                        f"{display_path_utils.render_path(record_file_service.build_record_path(paths, args.item_slug))}"
                        f" is missing; `run --item {args.item_slug}` designs it")

    return store


def _report_findings(args: argparse.Namespace,
                     report: ValidationReport) -> int:
    """Print each finding with its fix, or that the checks accept the scene; 0 accepted, 1 refused."""

    if report.ok:
        judged_by = "the code checks and the reviewer" if args.is_reviewing else "the code checks"
        args.logger.info(f"accepted by {judged_by}")
        args.logger.info(f"join the video again: run --output {args.output_file} --phase 6")

        return 0
    for finding in report.findings:
        args.logger.info(f"{finding.code}: {finding.detail}")
        if finding.fix:
            args.logger.info(f"  fix: {finding.fix}")

    return 1


def cmd_render_scene(args: argparse.Namespace) -> int:
    # STEP 1: find the run, the scene and its spec, and refuse by name instead of guessing
    slug = args.item_slug
    try:
        paths = run_command.resolve_paths(args)
        store = _open_scene_run(paths, args)
        selection = PhaseRequest(first=work_one_node.PHASE_NUMBER, last=work_one_node.PHASE_NUMBER,
                                 selected_slugs=(slug,))
        ctx = run_command.build_run_context(paths, store, selection, args)
        inputs = work_one_node.build_scene_job(ctx, slug).inputs
    except (BadTarget, MissingPhaseInput) as exc:
        args.logger.error(str(exc))

        return 2
    record_path = record_file_service.build_record_path(paths, slug)
    args.logger.info(f"spec   : {display_path_utils.render_path(record_path)}")

    # STEP 2: keep the scene's current folder and spec before anything is written over them
    keep_dir = scene_build_service.copy_scene_to_edits(ctx, slug, datetime.now().strftime(EDIT_STAMP_FORMAT))
    args.logger.info(f"kept   : {display_path_utils.render_path(keep_dir)}")

    # STEP 3: compile and render as the scene step does; the casting check and the reviewer, both model calls, only
    # when the line asks for a review
    request = AttemptRequest(job_kind=work_one_node.WORK_KIND, attempt=0, repository=ctx.repository,
                             module=ctx.module, paths=ctx.paths, ignore=ctx.ignore, inputs=inputs)
    started = time.monotonic()
    outcome = scene_build_service.render_scene_from_record(ctx, request, is_object_check_on=args.is_reviewing)
    if outcome is not None and args.is_reviewing:
        scene_build_service.review_rendered_scene(ctx, request, outcome)
    args.logger.info(f"render time: {time.monotonic() - started:.1f} s")

    # STEP 4: judge the files with the scene step's own checks, and print what they found
    report = validation_service.validate_rerendered_scene(ctx, request)
    # a blocked scene accepted now joins the video: phase 6 reads the scene phase's file, which listed only the scenes
    # the run accepted, so a blocked scene fixed here stayed a text card after `--phase 6`
    if report.ok and store.get_item(slug).get("status") != "written":
        store.set_item_status(slug, "written", acceptedBy="render-scene")
        work_one_node.rebuild_phase_file(ctx)
        args.logger.info(f"marked : {slug} written; it was blocked")

    return _report_findings(args, report)
