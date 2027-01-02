"""`mvs build --project <project.json>`: the video of a Media Vibe Studio project, made with no worker.

The owner chose every scene's tool, content, words, mood, actions and avatar in the studio, so nothing is planned,
written or directed here: the project is written as the run folder d2v already reads, the narration is spoken with
the profile's voice, each scene is rendered from its spec and judged by the code checks, and the clips, the voice and
the avatars are joined. No model is called. A scene the checks refuse is listed with the reasons and no video is
assembled; the owner changes the project and builds again.

Exit codes: 0 the video is made, 1 a scene was refused or a phase failed, 2 the line cannot be carried out (no project,
a scene with no words, a video of that name already finished).
"""

from __future__ import annotations

import argparse
import time
from pathlib import Path

import config
from graph import graph_state
from graph.nodes import finalize_run_node
from graph.nodes import narrate_node
from graph.nodes import work_one_node
from models import output_contract
from models import video_format
from models.attempt_request import AttemptRequest
from models.phase_request import PhaseRequest
from models.run_errors import BadTarget
from models.run_identity import RunIdentity
from models.run_paths import RunPaths
from cli import run_command
from run_state import run_store_service
from run_state.run_context import RunContext
from services import machine_awake_service
from services import run_paths_service
from services import studio_project_service
from services import video_format_service
from steps import scene_build_service
from steps import validation_service
from utils import display_path_utils
from utils import json_store_utils

__all__ = ["add_build_arguments", "cmd_build", "find_long_short_warning", "BUILD_PROFILE"]

BUILD_PROFILE = "studio-build"                                # Kokoro speaks English: the fast local voice, no GPU
NARRATE_PHASE = output_contract.PHASE_NUMBERS["narrate"]
FINALIZE_PHASE = output_contract.PHASE_NUMBERS["finalize"]


def add_build_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--project", dest="project_file", type=Path, required=True,
                        help="the studio project's project.json")
    parser.add_argument("--output", dest="output_file", type=Path, default=None,
                        help="the MP4 to write, its run folder beside it; left out, output/<project>-vN.mp4 with the "
                             "first N that is free: a finished video is never written over")
    parser.add_argument("--talking", dest="is_talking", action="store_true",
                        help="the face of each scene that shows an avatar speaks the narration (FlashHead-Lite, made "
                             "here or on a machine of the profile's hosts, about 20 s of work per second of video) "
                             "instead of being the face's still photo; a face that cannot be made stops the build and "
                             "no video is assembled. Use it with --profile studio-full")
    parser.add_argument("--voice-only", dest="is_voice_only", action="store_true",
                        help="speak every animation and stop before the drawing; the next build of the same --output "
                             "takes the spoken lines from the voice cache, so a video waiting for another one to be "
                             "drawn can have its voice made meanwhile")
    parser.add_argument("--from-page", dest="is_from_page", action="store_true",
                        help="the studio's page passes this for a person who builds there: the files of the workflow's "
                             "steps (`flow/`) are not asked for")
    # what `run_command.build_run_context` reads from a `run` line; the build's profile default is the one its parent
    # parser carries (`cli._build_common_parser`), never set here, since this parser shares its arguments with the others
    parser.set_defaults(is_dry_run=False)


def _choose_output_file(args: argparse.Namespace,
                        project: dict) -> Path:
    """The video this build writes: the one `--output` names, which must not hold a finished video, else the first free
    `output/<project>-vN.mp4`."""

    if args.output_file is not None:
        output_file = args.output_file.expanduser().resolve()
        if output_file.suffix.lower() != ".mp4":
            raise BadTarget(f"--output names the MP4 to write, such as output/topic.mp4, not {output_file.name}")
        if output_file.with_suffix("").joinpath(output_contract.SUMMARY_FILE).is_file() or output_file.is_file():
            raise BadTarget(f"{display_path_utils.render_path(output_file)} is a finished video: name another "
                            f"--output, a finished video is never written over")

        return output_file
    output_dir = config.OUTPUT_DIR
    number = 1
    while (output_dir / f"{project['folder']}-v{number}.mp4").exists() \
            or (output_dir / f"{project['folder']}-v{number}").exists():
        number += 1

    return output_dir / f"{project['folder']}-v{number}.mp4"


