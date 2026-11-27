"""`step`: make one video together with the owner, step by step. Five steps, each drafted, read, changed as often as the
owner wants, and approved before the next one is drafted: the content (the book, written by the author), the plan (the
scenes and their words), the direction (each scene's template, cast and shots), the scenes one at a time, and the
finish (the voice, the presenter, the music, the whole video).

The project folder is a request folder: `request.md` and `resources/`, plus `context.md`, `content.md` and
`project.json`. Every step is made by the commands that exist: the author's call, `run --request --to 2`, `run --from 3
--to 4`, `run --item` (with `--reason` for a change) and `run --phase 6`, with `reset-to` before a step made again.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import config
from cli import run_command
from models import output_contract
from models import output_kind
from models import request_sections
from models import video_format
from models.run_paths import RunPaths
from services import content_writer_service
from services import phase_file_service
from services import record_file_service
from services import request_draft_service
from services import request_folder_service
from services import run_input_service
from services import run_operations_service
from services import stepwise_project_service as project_service
from utils import display_path_utils
from utils import request_markdown_utils

__all__ = ["cmd_step", "add_step_arguments", "ACTIONS"]

ACTIONS = ("new", "status", "approve", "change", "back")
STEP_LABELS = {project_service.CONTENT: "content: the book the video is made from",
               project_service.PLAN: "plan: the scenes and every animation's words",
               project_service.DIRECTION: "direction: each scene's template, the cast and the shots",
               project_service.SCENES: "scenes: one at a time, each shown as a clip",
               project_service.FINISH: "finish: the voice, the presenter, the music, the whole video"}
CHANGE_LINE = "The owner's change: {words}"                   # how a change reaches a step's sections in request.md
SCRIPT_PHASE = output_contract.PHASE_NUMBERS["script"]
NARRATE_PHASE = output_contract.PHASE_NUMBERS["narrate"]
DIRECTION_PHASE = output_contract.PHASE_NUMBERS["direct"]
FINISH_PHASE = output_contract.PHASE_NUMBERS["finalize"]


def add_step_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("action", choices=ACTIONS,
                        help="new: start a project and draft its content; status: where it stands and what comes "
                             "next; approve: take the step as it stands and draft the next; change: make the step "
                             "again, with TEXT as what to change, or alone after you edited its file; back: work on "
                             "an earlier step again (TEXT names it)")
    parser.add_argument("project_folder", type=Path, metavar="FOLDER", help="the project folder, such as input/coffee")
    parser.add_argument("words", nargs="?", default="", metavar="TEXT",
                        help="with change: what to change, in your words; with back: the step, one of "
                             + ", ".join(project_service.STEP_ORDER))
    parser.add_argument("--scene", dest="scene", default="", metavar="N",
                        help="with change or back at the scenes step: the scene, by its number or its id")
    parser.add_argument("--topic", dest="topic_text", default=None, help="with new: what the video is about")
    parser.add_argument("--context", dest="context_text", default="",
                        help="with new: what the author should know: the audience, the story, facts that must be in, "
                             "words to use; kept in context.md, which you can extend")
    parser.add_argument("--language", dest="language", default=None, help="with new: en, de or tr (default en)")
    parser.add_argument("--about-duration", dest="about_duration_s", type=float, default=None,
                        help="with new: a wish for the length in seconds, never checked (default 90)")
    parser.add_argument("--kind", dest="output_kind", choices=output_kind.OUTPUT_KINDS, default=None,
                        help="with new: what to make, as `run --kind` (default video)")
    parser.add_argument("--format", dest="video_format", choices=video_format.VIDEO_FORMATS, default=None,
                        help="with new: landscape or shorts, as `run --format` (default the setting video.defaultFormat)")
    parser.add_argument("--presenter", dest="presenter", default=None,
                        help="with new: a presenter's face or none, as `run --presenter` (default the setting "
                             "presenter.defaultFace)")
    parser.add_argument("--output", dest="output_file", type=Path, default=None,
                        help="with new: the video to make (default output/<folder name>.mp4)")


def _build_run_paths(project: dict) -> RunPaths:
    output_root = Path(project["output"]).with_suffix("")

    return RunPaths(repository=output_root, module=output_root.name, output_root_override=output_root)


def _build_run_args(project: dict,
                    logger: object,
                    selection: dict) -> argparse.Namespace:
    """Give me the `run` line one step runs: the project's output and flags, and the phases `selection` names
    (`request_folder` for a new run, `only_phase`, `from_phase`, `to_phase`, `item_slugs`, `redo_reason`,
    `is_resuming`)."""

    flag_dict = project["runFlags"]
    is_new = selection.get("request_folder") is not None

    return argparse.Namespace(
        topic_text=None, target_file=None, request_folder=selection.get("request_folder"),
        output_kind=flag_dict.get("kind") or "", duration_s=None, about_duration_s=None,
        video_format=flag_dict.get("format") if is_new else None,
        presenter=flag_dict.get("presenter") if is_new else None, has_captions=True, language=None,
        output_file=Path(project["output"]), only_phase=selection.get("only_phase"),
        from_phase=selection.get("from_phase"), to_phase=selection.get("to_phase"),
        item_slugs=list(selection.get("item_slugs", [])), redo_reason=selection.get("redo_reason", ""),
        is_dry_run=False, max_attempts=None, is_resuming=selection.get("is_resuming", False), logger=logger)


def _reset_run(project: dict,
               phase: int,
               logger: object) -> int:
    """Put the project's run back to how it stood after `phase`, as `reset-to` does; nothing to do for a run not begun."""

    output_root = _build_run_paths(project).output_root
    if not (output_root / output_contract.INPUT_FILE).is_file():
        return 0
    result = run_operations_service.reset_run_to_phase(output_root, phase, True)
    if result.exit_code != 0:
        logger.error(result.output)

    return result.exit_code


