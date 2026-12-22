"""`new-request`: write a request folder the owner fills, `request.md` with a section per worker and `resources/` for
pictures, for `run --request` to make the video from. With `--draft`, the program plans the video first (the outline,
the script and the direction, drawing nothing) and writes that plan into the sections for the owner to edit."""

from __future__ import annotations

import argparse
import shlex
import shutil
from pathlib import Path

from cli import run_command
from models import output_contract
from models import request_sections
from models import video_format
from run_state.run_store_service import RunStore
from services import phase_file_service
from services import request_draft_service
from services import request_folder_service

__all__ = ["cmd_new_request", "add_new_request_arguments", "build_draft_run_args"]

DRAFT_SCRIPT_PHASE = output_contract.PHASE_NUMBERS["script"]  # the draft runs phases 1 and 2 first
DRAFT_DIRECTION_PHASE = output_contract.PHASE_NUMBERS["direct"]  # then, on reading-time timing, phase 4
# what plain `new-request` does not use, by its argument's name
DRAFT_ONLY_FLAGS = {"topic_text": "--topic", "language": "--language", "about_duration_s": "--about-duration",
                    "video_format": "--format", "presenter": "--presenter"}


def add_new_request_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("request_folder", type=Path, metavar="FOLDER",
                        help="the folder to write request.md and resources/ into; created when missing")
    parser.add_argument("--draft", dest="is_draft", action="store_true",
                        help="plan the video first, drawing nothing (the outline, the script and the direction), and "
                             "write the plan into request.md's sections and the cast's library pictures into "
                             "resources/, for you to change; a request.md already there is kept as "
                             "request.before-draft.md")
    parser.add_argument("--topic", dest="topic_text", default=None,
                        help="with --draft: the subject of the video, in words; without it, the draft plans from the "
                             "idea and sections of the request.md already in the folder")
    parser.add_argument("--language", dest="language", default=None, help="with --draft: en, de or tr (default en)")
    parser.add_argument("--about-duration", dest="about_duration_s", type=float, default=None,
                        help="with --draft: a wish for the length in seconds, told to the workers and never checked")
    parser.add_argument("--format", dest="video_format", choices=video_format.VIDEO_FORMATS, default=None,
                        help="with --draft: landscape (1920 x 1080) or shorts (1080 x 1920); left out, the setting "
                             "video.defaultFormat (shorts); the run line at the top of request.md carries one given")
    parser.add_argument("--presenter", dest="presenter", default=None,
                        help="with --draft: a talking presenter's face (young-woman, older-woman, man, cartoon-woman) or a photo's path, or none "
                             "for a video without her; left out, the setting presenter.defaultFace (young-woman); "
                             "the run line at the top of request.md carries one given")


def build_draft_run_args(args: argparse.Namespace,
                         output_file: Path,
                         is_resuming: bool,
                         last_phase: int) -> argparse.Namespace:
    """Give me the `run` line a draft runs: the request's subject and options, its working run folder as the output,
    phases up to `last_phase` (only that phase when resuming past phase 2)."""

    is_first_part = last_phase == DRAFT_SCRIPT_PHASE
    is_new = is_first_part and not is_resuming
    folder = args.request_folder.expanduser()
    # a new draft with no topic plans from the request.md the owner already wrote
    is_from_request = is_new and args.topic_text is None and (folder / request_sections.REQUEST_FILE).is_file()

    return argparse.Namespace(
        topic_text=args.topic_text if is_new else None, target_file=None,
        request_folder=folder if is_from_request else None,
        concept_name="", style_name="", taste_name="", output_kind="", duration_s=None, about_duration_s=args.about_duration_s, video_format=args.video_format,
        presenter=args.presenter, has_captions=True, language=args.language, output_file=output_file,
        only_phase=None if is_first_part else last_phase, from_phase=None,
        to_phase=last_phase if is_first_part else None, item_slugs=[], redo_reason="", is_dry_run=False,
        max_attempts=None, is_resuming=is_resuming or not is_first_part, is_presenter_final=False, logger=args.logger)


def _build_run_flags(args: argparse.Namespace) -> str:
    """Give me the flags the run line at the top of the drafted request.md carries beside `--request`: the ones the
    draft was given; one left out is the run's own default, as it was for the draft."""

    flags = ""
    if args.video_format is not None:
        flags += f" --format {args.video_format}"
    if args.presenter is not None:
        flags += f" --presenter {shlex.quote(args.presenter or 'none')}"

    return flags