def _open_store(paths: RunPaths,
                slug_list: list[str],
                project: dict) -> run_store_service.RunStore:
    """The run the build goes on in: the newest of an unfinished folder, else a new one. Its scenes are the project's,
    each waiting to be drawn, and the phases a build runs are made again (the voice and the drawings are kept by what
    they were made from, so a scene the project did not change costs no new work)."""

    store = run_store_service.RunStore.load_latest(paths.runs_root)
    if store is None:
        run_id = run_store_service.new_run_id()
        store = run_store_service.RunStore.create(paths.run_state(run_id), RunIdentity.for_run(run_id, paths),
                                                  budgets={}, models=[])
    store.seed_items([{"slug": slug, "index": position, "kind": scene["template"]}
                      for position, (slug, scene) in enumerate(zip(slug_list, project["scenes"]), start=1)])
    for phase in ("enumerate", "script"):
        store.set_phase(phase, "complete")                    # the owner's project is the plan and the script
    for phase in ("narrate", "work", "direct", "finalize"):
        store.set_phase(phase, "pending")

    return store


def _build_scene_request(ctx: RunContext,
                         slug: str) -> AttemptRequest:
    inputs = work_one_node.build_scene_job(ctx, slug).inputs

    return AttemptRequest(job_kind=work_one_node.WORK_KIND, attempt=0, repository=ctx.repository, module=ctx.module,
                          paths=ctx.paths, ignore=ctx.ignore, inputs=inputs)


def _log_refused_findings(ctx: RunContext,
                          findings: list[dict]) -> None:
    for finding in findings:
        ctx.log.info(f"      refused  {finding['code']}: {finding['detail']}")
        if finding["fix"]:
            ctx.log.info(f"               fix: {finding['fix']}")


def _open_every_scene(ctx: RunContext,
                      slug_list: list[str]) -> list[str]:
    """Open every scene's page once and make no video; give me the ids of those a page refuses or whose words stand wrong, each
    named in the log with the page's own words or the check's. A scene that does not compile (no outcome) is judged by the
    drawing's own checks, which name why."""

    started = time.monotonic()
    refused_list = []
    for position, slug in enumerate(slug_list, start=1):
        outcome = scene_build_service.open_scene_from_record(ctx=ctx, request=_build_scene_request(ctx, slug))
        if outcome is None:
            ctx.log.info(f"  scene {position} of {len(slug_list)}: {slug}")
            if not _render_scene(ctx, slug, position):
                refused_list.append(slug)
        elif not outcome["ok"]:
            ctx.log.info(f"  scene {position} of {len(slug_list)}: {slug}")
            ctx.log.info(f"      refused  SCENE_NOT_OPENED: {outcome['error']}")
            ctx.store.set_item_status(slug, "blocked", attempts=1, blockedReason=outcome["error"], blockedFindings=[])
            refused_list.append(slug)
        elif outcome.get("findings"):
            ctx.log.info(f"  scene {position} of {len(slug_list)}: {slug}")
            _log_refused_findings(ctx=ctx, findings=outcome["findings"])
            reason = ", ".join(finding["code"] for finding in outcome["findings"])
            ctx.store.set_item_status(slug, "blocked", attempts=1, blockedReason=reason, blockedFindings=outcome["findings"])
            refused_list.append(slug)
    ctx.log.info(f"  opened {len(slug_list)} scenes before the drawing, {len(refused_list)} refused "
                 f"({time.monotonic() - started:.1f} s)")

    return refused_list


def _render_scene(ctx: RunContext,
                  slug: str,
                  position: int) -> bool:
    """Render the scene from its spec, with no model, and judge it with the scene step's own checks; say what was found
    under its name. A scene whose drawing is the same as one an earlier build made is copied from it and the log says
    which build. Give me whether the checks accept it."""

    started = time.monotonic()
    request = _build_scene_request(ctx, slug)
    outcome = scene_build_service.render_scene_from_record(ctx, request, is_object_check_on=False)
    if outcome and outcome.get("reusedFrom"):
        ctx.log.info(f"      scene {position} reused from {outcome['reusedFrom']}")
    report = validation_service.validate_rerendered_scene(ctx, request)
    findings = [{"code": finding.code, "detail": finding.detail, "fix": finding.fix} for finding in report.findings]
    if report.is_acceptable:
        ctx.store.set_item_status(slug, "written", attempts=1)
        ctx.log.info(f"      accepted ({time.monotonic() - started:.1f} s)")
        for finding in findings:                              # a soft finding is told, and never stops the video
            ctx.log.info(f"      note     {finding['code']}: {finding['detail']}")

        return True
    ctx.store.set_item_status(slug, "blocked", attempts=1, blockedReason=report.render_summary(),
                              blockedFindings=findings)
    _log_refused_findings(ctx=ctx, findings=findings)

    return False