def _update_run_request(folder: Path,
                     project: dict) -> None:
    """Give the run `request.md`'s sections and the pictures of `resources/` as they stand now."""

    owner_request = request_folder_service.read_request(folder)
    output_root = _build_run_paths(project).output_root
    request_folder_service.copy_resources(folder, owner_request["resources"], output_root)
    stored = {key: owner_request[key] for key in run_command.STORED_REQUEST_KEYS}
    run_input_service.write_owner_request(output_root, stored)


def _calculate_step_hash(folder: Path,
                    step: str) -> str:
    """Give me the fingerprint of what the owner reads at `step`: `content.md`, or the step's sections of request.md."""

    if step == project_service.CONTENT:
        return project_service.calculate_text_hash((folder / request_sections.CONTENT_FILE).read_text(encoding="utf-8"))
    section_dict = request_folder_service.read_request(folder)["sections"]

    return project_service.calculate_text_hash("\n".join(section_dict[key] for key in project_service.STEP_SECTIONS[step]))


def _add_change_words(folder: Path,
                      key_list: list[str],
                      words: str) -> None:
    """Write the owner's change under each section of `key_list`, so their workers read it when the step is made
    again."""

    section_dict = request_markdown_utils.split_sections(
        (folder / request_sections.REQUEST_FILE).read_text(encoding="utf-8"))
    body_dict = {key: (section_dict[key] + "\n\n" + CHANGE_LINE.format(words=words)).strip() for key in key_list}
    request_draft_service.write_request_sections(folder, body_dict)


def _make_content(folder: Path,
                   project: dict,
                   words: str,
                   model: object | None,
                   logger: object) -> int:
    path = content_writer_service.write_content(folder=folder,
                                                project=project,
                                                change=words,
                                                model=model,
                                                logger=logger)
    if path is None:
        return 1
    project["draftedHashes"][project_service.CONTENT] = _calculate_step_hash(folder, project_service.CONTENT)

    return 0


def _make_plan(folder: Path,
                project: dict,
                model: object | None,
                logger: object) -> int:
    """Plan the scenes and write their words from `content.md` and request.md, as `run --request --to 2` does after
    `reset-to 0`, then write the plan into the Video, Planner and Scriptwriter sections."""

    code = _reset_run(project, 0, logger)
    if code != 0:
        return code
    code = run_command.cmd_run(_build_run_args(project, logger, {"request_folder": folder,
                                                                  "to_phase": SCRIPT_PHASE}), model)
    if code != 0:
        return code
    paths = _build_run_paths(project)
    video_text = request_folder_service.read_request(folder)["sections"][request_sections.VIDEO]
    request_draft_service.write_request_sections(folder, request_draft_service.build_plan_sections(paths, video_text))
    outline = phase_file_service.read_phase_file(paths, output_contract.PHASE_NUMBERS["enumerate"])
    project_service.set_scene_list(project, [item["slug"] for item in outline["items"]])
    project["draftedHashes"][project_service.PLAN] = _calculate_step_hash(folder, project_service.PLAN)

    return 0