def _write_draft(args: argparse.Namespace,
                 model: object | None) -> int:
    """Plan the video as phases 1, 2 and 4 do, and write the plan into the request folder."""

    folder = args.request_folder.expanduser()
    output_file = folder.resolve() / f"{request_sections.DRAFT_RUN_NAME}.mp4"
    paths = run_command.resolve_paths(build_draft_run_args(args=args,
                                                           output_file=output_file,
                                                           is_resuming=False,
                                                           last_phase=DRAFT_SCRIPT_PHASE))

    # 1. an unfinished draft goes on where it stopped; a new one needs a subject
    is_resuming = RunStore.load_latest(paths.runs_root) is not None
    request_file = folder / request_sections.REQUEST_FILE
    if not is_resuming and args.topic_text is None and not request_file.is_file():
        args.logger.error(f"--draft needs a subject: give --topic, or write the idea into {request_file} first")
        return 2
    if is_resuming:
        args.logger.info(f"going on with the unfinished draft in {paths.output_root} (delete that folder to start "
                         f"a new draft)")

    # 2. the outline and the script, as `run --to 2` makes them
    code = run_command.cmd_run(build_draft_run_args(args=args,
                                                    output_file=output_file,
                                                    is_resuming=is_resuming,
                                                    last_phase=DRAFT_SCRIPT_PHASE), model)
    if code != 0:
        args.logger.error("the draft stopped before its script was accepted; the same command goes on from there")
        return code

    # 3. every animation timed by its reading time, which is all the director needs: nothing is spoken
    request_draft_service.write_reading_timing(paths)

    # 4. the direction and the casting, as `run --phase 4` makes them
    code = run_command.cmd_run(build_draft_run_args(args=args,
                                                    output_file=output_file,
                                                    is_resuming=True,
                                                    last_phase=DRAFT_DIRECTION_PHASE), model)
    if code != 0:
        args.logger.error("the draft stopped before its direction was accepted; the same command goes on from there")
        return code

    # 5. the cast's library pictures into resources/, and the plan into request.md
    resources_dir = request_folder_service.write_resources_folder(folder)
    direction = phase_file_service.read_phase_file(paths, DRAFT_DIRECTION_PHASE)
    picture_dict, credit_list = request_draft_service.copy_library_pictures(cast_list=direction["cast"],
                                                                            resources_dir=resources_dir)
    kept = request_draft_service.keep_earlier_request(folder)
    request_draft_service.write_draft_request(folder=folder,
                                              paths=paths,
                                              run_flags=_build_run_flags(args),
                                              picture_dict=picture_dict,
                                              credit_list=credit_list)
    shutil.rmtree(paths.output_root)

    # 6. what the owner does next
    args.logger.info("")
    if kept is not None:
        args.logger.info(f"kept the earlier request.md as {kept.name}")
    args.logger.info(f"wrote {request_file}: {len(direction['scenes'])} scene(s) planned, {len(picture_dict)} "
                     f"picture(s) copied into {resources_dir}/; change what you want")
    args.logger.info(f"then: mvs run --request {folder}{_build_run_flags(args)} --output output/{folder.name}.mp4")

    return 0


def cmd_new_request(args: argparse.Namespace,
                    model: object | None = None) -> int:
    """Write the request folder, drafted with `--draft`; `model`, a test's fake, answers the draft's workers."""

    if args.is_draft:
        return _write_draft(args, model)
    for name, flag in DRAFT_ONLY_FLAGS.items():
        if getattr(args, name):
            args.logger.warning(f"{flag} is used only with --draft")
    folder = args.request_folder.expanduser()
    is_new = request_folder_service.write_request_template(folder)
    request_file = folder / request_sections.REQUEST_FILE
    if is_new:
        args.logger.info(f"wrote {request_file}: fill the sections you want, leave the others empty")
    else:
        args.logger.info(f"kept {request_file}: it was already there, and nothing in it changed")
    args.logger.info(f"pictures go in {folder / request_sections.RESOURCES_DIR}/, named in request.md as "
                     f"resource:<file name>")
    args.logger.info(f"then: mvs run --request {folder} --output output/{folder.name}.mp4")

    return 0