def _render_every_scene(ctx: RunContext,
                        slug_list: list[str]) -> list[str]:
    """Render and judge every scene in the project's order; give me the ids of those the checks refused. None is drawn while
    a page refuses its scene: a scene was once refused only after ten minutes of drawing the ones before it."""

    refused_list = _open_every_scene(ctx, slug_list)
    if refused_list:
        return refused_list
    for position, slug in enumerate(slug_list, start=1):
        ctx.log.info(f"  scene {position} of {len(slug_list)}: {slug}")
        if not _render_scene(ctx, slug, position):
            refused_list.append(slug)
    work_one_node.rebuild_phase_file(ctx)

    return refused_list


def find_long_short_warning(total_seconds: float,
                            is_short: bool) -> str:
    """Give me the warning for a Short whose narration lasts longer than `video.shortsWarningSeconds`, "" for any other."""

    limit_s = config.settings.video.shorts_warning_seconds
    if not is_short or total_seconds <= limit_s:
        return ""

    return f"warning: this Short lasts {total_seconds:.1f} s, more than {limit_s:.0f} s; it is still built"


def _warn_when_long_short(paths: RunPaths,
                          logger) -> None:
    """Say in the build's log when the spoken Short is longer than the warning length."""

    run_input = json_store_utils.read_json(paths.output_root / output_contract.INPUT_FILE)
    timing = json_store_utils.read_json(paths.output_root / output_contract.TIMING_FILE)
    is_short = video_format_service.read_format(run_input) == video_format.SHORTS
    warning = find_long_short_warning(total_seconds=float(timing["totalSeconds"]),
                                      is_short=is_short)
    if warning:
        logger.warning(warning)