def _make_direction(folder: Path,
                     project: dict,
                     is_change: bool,
                     model: object | None,
                     logger: object) -> int:
    """Speak the narration and plan each scene's pictures, as `run --from 3 --to 4` does (a change plans only the
    pictures again, after `reset-to 3`), then copy the cast's library pictures into resources/ and write the direction
    into the Director and Scene designer sections."""

    code = _reset_run(project, NARRATE_PHASE if is_change else SCRIPT_PHASE, logger)
    if code != 0:
        return code
    _update_run_request(folder, project)
    selection = {"only_phase": DIRECTION_PHASE} if is_change else {"from_phase": NARRATE_PHASE,
                                                                   "to_phase": DIRECTION_PHASE}
    code = run_command.cmd_run(_build_run_args(project, logger, {**selection, "is_resuming": True}), model)
    if code != 0:
        return code
    paths = _build_run_paths(project)
    direction = phase_file_service.read_phase_file(paths, DIRECTION_PHASE)
    picture_dict, _credit_list = request_draft_service.copy_library_pictures(
        cast_list=direction["cast"], resources_dir=request_folder_service.write_resources_folder(folder))
    request_draft_service.write_request_sections(folder, request_draft_service.build_direction_sections(paths,
                                                                                                         picture_dict))
    project["draftedHashes"][project_service.DIRECTION] = _calculate_step_hash(folder, project_service.DIRECTION)

    return 0


def _make_scene(folder: Path,
                 project: dict,
                 slug: str,
                 words: str,
                 model: object | None,
                 logger: object) -> int:
    """Design and render one scene, as `run --item` does; a change of a scene already drawn repairs it, as `run --item
    --reason` does, and one never drawn is designed again with the change in the Scene designer section."""

    paths = _build_run_paths(project)
    is_drawn = record_file_service.build_record_path(paths, slug).is_file()
    if words and not is_drawn:
        _add_change_words(folder, [request_sections.SCENE_DESIGNER], f"scene {slug}: {words}")
    _update_run_request(folder, project)
    project["current"], project["currentScene"] = project_service.SCENES, slug
    project["steps"][project_service.SCENES] = project_service.DRAFT
    project["scenes"][slug] = project_service.DRAFT
    code = run_command.cmd_run(_build_run_args(project, logger, {"item_slugs": [slug],
                                                                  "redo_reason": words if is_drawn else ""}), model)
    clip = paths.output_root / output_contract.SCENES_DIR_NAME / slug / "video.mp4"
    if clip.is_file():
        logger.info(f"scene {slug}: watch {display_path_utils.render_path(clip)}")

    return code


def _make_finish(folder: Path,
                  project: dict,
                  model: object | None,
                  logger: object) -> int:
    """Join the scenes into the video with its voice, presenter and music, as `run --phase 6` does."""

    _update_run_request(folder, project)
    code = run_command.cmd_run(_build_run_args(project, logger, {"only_phase": FINISH_PHASE}), model)
    video = Path(project["output"])
    if video.is_file():
        logger.info(f"the video: {display_path_utils.render_path(video)}")

    return code


def _make_step(folder: Path,
                project: dict,
                step: str,
                model: object | None,
                logger: object) -> int:
    """Draft `step` (its next scene, at the scenes step), make it the one the owner works on, and record its state."""

    project["current"] = step
    if step == project_service.SCENES:
        slug = project_service.find_next_scene(project)
        code = _make_scene(folder, project, slug, "", model, logger)
    elif step == project_service.CONTENT:
        code = _make_content(folder, project, "", model, logger)
    elif step == project_service.PLAN:
        code = _make_plan(folder, project, model, logger)
    elif step == project_service.DIRECTION:
        code = _make_direction(folder, project, False, model, logger)
    else:
        code = _make_finish(folder, project, model, logger)
    if code == 0:
        project["steps"][step] = project_service.DRAFT
    project_service.write_project(folder, project)

    return code


