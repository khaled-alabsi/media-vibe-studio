"""`run`: the only command that calls a model.

Exit codes are the contract a caller depends on: 0 every selected phase finished and every scene
reached a terminal status, 1 a phase failed or something is blocked, 2 the line could not be
honoured (a bad target, a contradictory phase selection, a model that lacks what its role needs),
130 an operator stopped it.

This replaces the engine's own `run`, which resolves a repository directory and a name inside it. A
chain pipeline is pointed at ONE FILE and told where to write, and is told which numbered phases to
run. The sequence is marked step by step inside `cmd_run`.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

import config
from agent_client.agent_errors import ControlStop
from agent_client.attempt_budget import AttemptBudget
from graph import graph_assembly
from graph import graph_state
from models import output_contract
from models import output_kind
from models import presenter_stage
from models import request_sections
from models import video_format
from models.phase_request import PhaseRequest
from models.pipeline_errors import MissingModelCapability
from models.run_errors import BadTarget, ModelUnavailable
from models.run_identity import RunIdentity
from models.run_input_request import RunInputRequest
from models.run_paths import RunPaths
from models.workflow_errors import WorkflowRefused
from run_state import run_store_service
from run_state.run_context import RunContext
from services import call_log_service
from services import chat_model_service
from services import cli_log_service
from services import control_signal_service
from services import harness_pipe_service
from services import ignore_list_service
from services import machine_awake_service
from services import model_capability_service
from services import performance_log_service
from services import presenter_service
from services import request_folder_service
from services import run_paths_service
from services import run_input_service
from services import run_resume_service
from services import studio_project_service
from services import voice_personality_service
from services import workflow_compile_service
from utils import display_path_utils
from utils import output_kind_utils

__all__ = ["cmd_run", "resolve_paths", "build_phase_request", "build_run_context", "ITEM_PHASE_NUMBER", "BadTarget"]

# The phase `--item` re-runs: the one that loops over scenes.
ITEM_PHASE_NUMBER = output_contract.PHASE_NUMBERS["work"]
# Every ending `--output` may have, whatever the kind.
KNOWN_SUFFIXES = tuple(sorted({suffix for suffixes in output_kind.OUTPUT_SUFFIXES.values() for suffix in suffixes}))
DEFAULT_LANGUAGE = "en"                                       # neither `--language` nor a request's Language line
STORED_REQUEST_KEYS = ("folder", "sections", "resources", "clips")   # what `00_input.json` keeps of a request folder
TALL_KINDS = (output_kind.VIDEO, output_kind.SILENT, output_kind.ANIMATION)   # the kinds `--format shorts` can make
NO_PRESENTER_NAMES = ("", "none")                             # `--presenter none` (or empty): a video without her


def resolve_paths(args: argparse.Namespace) -> RunPaths:
    """The one place the command line becomes a layout. Nothing is guessed."""

    # The engine's carriers name a target as a folder plus a name inside it. A file target is exactly
    # that pair, so nothing in the engine changes: the folder is the file's own, the name is the
    # file's, and everything this run writes goes under the output folder the line names.

    output_file = args.output_file.expanduser().resolve()
    if output_file.suffix.lower() not in KNOWN_SUFFIXES:
        raise BadTarget(f"--output names the MP4, PNG or GIF to write, such as output/topic.mp4 or output/topic.png, "
                        f"not {output_file.name}")
    output_root = output_file.with_suffix("")
    if args.target_file is not None:
        target_file = args.target_file.expanduser().resolve()
        if not target_file.is_file():
            raise BadTarget(f"{target_file} is not a file")
    else:
        # a topic has no file of its own: the run's input record stands in as the target
        target_file = output_root / output_contract.INPUT_FILE

    return RunPaths(repository=target_file.parent, module=target_file.name, output_root_override=output_root)


def _resolve_output_kind(args: argparse.Namespace,
                         topic_text: str) -> tuple[str, str]:
    """What a new run makes, and why, as the console says it: `--kind`, then the output's ending, then the topic's
    words, then a video."""

    suffix = args.output_file.suffix.lower()
    if args.output_kind:
        return args.output_kind, "from --kind"
    if suffix in output_kind.KIND_BY_SUFFIX:
        return output_kind.KIND_BY_SUFFIX[suffix], f"from the ending {suffix}"
    kind, matched_words = output_kind_utils.detect_output_kind(topic_text)
    if matched_words:
        return kind, f"from the words \"{matched_words}\""

    return output_kind.DEFAULT_OUTPUT_KIND, "the default"


def _read_followed_project(project_file: Path,
                           args: argparse.Namespace,
                           kind: str) -> dict:
    """Give me the studio project a request folder carries, refused by name when no video can follow it: the run is
    not a narrated video, `--format` names the other shape, a scene has no words or a tool d2v lacks."""

    if kind != output_kind.VIDEO:
        raise BadTarget(f"the request folder carries a studio project, which makes a narrated video; the kind is "
                        f"{kind}")
    project = studio_project_service.read_project(project_file)
    format_name = studio_project_service.KINDS_TO_FORMAT[project["kind"]]
    if args.video_format is not None and args.video_format != format_name:
        raise BadTarget(f"--format {args.video_format}: the studio project is a {project['kind']}, a {format_name} "
                        f"video; change the project's kind in the studio instead")
    studio_project_service.check_project(project)

    return project


def _resolve_run_input(paths: RunPaths,
                      args: argparse.Namespace) -> tuple[dict, str]:
    """Write what a new run was asked to make, or read what an earlier run of this folder was asked; and why it makes
    its kind."""

    request_folder = getattr(args, "request_folder", None)
    is_new_subject = args.topic_text is not None or args.target_file is not None or request_folder is not None
    if is_new_subject and not args.is_resuming:
        # 1. a request folder gives the subject, and the length and the language the command line does not give
        owner_request = request_folder_service.read_request(request_folder.expanduser()) if request_folder else None
        topic_text = owner_request["idea"] if owner_request else args.topic_text
        asked_duration_s = owner_request["durationSeconds"] if owner_request else None
        if args.duration_s is not None and args.about_duration_s is not None:
            raise BadTarget("give --duration (a hard length) or --about-duration (a wish for the length), not both")
        is_duration_hard = args.duration_s is not None
        if is_duration_hard:
            asked_duration_s = args.duration_s
        if args.about_duration_s is not None:
            asked_duration_s = args.about_duration_s
        language = args.language or (owner_request or {}).get("language") or DEFAULT_LANGUAGE

        # 2. what the run makes, and whether the output's ending can hold it
        kind, kind_reason = _resolve_output_kind(args, topic_text or "")
        output_file = args.output_file.expanduser().resolve()
        allowed_suffixes = output_kind.OUTPUT_SUFFIXES[kind]
        if output_file.suffix.lower() not in allowed_suffixes:
            raise BadTarget(f"the kind {kind} ({kind_reason}) is written as {' or '.join(allowed_suffixes)}, so "
                            f"--output {output_file.name} cannot be made: name it {output_file.stem}"
                            f"{allowed_suffixes[0]}, or give the --kind that writes {output_file.suffix}")
        # a request folder with the studio's project: the run follows it, in the shape its kind names
        project_file = studio_project_service.find_project_file(Path(owner_request["folder"])) if owner_request else None
        studio_project = _read_followed_project(project_file=project_file, args=args, kind=kind) if project_file else None
        chosen_format = (studio_project_service.KINDS_TO_FORMAT[studio_project["kind"]] if studio_project
                         else _choose_video_format(args=args, kind=kind, kind_reason=kind_reason))
        presenter = _choose_presenter(args=args,
                                      kind=kind)
        # an image has no length, so whatever `--duration` says is not stored
        duration_s = output_kind.DEFAULT_DURATION_S[kind] if asked_duration_s is None else asked_duration_s
        if kind == output_kind.IMAGE:
            duration_s = output_kind.DEFAULT_DURATION_S[kind]

        # 3. the request's pictures copied into the run folder, and what the run was asked written to 00_input.json
        paths.output_root.mkdir(parents=True, exist_ok=True)
        stored_request = None
        if owner_request:
            for name in owner_request["skippedFiles"]:
                args.logger.warning(f"resources/{name} is not used: only PNG, JPG and SVG pictures and MP4 recordings are")
            request_folder_service.copy_resources(Path(owner_request["folder"]), owner_request["resources"],
                                                  paths.output_root)
            stored_request = {key: owner_request[key] for key in STORED_REQUEST_KEYS}
        document = args.target_file.expanduser().resolve() if args.target_file else None
        # a request folder's `content.md` (the book of a project made step by step) is the document the video teaches;
        # its idea still reaches the planner in the video section
        if owner_request and owner_request["document"]:
            document, topic_text = Path(owner_request["document"]), None
        request = RunInputRequest(topic=topic_text, document=document, duration_s=duration_s,
                                  is_duration_hard=is_duration_hard and kind != output_kind.IMAGE, language=language, output_file=output_file, output_kind=kind,
                                  has_captions=args.has_captions, owner_request=stored_request,
                                  video_format=chosen_format, presenter=presenter,
                                  is_presenter_given=getattr(args, "presenter", None) is not None,
                                  presenter_stage=_choose_presenter_stage(args),
                                  personality=_choose_personality(args=args, studio_project=studio_project))
        run_input = run_input_service.write_run_input(paths.output_root, request)
        run_input = run_input_service.write_profile(paths.output_root, getattr(args, "profile_name", "") or "")
        if studio_project:
            _, avatar_look_dict = studio_project_service.write_followed_files(studio_project, paths.output_root)
            run_input = run_input_service.write_studio_follow(paths.output_root, avatar_look_dict, chosen_format)
            args.logger.info(f"  follows : the studio project {studio_project['name']!r}, its {len(avatar_look_dict)} "
                             f"scene(s), words, actions and avatars as the owner built them")

        return run_input, kind_reason
    run_input = _keep_run_profile(paths=paths, args=args)
    stored_kind = run_input["outputKind"]
    if args.output_kind and args.output_kind != stored_kind:
        args.logger.warning(f"--kind {args.output_kind} is not used: this run folder was planned as a {stored_kind}, "
                            f"and makes one")
    # a presenter is laid on by the assembly alone, so a resume may add one to a run, change it or take it out
    # (`--presenter none`); with no `--presenter` the run keeps the one it recorded, never the settings' default
    if getattr(args, "presenter", None) is not None:
        presenter = _choose_presenter(args=args,
                                      kind=stored_kind)
        if presenter != run_input["presenter"]:
            run_input = run_input_service.write_presenter(paths.output_root, presenter)
    # `--presenter-final` makes the animated version of the video this folder holds as a draft
    if getattr(args, "is_presenter_final", False) and run_input["presenterStage"] != presenter_stage.FINAL:
        run_input = run_input_service.write_presenter_stage(paths.output_root, presenter_stage.FINAL)
    # the shape changes before the pictures are planned: the plan, the script and the voice fit either shape, and a
    # wide video the owner wanted tall was otherwise made again from its plan up
    asked_format = getattr(args, "video_format", None)
    stored_format = run_input.get("videoFormat", video_format.UNRECORDED_VIDEO_FORMAT)
    if asked_format and asked_format != stored_format:
        if (paths.output_root / output_contract.DIRECTION_FILE).exists():
            raise BadTarget(f"--format {asked_format}: this run's pictures are already planned in the "
                            f"{stored_format} shape; run `reset-to 3` "
                            f"on it first (it keeps the plan, the script and the voice), then resume with --format")
        run_input = run_input_service.write_video_format(paths.output_root, asked_format)

    return run_input, f"as {output_contract.INPUT_FILE} says"


def _keep_run_profile(paths: RunPaths,
                      args: argparse.Namespace) -> dict:
    """Give me an earlier run's input, run with the settings profile it was started with: a line on the folder that
    names `--profile` records that one instead, and one that names none reads the recorded one. A skill-mode run's
    `--item` line with no profile once sent its pictures to the model host of the plain settings, a machine its owner
    had said to leave alone."""

    run_input = run_input_service.read_run_input(paths.output_root)
    asked_profile = getattr(args, "profile_name", "") or ""
    if asked_profile and asked_profile != run_input["profile"]:
        return run_input_service.write_profile(paths.output_root, asked_profile)
    if not asked_profile and run_input["profile"]:
        changed = config.load_profile(run_input["profile"])
        os.environ[config.PROFILE_ENV_VAR] = run_input["profile"]
        args.logger.info(f"profile {run_input['profile']} (this run's own): {', '.join(changed)}")

    return run_input


def _choose_video_format(args: argparse.Namespace,
                         kind: str,
                         kind_reason: str) -> str:
    """Give me the shape a new run takes: the one `--format` names, else the settings' default; an image is one wide
    picture, so it takes the default never and a tall `--format` is refused."""

    if args.video_format is None:
        if kind not in TALL_KINDS:
            return video_format.LANDSCAPE
        return config.settings.video.default_format
    if args.video_format != video_format.LANDSCAPE and kind not in TALL_KINDS:
        raise BadTarget(f"--format {args.video_format} is for a video or an animation: the kind is {kind} "
                        f"({kind_reason}), which is one wide picture")

    return args.video_format


def _choose_presenter(args: argparse.Namespace,
                      kind: str) -> str:
    """Give me the presenter a run takes, once its face is found: the one `--presenter` names, else the settings'
    default face; "" for none. Only a narrated video has a voice to speak: a named presenter on another kind is
    refused, and the default face is left out of it without a word."""

    asked = getattr(args, "presenter", None)
    is_default = asked is None
    presenter = config.settings.presenter.default_face if is_default else asked
    if presenter in NO_PRESENTER_NAMES:
        return ""
    if kind != output_kind.VIDEO:
        if is_default:
            return ""
        raise BadTarget(f"--presenter is for a narrated video: the kind is {kind}, which has no voice to speak")
    presenter_service.find_face(presenter)

    return presenter


def _choose_personality(args: argparse.Namespace,
                        studio_project: dict | None) -> str:
    """Give me the voice personality a run takes: the one `--personality` names, else the one a followed studio project
    chose; "" for none. A name that is no personality of assets/voice-personalities/ is refused by name."""

    personality = getattr(args, "personality", None) or (studio_project or {}).get("personality") or ""
    if personality and personality != voice_personality_service.CUSTOM_PERSONALITY:
        voice_personality_service.load_personality(name=personality)

    return personality


def _choose_presenter_stage(args: argparse.Namespace) -> str:
    """Give me the version of its presenter a new run makes: `final` when `--presenter-final` asks, else the setting
    presenter.defaultStage (`draft` in playbook.default.json: her still portrait, so no presenter model is waited for)."""

    if getattr(args, "is_presenter_final", False):
        return presenter_stage.FINAL

    return config.settings.presenter.default_stage


def _reset_assembly_for_final(paths: RunPaths,
                              store: run_store_service.RunStore) -> bool:
    """Make the assembly of a finished draft run due again, so `--resume --presenter-final` makes her clips: a resume
    skips a finished phase. Give me whether it did; nothing else of the run is touched."""

    report_path = paths.output_root / output_contract.SUMMARY_FILE
    if store.get_phase("finalize") != "complete" or not report_path.is_file():
        return False
    if json.loads(report_path.read_text(encoding="utf-8")).get("presenterStage") != presenter_stage.DRAFT:
        return False
    store.set_phase("finalize", "pending")

    return True


def build_phase_request(args: argparse.Namespace) -> PhaseRequest:
    """`--phase`, `--from`, `--to` and `--item`, as the range of phases this run is asked for."""

    numbers = sorted(output_contract.PHASE_FILES)
    first, last = numbers[0], numbers[-1]
    if args.only_phase is not None and (args.from_phase is not None or args.to_phase is not None):
        raise BadTarget("--phase runs exactly one phase, so it cannot be combined with --from or --to")
    if args.item_slugs and (args.only_phase, args.from_phase, args.to_phase) != (None, None, None):
        raise BadTarget(f"--item re-runs phase {ITEM_PHASE_NUMBER} for the named scene(s), so it cannot be "
                        "combined with --phase, --from or --to")
    if getattr(args, "redo_reason", "") and not args.item_slugs:
        raise BadTarget("--reason says what to change in a scene, so it needs --item naming that scene")
    if args.item_slugs:
        first = last = ITEM_PHASE_NUMBER
    if args.only_phase is not None:
        first = last = args.only_phase
    if args.from_phase is not None:
        first = args.from_phase
    if args.to_phase is not None:
        last = args.to_phase
    for number in (first, last):
        if number not in output_contract.PHASE_FILES:
            raise BadTarget(f"there is no phase {number}. The phases are: "
                            + ", ".join(f"{n} ({output_contract.PHASE_FILES[n]['phase']})" for n in numbers))
    if first > last:
        raise BadTarget(f"--from {first} is after --to {last}, so no phase is selected")

    return PhaseRequest(first=first, last=last, selected_slugs=tuple(args.item_slugs))


def _read_budgets(max_attempts: int | None = None) -> dict:
    """What a NEW run records, so a resume works to the budgets it started under; `--max-attempts` sets the tries."""

    budgets = config.settings.budgets

    return {"maxAttempts": max(1, max_attempts) if max_attempts else budgets.max_attempts,
            "attemptTimeoutS": budgets.attempt_timeout_s}


def _open_run(paths: RunPaths,
              args: argparse.Namespace) -> run_store_service.RunStore:
    """The run this command drives: the newest one continued, or a new one minted. `--resume` is
    opt-in, and it refuses when there is nothing to resume."""

    if args.is_resuming:
        store = run_store_service.RunStore.load_latest(paths.runs_root)
        if store is None:
            raise BadTarget(f"no run to resume under {paths.runs_root}. Drop --resume to start one.")
        # A run begun at a later phase (`--from N`) records only the phases it ran: the earlier ones the folder holds
        # are taken from their files, so a plain `--resume` goes on where the work stands and never runs phase 1
        # again, nor asks for records the item phase already holds. What the run itself recorded stands.
        store.data["phases"] = {**run_resume_service.describe_finished_phases(paths), **store.data.get("phases", {})}
        if args.max_attempts:
            store.data["budgets"] = {**store.data.get("budgets", {}), **_read_budgets(args.max_attempts)}
        store.save()

        return store

    run_id = run_store_service.new_run_id(is_dry_run=args.is_dry_run)
    store = run_store_service.RunStore.create(paths.run_state(run_id),
                                              RunIdentity.for_run(run_id, paths),
                                              budgets=_read_budgets(args.max_attempts),
                                              models=chat_model_service.describe_roles())
    store.save()

    return store


def _record_followed_plan(paths: RunPaths,
                          store: run_store_service.RunStore) -> None:
    """Make the plan of a run that follows a studio project the run's own: the outline, the script and the direction
    are the owner's files, so those three phases are complete and no planner, scriptwriter or director is asked; the
    scenes are the queue the voice and the scene phase work through."""

    outline = json.loads(paths.loop_items.read_text(encoding="utf-8"))
    store.seed_items([{"slug": item["slug"], "index": item["index"], "kind": item["kind"]} for item in outline["items"]])
    for phase in ("enumerate", "script", "direct"):
        store.set_phase(phase, "complete")


def build_run_context(paths: RunPaths,
                      store: run_store_service.RunStore,
                      selection: PhaseRequest,
                      args: argparse.Namespace,
                      model: object | None = None) -> RunContext:
    """Everything a node is handed that is not state, assembled once; `model` answers every worker when given (a
    test's fake), else each worker's role resolves its own."""

    run_dir = store.path.parent
    budgets = config.settings.budgets

    return RunContext(
        repository=paths.repository, module=paths.module, paths=paths, store=store,
        run_dir=run_dir, log=args.logger,
        budget=AttemptBudget(model_calls=budgets.model_calls, tool_calls=budgets.tool_calls,
                             recursion_limit=budgets.recursion_limit,
                             attempt_timeout_s=int(store.read_budget("attemptTimeoutS",
                                                                    budgets.attempt_timeout_s)),
                             repeat_limit=budgets.repeat_limit),
        ignore=ignore_list_service.load_ignore_list(),
        is_dry_run=args.is_dry_run,
        selected_slugs=list(selection.selected_slugs),
        redo_reason=getattr(args, "redo_reason", ""),
        control_check=lambda: control_signal_service.check(run_dir, args.logger),     # waits out a pause between items and attempts
        model=model,
        # No window is read from the host here, so `role_windows` stays empty and each call's context share is
        # measured against its role's configured `num_ctx`: a host that loaded a smaller window reads as roomier.
    )


def _report_run(ctx: RunContext,
                store: run_store_service.RunStore,
                final: dict) -> int:
    """What came out, the cost of every call, and the status the exit code reports."""

    written = final.get("written", [])
    blocked = final.get("blocked", [])
    counts = store.count_by_status()
    ctx.log.info("")
    ctx.log.info(f"written {len(written)}  blocked {len(blocked)}  "
                 f"skipped {counts.get('skipped', 0)}  of {counts.get('total', 0)} scene(s)")
    if not ctx.is_dry_run:
        ctx.log.info("")
        ctx.log.info(call_log_service.render_metrics_table(call_log_service.read_call_metrics(ctx.run_dir)))
    failed = [name for name, status in final.get("phases", {}).items() if status == "failed"]
    if failed:
        store.set_status("failed")

        return 1
    # a video made without a part the request named (the presenter) says so on the run's last line, loudly, so
    # nobody sends it as finished; the assembly's report names each part and why
    missing_part_list, video_name = [], ""
    summary_path = ctx.paths.output_root / output_contract.SUMMARY_FILE
    if final.get("phases", {}).get("finalize") in ("complete", "incomplete") and summary_path.is_file():
        summary = json.loads(summary_path.read_text(encoding="utf-8"))
        if final["phases"]["finalize"] == "incomplete":
            missing_part_list, video_name = summary.get("notWhole", []), display_path_utils.render_path(
                Path(summary["video"]))
        # which version of the presenter this video holds, and how to get the other one
        if summary.get("presenterStage") == presenter_stage.DRAFT:
            ctx.log.info(f"{presenter_stage.DRAFT_LINE}. For the final version, with her animated, run: "
                         f"run --output {display_path_utils.render_path(Path(summary['video']))} --resume "
                         f"--presenter-final")
        elif summary.get("presenterStage") == presenter_stage.FINAL:
            ctx.log.info(presenter_stage.FINAL_LINE)
    if blocked or "blocked" in final.get("phases", {}).values() or missing_part_list:
        store.set_status("incomplete")
        for slug in blocked:
            ctx.log.warning(f"  blocked: {slug}")
        for part in missing_part_list:
            ctx.log.warning(f"NOT WHOLE: {part}. Resume this run (`run --output {video_name} --resume`) when a "
                            f"machine can make it; send the video only after that")

        return 1
    store.set_status("complete")

    return 0


def _find_workflow_names(args: argparse.Namespace) -> dict:
    """Give me the concept, style and taste the run's workflow is built from: each one the line names, and for a request
    folder holding a Studio project, each one the line leaves out taken from the project (`concept`, `videoStyle`,
    `taste`), so a project made in a style runs on that style's steps. A new video that names no taste takes its style's
    default taste; a project that names none keeps the style as it is written."""

    names = {"concept": args.concept_name, "style": args.style_name, "taste": args.taste_name}
    request_folder = getattr(args, "request_folder", None)
    project_file = studio_project_service.find_project_file(request_folder.expanduser()) if request_folder else None
    if project_file:
        project = studio_project_service.read_project(project_file)
        for name, project_key in (("concept", "concept"), ("style", "videoStyle"), ("taste", "taste")):
            names[name] = names[name] or project.get(project_key) or names[name]
    else:
        names["taste"] = names["taste"] or workflow_compile_service.find_default_taste(context_dir=config.AGENT_CONTEXT_DIR,
                                                                                       style=names["style"])

    return names


def _prepare_workflow(paths: RunPaths,
                      args: argparse.Namespace,
                      model: object | None) -> list[str]:
    """Build the run's workflow from `--concept`, `--style` and `--taste` and keep it in the run folder, where every
    worker reads its step's text; a resumed run named none keeps the one it has. Give me the lines the console prints
    for the steps the agent does before the run (skill mode)."""

    names = _find_workflow_names(args=args)
    workflow = workflow_compile_service.read_run_workflow(output_root=paths.output_root)
    if any(names.values()) or workflow is None:
        workflow = workflow_compile_service.compile_workflow(context_dir=config.AGENT_CONTEXT_DIR, **names)
    is_agent_answering = model is None and config.settings.resolve_model_for("default").spec.startswith("harness:")
    agent_line_list = workflow_compile_service.check_program_steps(context_dir=config.AGENT_CONTEXT_DIR,
                                                                   workflow=workflow,
                                                                   is_agent_answering=is_agent_answering)
    workflow_compile_service.write_run_workflow(output_root=paths.output_root, workflow=workflow)
    level_names = ", ".join(workflow.levels[1:]) or "the base steps only"

    return [f"workflow : {' -> '.join(step.id for step in workflow.steps)} ({level_names})", *agent_line_list]


def cmd_run(args: argparse.Namespace,
            model: object | None = None) -> int:
    """Run the phases the line selects; `model`, a test's fake, answers every worker instead of the configured ones."""

    # STEP 1: resolve what this run is about, and refuse instead of guessing
    try:
        paths = resolve_paths(args)
        selection = build_phase_request(args)
        run_input, kind_reason = _resolve_run_input(paths, args)
        workflow_line_list = _prepare_workflow(paths=paths, args=args, model=model)
        store = _open_run(paths, args)
        if run_input["isStudioProject"] and not args.is_resuming:
            _record_followed_plan(paths=paths, store=store)
        if args.is_resuming and getattr(args, "is_presenter_final", False):
            _reset_assembly_for_final(paths, store)
        # the configured hosts are asked only when their models answer: a given model is no host's
        is_host_asked = not args.is_dry_run and model is None
        capability_lines = model_capability_service.check_role_capabilities() if is_host_asked else []
    except (BadTarget, ModelUnavailable, MissingModelCapability, WorkflowRefused) as exc:
        args.logger.error(str(exc))

        return 2

    # `--voice-check` and `--no-voice-check` decide for this run; a line without either leaves the setting as it is
    if getattr(args, "is_voice_check_on", None) is not None:
        config.settings.narration.voice_line_check.is_on = args.is_voice_check_on

    # STEP 2: create the directories this run owns and stage the instructions the prompts are built
    # from. Idempotent, and done on a resume too, so the staged copy is the current one.
    run_paths_service.ensure_run_paths(paths)
    ctx = build_run_context(paths=paths,
                            store=store,
                            selection=selection,
                            args=args,
                            model=model)

    # STEP 3: clear a control signal an earlier session left behind, or it stops this run at once
    stale = control_signal_service.read_signal(ctx.run_dir)
    if stale:
        control_signal_service.clear(ctx.run_dir)
        ctx.log.info(f"cleared a leftover {stale!r} signal from the previous session")

    # STEP 4: announce what this run is, so the log says which model wrote which record
    # The logger is passed, never left to the service's default: that default is a fixed name, and a
    # handler attached to a logger nobody writes to saves an empty file.
    cli_log = cli_log_service.open_cli_log(ctx.run_dir, ctx.module, logger=ctx.log)
    try:
        ctx.log.info(f"run {store.data['runId']}  phases {selection.first}..{selection.last}")
        subject = run_input["topic"] or display_path_utils.render_path(Path(run_input["document"]))
        ctx.log.info(f"  subject : {subject}  ({run_input['durationSeconds']:.0f} s, {run_input['language']})")
        if run_input["request"]:
            owner_request = run_input["request"]
            filled = [request_sections.SECTION_HEADINGS[key] for key, text in owner_request["sections"].items() if text]
            ctx.log.info(f"  request : {display_path_utils.render_path(Path(owner_request['folder']))}  "
                         f"(sections: {', '.join(filled)}; pictures: {len(owner_request['resources'])})")
        ctx.log.info(f"  kind    : {run_input['outputKind']} ({kind_reason})")
        for line in workflow_line_list:
            ctx.log.info(f"  {line}")
        ctx.log.info(f"  output  : {display_path_utils.render_path(Path(run_input['outputFile']))}")
        ctx.log.info(f"  folder  : {display_path_utils.render_path(ctx.paths.output_root)}")
        ctx.log.info(f"  cli log: {display_path_utils.render_path(cli_log.baseFilename)}")
        for row in chat_model_service.describe_roles():
            # a harness role is answered by an agent: it has no context window to name
            window = "answered by the agent" if row["provider"] == "harness" else f"num_ctx={row['num_ctx']}"
            ctx.log.info(f"  {row['role']:12} {row['provider']}:{row['model']} ({window})")
        for line in capability_lines:
            ctx.log.info(f"  {line}")
        if ctx.is_dry_run:
            ctx.log.info("  DRY RUN: prompts are rendered, no model is called")
        # Every item and phase writes its time and cost to `performance.jsonl` as it ends; the session line opened
        # here is what tells a resumed run's lines apart.
        session = performance_log_service.open_session(ctx, selection.first, selection.last)

        # STEP 5: build the graph and the state it starts from, and drive it to the end
        graph = graph_assembly.build_graph(ctx)
        state = graph_state.new_run_state(selection.first, selection.last, is_dry_run=ctx.is_dry_run)
        # The run's OWN step budget, never one attempt's: the graph takes one step per item plus one
        # per phase, so its steps grow with the work. Handed `recursion_limit`, every run over about
        # 75 items stopped before its first model call.
        try:
            # an unattended Mac went to sleep every 15 minutes and froze the local model mid-answer
            with machine_awake_service.keep_awake():
                final = graph.invoke(state, {"recursion_limit": config.settings.budgets.run_steps})
        except ControlStop as exc:
            ctx.log.warning(f"stopped: {exc}")
            store.set_status("interrupted")
            performance_log_service.record_run(ctx, session, "interrupted")

            return 130
        except Exception:                                 # any other fault: the run folder and the performance record say it failed
            store.set_status("failed")
            performance_log_service.record_run(ctx, session, "failed")
            raise

        # STEP 6: report what came out, record the status the exit code reports, and what the session cost
        code = _report_run(ctx, store, final)
        performance_log_service.record_run(ctx, session, store.data.get("status", "unknown"))

        return code
    finally:
        # an `answer --wait` listening for the next request learns that none comes: the run ended, however it ended
        harness_pipe_service.send_notice(config.HARNESS_DIR, "run ended; its console says how")
        cli_log_service.close_cli_log(cli_log, logger=ctx.log)