def cmd_build(args: argparse.Namespace) -> int:
    """Make the video of the project: its voice, its scenes, its assembly. Every phase reads the files the project was
    written as, so each is the code every other run uses."""

    # STEP 1: read the project, refuse by name what no video can be made from, and write it as a run folder
    try:
        project = studio_project_service.read_project(args.project_file.expanduser().resolve())
        media_dir = args.project_file.expanduser().resolve().parent / "media"
        refusal_list = studio_project_service.list_tall_template_refusals(project) + studio_project_service.list_tool_use_refusals(project) \
            + studio_project_service.list_unknown_action_refusals(project) \
            + studio_project_service.list_right_to_left_refusals(project) \
            + studio_project_service.list_missing_space_refusals(project) \
            + studio_project_service.list_repeated_photo_refusals(project=project, media_dir=media_dir) \
            + studio_project_service.list_flat_space_picture_refusals(project=project, media_dir=media_dir) \
            + studio_project_service.list_banded_clip_refusals(project=project, media_dir=media_dir) \
            + studio_project_service.list_quote_face_refusals(project=project, media_dir=media_dir) \
            + studio_project_service.list_covered_chin_refusals(project=project, media_dir=media_dir) \
            + studio_project_service.list_board_room_refusals(project=project, media_dir=media_dir) \
            + studio_project_service.list_quotation_room_refusals(project=project, media_dir=media_dir) \
            + studio_project_service.list_papered_face_refusals(project=project, media_dir=media_dir) \
            + studio_project_service.list_broken_cutout_refusals(project=project, media_dir=media_dir) \
            + studio_project_service.list_dive_picture_step_refusals(project=project, media_dir=media_dir) \
            + studio_project_service.list_ruler_focus_refusals(project=project, media_dir=media_dir) \
            + studio_project_service.list_film_keep_refusals(project=project, media_dir=media_dir) \
            + studio_project_service.list_hidden_photo_focus_refusals(project=project, media_dir=media_dir)
        if not args.is_voice_only:                            # the voice may be spoken before the scenes are planned
            refusal_list += studio_project_service.list_empty_opening_refusals(project)
        if not args.is_from_page:
            if not args.is_voice_only:                       # what the screen shows matters only once it is drawn
                refusal_list += studio_project_service.list_unnamed_focus_refusals(project)
                refusal_list += studio_project_service.list_unseen_people_refusals(project)
                refusal_list += studio_project_service.list_unwritten_year_refusals(project)
                refusal_list += studio_project_service.list_unseen_award_refusals(project=project, project_dir=media_dir.parent)
                refusal_list += studio_project_service.list_closing_tool_refusals(project=project, project_dir=media_dir.parent)
            refusal_list += studio_project_service.list_step_file_refusals(project=project,
                                                                           project_dir=media_dir.parent,
                                                                           is_voice_only=args.is_voice_only)
            refusal_list += studio_project_service.list_design_choice_refusals(project=project, project_dir=media_dir.parent)
            refusal_list += studio_project_service.list_worker_tool_refusals(project)
            refusal_list += studio_project_service.list_planned_length_refusals(project)
            refusal_list += studio_project_service.list_shared_picture_refusals(project=project,
                                                                                project_dir=media_dir.parent,
                                                                                is_voice_only=args.is_voice_only)
        disk_refusal = studio_project_service.find_free_disk_refusal(media_dir.parent)
        refusal_list += [disk_refusal] if disk_refusal else []
        if refusal_list:
            raise BadTarget("; ".join(refusal_list))
        output_file = _choose_output_file(args, project)
        slug_list = studio_project_service.write_run_folder(project, output_file, args.profile_name, args.is_talking)
        studio_project_service.copy_project_media(media_dir, output_file.with_suffix(""))
    except BadTarget as refused:
        args.logger.error(str(refused))

        return 2
    paths = RunPaths(repository=output_file.parent, module=output_contract.INPUT_FILE,
                     output_root_override=output_file.with_suffix(""))
    run_paths_service.ensure_run_paths(paths)
    store = _open_store(paths, slug_list, project)
    ctx = run_command.build_run_context(paths, store, PhaseRequest(first=NARRATE_PHASE, last=FINALIZE_PHASE,
                                                                   selected_slugs=()), args)
    args.logger.info(f"build {project['name']!r}: {len(slug_list)} scene(s), {project['kind']}, profile "
                     f"{args.profile_name}, no worker, the presenter is "
                     f"{'a talking face' if args.is_talking else 'a still photo'}")
    args.logger.info(f"  folder : {display_path_utils.render_path(paths.output_root)}")
    for side_face_line in studio_project_service.list_side_face_notes(project=project, media_dir=media_dir):
        args.logger.warning(side_face_line)
    for planned_length_line in studio_project_service.list_planned_length_notes(project):
        args.logger.warning(planned_length_line)
    state = graph_state.new_run_state(NARRATE_PHASE, FINALIZE_PHASE)
    run_config = {"configurable": {"ctx": ctx}}
    with machine_awake_service.keep_awake():
        # STEP 2: the voice: every animation spoken, each scene's length measured from its sound
        if narrate_node.narrate_node(state, run_config)["phases"][narrate_node.PHASE] != "complete":
            store.set_status("failed")

            return 1
        _warn_when_long_short(paths=paths,
                              logger=args.logger)
        if getattr(args, "is_voice_only", False):
            args.logger.info("voice only: every animation is spoken; build again without --voice-only to draw it")

            return 0
        # STEP 3: each scene rendered from its spec and judged; a refused scene stops the build before the assembly
        args.logger.info("")
        args.logger.info("phase 5: drawing the scenes")
        refused_list = _render_every_scene(ctx, slug_list)
        if refused_list:
            store.set_status("incomplete")
            args.logger.warning(f"refused by the checks: {', '.join(refused_list)}; no video was assembled. Change "
                                f"those scenes in the project and build again")

            return 1
        # STEP 4: the clips, the voice and the avatars joined into the video
        final = finalize_run_node.finalize_node(state, run_config)
    if final["phases"][finalize_run_node.PHASE] != "complete":
        store.set_status("failed")

        return 1
    store.set_status("complete")
    args.logger.info(f"video: {display_path_utils.render_path(output_file)}")

    return 0