def _find_scene(project: dict,
                scene: str) -> str | None:
    """Give me the scene `--scene` names, by its number in the plan or its id; the current one when it names none."""

    slug_list = list(project["scenes"])
    if not scene:
        return project.get("currentScene") or project_service.find_next_scene(project)
    if scene.isdigit() and 1 <= int(scene) <= len(slug_list):
        return slug_list[int(scene) - 1]

    return scene if scene in project["scenes"] else None


def _print_status(folder: Path,
                  project: dict,
                  logger: object) -> None:
    """Say where the project stands: each step's state and file, each scene's, and what the owner does next."""

    current = project["current"]
    logger.info(f"project {folder}  (the video: {display_path_utils.render_path(Path(project['output']))})")
    for number, step in enumerate(project_service.STEP_ORDER, start=1):
        state = project["steps"][step]
        mark = "  <- now" if step == current else ""
        edited = ""
        if state != project_service.TODO and step in project["draftedHashes"] \
                and _calculate_step_hash(folder, step) != project["draftedHashes"][step]:
            edited = " (you edited it since it was drafted)"
        logger.info(f"{number}. {STEP_LABELS[step]}: {state}{edited}{mark}")
        if step == project_service.SCENES:
            for scene_number, (slug, scene_state) in enumerate(project["scenes"].items(), start=1):
                scene_mark = "  <- now" if step == current and slug == project.get("currentScene") else ""
                logger.info(f"   {scene_number}. {slug}: {scene_state}{scene_mark}")
    where = project_service.STEP_FILES[current]
    if current in project_service.STEP_SECTIONS:
        names = [request_sections.SECTION_HEADINGS[key] for key in project_service.STEP_SECTIONS[current]]
        where += f", the sections {', '.join(names)}"
    if current == project_service.SCENES and project.get("currentScene"):
        where = (f"the clip {display_path_utils.render_path(_build_run_paths(project).output_root)}/"
                 f"{output_contract.SCENES_DIR_NAME}/{project['currentScene']}/video.mp4")
    logger.info(f"next: read {where}; then `mvs stepapprove {folder}`, or `mvs stepchange {folder} "
                f"\"<what to change>\"` (or `change` alone after you edited the file)")


def _start_project(args: argparse.Namespace,
                   folder: Path,
                   model: object | None) -> int:
    """Write the project folder (request.md, resources/, context.md, project.json) and draft its content."""

    if project_service.is_project(folder):
        args.logger.error(f"{folder} is already a project; `mvs stepstatus {folder}` says where it stands")
        return 2
    if not args.topic_text:
        args.logger.error("`step new` needs --topic: what the video is about")
        return 2
    language = args.language or run_command.DEFAULT_LANGUAGE
    if language not in run_input_service.SUPPORTED_LANGUAGES:
        spoken = ", ".join(run_input_service.SUPPORTED_LANGUAGES)
        args.logger.error(f"--language {language} is not one d2v speaks: {spoken}")
        return 2
    duration_s = args.about_duration_s or output_kind.DEFAULT_DURATION_S[args.output_kind or output_kind.VIDEO]
    request_folder_service.write_request_template(folder)
    video_body = (f"{request_sections.IDEA_LABEL}: {args.topic_text}\n{request_sections.AUDIENCE_LABEL}:\n"
                  f"{request_sections.LENGTH_LABEL}: {duration_s:.0f}\n{request_sections.LANGUAGE_LABEL}: {language}")
    request_draft_service.write_request_sections(folder, {request_sections.VIDEO: video_body})
    if args.context_text:
        (folder / request_sections.CONTEXT_FILE).write_text(args.context_text.strip() + "\n", encoding="utf-8")
    output_file = (args.output_file or config.OUTPUT_DIR / f"{folder.name}.mp4").expanduser()
    project = project_service.build_project(topic=args.topic_text,
                                            language=language,
                                            about_duration_s=duration_s,
                                            output_file=output_file.resolve(),
                                            run_flags={"kind": args.output_kind, "format": args.video_format,
                                                       "presenter": args.presenter})
    project_service.write_project(folder, project)

    return _make_step(folder, project, project_service.CONTENT, model, args.logger)


def _apply_approval(folder: Path,
             project: dict,
             model: object | None,
             logger: object) -> int:
    """Take the current step as it stands and draft the next one; a step not drafted yet is drafted instead."""

    step = project["current"]
    if project["steps"][step] in (project_service.TODO, project_service.REDO):
        return _make_step(folder, project, step, model, logger)
    if step in project_service.STEP_SECTIONS and project["draftedHashes"].get(step) \
            and _calculate_step_hash(folder, step) != project["draftedHashes"][step]:
        logger.warning(f"approved as drafted: your edits of the {step} in request.md were not sent to the workers. "
                       f"To send them: `mvs stepback {folder} {step}`, then `mvs stepchange {folder}`")
    if step == project_service.SCENES:
        project["scenes"][project["currentScene"]] = project_service.APPROVED
        if project_service.find_next_scene(project) is not None:
            return _make_step(folder, project, step, model, logger)
    project["steps"][step] = project_service.APPROVED
    next_step = project_service.find_next_step(project)
    if next_step is None:
        project_service.write_project(folder, project)
        logger.info(f"every step is approved: the video is {display_path_utils.render_path(Path(project['output']))}")
        return 0

    return _make_step(folder, project, next_step, model, logger)


def _apply_change(folder: Path,
            project: dict,
            args: argparse.Namespace,
            model: object | None) -> int:
    """Make the current step again with the owner's words (or the owner's edits of its file), and mark every later
    step that was drafted to be made again."""

    step, words, logger = project["current"], args.words.strip(), args.logger
    if step == project_service.SCENES:
        slug = _find_scene(project, args.scene)
        if slug is None:
            logger.error(f"--scene {args.scene}: the plan has no such scene; the scenes are "
                         + ", ".join(project["scenes"]))
            return 2
        if project["steps"][project_service.FINISH] != project_service.TODO:
            project["steps"][project_service.FINISH] = project_service.REDO
        code = _make_scene(folder, project, slug, words, model, logger)
        project_service.write_project(folder, project)
        return code
    if step == project_service.FINISH and words:
        logger.error("the finished video changes in a scene or in the direction: `mvs stepback "
                     f"{folder} scenes --scene N` (or `back {folder} direction`), then `change` with your words")
        return 2
    project_service.mark_changed(project, step)
    if words and step in project_service.STEP_SECTIONS:
        key_list = [key for key in project_service.STEP_SECTIONS[step] if key != request_sections.VIDEO]
        _add_change_words(folder, key_list, words)
    if step == project_service.CONTENT:
        code = _make_content(folder, project, words, model, logger)
    elif step == project_service.PLAN:
        code = _make_plan(folder, project, model, logger)
    elif step == project_service.DIRECTION:
        code = _make_direction(folder, project, True, model, logger)
    else:
        code = _make_finish(folder, project, model, logger)
    project_service.write_project(folder, project)

    return code


def _move_back(folder: Path,
             project: dict,
             args: argparse.Namespace) -> int:
    """Make an earlier step the one the owner works on; nothing is made again until the owner says `change`."""

    step = args.words.strip().lower()
    if step not in project_service.STEP_ORDER:
        args.logger.error(f"back to which step? one of {', '.join(project_service.STEP_ORDER)}")
        return 2
    if project["steps"][step] == project_service.TODO:
        args.logger.error(f"the {step} was never drafted; `mvs stepstatus {folder}` says which step comes next")
        return 2
    project["current"] = step
    if step == project_service.SCENES:
        slug = _find_scene(project, args.scene)
        if slug is None:
            args.logger.error(f"--scene {args.scene}: the plan has no such scene")
            return 2
        project["currentScene"] = slug
    project_service.write_project(folder, project)

    return 0


def cmd_step(args: argparse.Namespace,
             model: object | None = None) -> int:
    """Carry out one step action on a project folder; `model`, a test's fake, answers every worker."""

    folder = args.project_folder.expanduser()
    if args.action == "new":
        code = _start_project(args, folder, model)
        if project_service.is_project(folder):
            _print_status(folder, project_service.read_project(folder), args.logger)
        return code
    if not project_service.is_project(folder):
        args.logger.error(f"{folder} is no project: start one with `mvs stepnew {folder} --topic \"...\"`")
        return 2
    project = project_service.read_project(folder)
    code = 0
    if args.action == "approve":
        code = _apply_approval(folder, project, model, args.logger)
    elif args.action == "change":
        code = _apply_change(folder, project, args, model)
    elif args.action == "back":
        code = _move_back(folder, project, args)
    _print_status(folder, project_service.read_project(folder), args.logger)

    return code
