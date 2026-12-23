"""The command surface of a chain pipeline. One implementation per command, dispatched from one table.

`main.py` imports `main` from here and calls it. `HANDLERS` is the single dispatch point.

This replaces the engine's own command surface, for one reason: that one takes a REPOSITORY and a
name inside it, and offers `chat`, `sessions` and `tool` over an agent's tool set. A chain pipeline
takes ONE FILE and an output folder, has no agent to talk to and no tools to run by hand, and needs
to say which numbered phases to run.

**A command is added only once the engine behind it exists.** A command with nothing behind it is a
stub that lies.

Parsing is separated from dispatch on purpose. `build_parser()` is a pure function of the command
line, so what a line MEANS can be checked without any of it being run.
"""

from __future__ import annotations

import argparse
import logging
import os
import sys
from pathlib import Path

import config
from cli import answer_command
from cli import assets_command
from cli import build_command
from cli import draw_command
from cli import make_music_command
from cli import model_server_setup_command
from cli import music_video_command
from cli import picture_check_command
from cli import render_scene_command
from cli import recording_import_command
from cli import request_command
from cli import research_check_command
from cli import reset_command
from cli import run_command
from cli import script_check_command
from cli import serve_models_command
from cli import serve_higgs_command
from cli import serve_nano_command
from cli import setup_commands
from cli import skill_mode_setup_command
from cli import step_command
from cli import story_check_command
from cli import tall_check_command
from cli import workflow_command
from cli import voice_sample_command
from models import output_kind
from utils import ffmpeg_path_utils

__all__ = ["main", "build_parser", "HANDLERS"]

HANDLERS = {
    "run": run_command.cmd_run,               # make a video or an image: outline, script, timing, scenes, assembly
    "models": setup_commands.cmd_models,      # what each role resolved to
    "probe": setup_commands.cmd_probe,        # are the configured model hosts reachable
    "reset-to": reset_command.cmd_reset_to,   # remove every phase after N from a run folder, as if it never ran
    "fetch-assets": assets_command.cmd_fetch_assets,  # download voices, TTS model and font once
    "export-schemas": assets_command.cmd_export_schemas,  # write the answer schemas into schemas/
    "answer": answer_command.cmd_answer,      # hand a run waiting on the harness host its answer
    "render-scene": render_scene_command.cmd_render_scene,  # one scene rendered again from its spec, no model call
    "new-request": request_command.cmd_new_request,  # a request folder to fill: request.md and resources/
    "check-tall": tall_check_command.cmd_check_tall,  # is a video or picture a 9:16 screen its picture fills
    "draw": draw_command.cmd_draw,            # a video's list of drawings, each from a real photo of its person, timed
    "make-music": make_music_command.cmd_make_music,  # a new track that follows a story's feeling, put into the sound library
    "check-story": story_check_command.cmd_check_story,  # where a viewer of a video's words loses the thread
    "check-script": script_check_command.cmd_check_script,  # the faults of a script a program can count, before a checker reads it
    "check-research": research_check_command.cmd_check_research,  # what a finished research misses: a source, a file, a description
    "check-pictures": picture_check_command.cmd_check_pictures,  # which pictures of a built scene do not belong to their sentences
    "step": step_command.cmd_step,            # one video made with the owner step by step, each step approved
    "setup-skill-mode": skill_mode_setup_command.cmd_setup_skill_mode,  # choose a setup and fetch its models
    "build": build_command.cmd_build,         # the video of a studio project: voice, scenes, assembly, no worker
    "serve-models": serve_models_command.cmd_serve_models,  # the host's models served by URL for the container
    "setup-model-server": model_server_setup_command.cmd_setup_model_server,  # choose and install serve-models' models
    "serve-higgs": serve_higgs_command.cmd_serve_higgs,  # the Higgs TTS 3 Arabic voice on port 8794
    "serve-nano": serve_nano_command.cmd_serve_nano,  # the MOSS-TTS Nano voice (the owner's) on port 8793
    "voice-from-recording": voice_sample_command.cmd_voice_from_recording,  # a saved voice made from a long recording of one voice
    "import-recording": recording_import_command.cmd_import_recording,  # the owner's game recording: cut to the game, with its words
    "workflow": workflow_command.cmd_workflow,  # the steps a video in a concept, style and taste is made by
    "music-video": music_video_command.cmd_music_video,  # the tools of a music video: beats, voice split, singer, mouth, mask, shot, render
}
"""Command name -> handler. Each handler is given the parsed arguments and returns an exit code."""

RUN_SHORTHAND_FLAGS = ("--topic", "--document", "--request")  # a line opening with one of these is a `run` line


def _build_common_parser(default_profile: str = "") -> argparse.ArgumentParser:
    """A parent parser, so `-v` is accepted after the subcommand as well as before it. Each command that has a profile of
    its own gets its own parent: a parent's arguments are shared objects, and a default set on one command's parser
    through them became every command's."""

    shared = argparse.ArgumentParser(add_help=False)
    shared.add_argument("-v", "--verbose", dest="is_verbose", action="store_true")
    # Read here rather than only at the top so `run --profile strict` works; the variable carries the name into a child
    # process, so a job the queue starts runs the profile its own line named.
    shared.add_argument("--profile", dest="profile_name", default=os.environ.get(config.PROFILE_ENV_VAR) or default_profile,
                        metavar="NAME", help="read playbook.NAME.json on top of the default and local settings files")

    return shared


COMMON = _build_common_parser()


# A MISSING TARGET IS A QUESTION, NOT AN ERROR PATH. Neither flag has a default: a run line that
# names no input or no output folder cannot be typed, where a defaulted one would start real model
# calls over whatever the default happened to point at.
def _add_target(parser: argparse.ArgumentParser) -> None:
    """What the run is about, what it makes, and where it goes. The output is required; the subject on a new run."""

    subject = parser.add_mutually_exclusive_group()
    subject.add_argument("--topic", dest="topic_text", default=None, help="the subject of the video, in words")
    subject.add_argument("--document", dest="target_file", type=Path, default=None,
                         help="a Markdown or text file the video teaches")
    subject.add_argument("--request", dest="request_folder", type=Path, default=None,
                         help="a request folder from `new-request`: request.md's idea is the subject, each of its "
                              "sections goes to its worker, and resources/ holds the pictures")
    parser.add_argument("--concept", dest="concept_name", default="",
                        help="the concept the video is made in (agent-context/concepts/NAME.md); read from the style "
                             "when a style is given")
    parser.add_argument("--style", dest="style_name", default="",
                        help="the style the video is made in (agent-context/styles/NAME.md): its workflow's steps and "
                             "each step's part of its text reach the workers")
    parser.add_argument("--taste", dest="taste_name", default="",
                        help="the taste of the style (agent-context/tastes/STYLE/NAME.md)")
    parser.add_argument("--kind", dest="output_kind", choices=output_kind.OUTPUT_KINDS, default="",
                        help="what to make: video (narrated, the default), silent (no voice), animation (one scene, "
                             "no voice) or image (one PNG); without it, the --output ending and then the topic's "
                             "words choose")
    parser.add_argument("--duration", dest="duration_s", type=float, default=None,
                        help="a hard length in seconds: a plan or a script too far off it is refused and written "
                             "again (an image has none)")
    parser.add_argument("--about-duration", dest="about_duration_s", type=float, default=None,
                        help="a wish for the length in seconds, told to the workers and never checked: nothing is "
                             "refused for its length (default by kind: 90 for a video, 12 for an animation; an image "
                             "has none; a request folder's Length line is a wish too)")
    parser.add_argument("--format", dest="video_format", choices=("landscape", "shorts"), default=None,
                        help="the shape of the video: landscape is 1920 x 1080; shorts is 1080 x 1920 (9:16) for "
                             "YouTube Shorts, TikTok and Reels, with the scene in the middle on a blurred copy of "
                             "itself and big captions clear of the feeds' buttons (default length about 90 s, a wish "
                             "and never checked; videos only). Left out, a new video or animation takes the setting "
                             "video.defaultFormat (shorts in playbook.default.json) and an image is wide; give "
                             "--format landscape for a wide video. On a resume it changes the "
                             "shape of a run whose pictures are not planned yet: after `reset-to 3` the plan, the "
                             "script and the voice are kept and every scene is drawn in the new shape")
    parser.add_argument("--presenter", dest="presenter", default=None,
                        help="a talking presenter who speaks each scene's narration in a corner of the screen: a face "
                             "of assets/presenters/ by its name (young-woman, older-woman, man, cartoon-woman) or a photo of a real face, front "
                             "on, head and shoulders; a narrated video only. Left out, a new narrated video takes the "
                             "setting presenter.defaultFace (young-woman in playbook.default.json), and a silent "
                             "video, an animation or an image none; give --presenter none for a video without her. "
                             "Given with `--phase 6` on a finished run, it is added to, changed in or (none) taken "
                             "out of that run, and only the assembly is made again; left out on a resume, the run "
                             "keeps the presenter it recorded")
    parser.add_argument("--presenter-final", dest="is_presenter_final", action="store_true",
                        help="make the final version of a video with a presenter: her talking clips (the avatar "
                             "model, hours of work) instead of her still portrait. A new video is first made as a "
                             "draft (setting presenter.defaultStage, draft in playbook.default.json): the voice, the "
                             "scenes and the layout are the final video's, and her clip is her portrait held for the "
                             "scene's length, made without any presenter model. On a finished draft, "
                             "`run --output ... --resume --presenter-final` makes her clips and assembles again; "
                             "nothing else is made again. On a new run it skips the draft")
    parser.add_argument("--personality", dest="personality", default=None,
                        help="a voice personality (a file of assets/voice-personalities/ by its name: iri, sunny, spark, anchor, "
                             "wren, blitz): a mood director gives each spoken line the mood that personality says it in, and every mood "
                             "is spoken with that personality's settings and pace. Left out, the narration is spoken with the "
                             "default mood table and the moods the scriptwriter wrote; a request folder's studio project "
                             "brings the personality it chose. `custom` is no personality")
    parser.add_argument("--no-captions", dest="has_captions", action="store_false",
                        help="a silent video shows no caption text on the picture")
    parser.add_argument("--language", dest="language", default=None,
                        help="en, de or tr (default: a request's Language line, else en)")
    parser.add_argument("--output", dest="output_file", type=Path, required=True,
                        help="the MP4, PNG or GIF to write; its run folder is the same path without its ending")


def _add_phase_selection(parser: argparse.ArgumentParser) -> None:
    """Which numbered phases to run. A phase that is not run is read from its file on disk."""

    parser.add_argument("--phase", dest="only_phase", type=int, default=None, metavar="N",
                        help="run exactly phase N and stop")
    parser.add_argument("--from", dest="from_phase", type=int, default=None, metavar="N",
                        help="run phase N and every phase after it")
    parser.add_argument("--to", dest="to_phase", type=int, default=None, metavar="N",
                        help="stop after phase N")
    parser.add_argument("--item", dest="item_slugs", action="append", default=[], metavar="SLUG",
                        help="run the item phase for this scene only, rewriting its record, an accepted scene's too "
                             "and with --resume too; repeatable")
    parser.add_argument("--reason", dest="redo_reason", default="", metavar="TEXT",
                        help="with --item: what to change; the scene's accepted spec is repaired with this as the "
                             "finding, instead of being designed again from nothing")


def build_parser() -> argparse.ArgumentParser:
    """Every command line this playbook accepts, in one place."""

    parser = argparse.ArgumentParser(prog="mvs", add_help=True,
                                     description=f"{config.PLAYBOOK_NAME}: a LangGraph chain pipeline")
    parser.add_argument("-v", "--verbose", dest="is_verbose", action="store_true")
    subparsers = parser.add_subparsers(dest="command")

    run = subparsers.add_parser("run", parents=[COMMON],
                                help="make a video or an image: outline, script, timing, scenes, assembly")
    _add_target(run)
    _add_phase_selection(run)
    run.add_argument("--dry-run", dest="is_dry_run", action="store_true",
                     help="render what each call would be sent, and call no model")
    run.add_argument("--max-attempts", dest="max_attempts", type=int, default=None,
                     help="how many tries a piece of work gets before it is blocked (default 6); 1 means no retry: "
                          "the first refusal blocks it, and a resume tries it again with the program as it is then. "
                          "A resume that gives it changes the run's number")
    run.add_argument("--resume", dest="is_resuming", action="store_true",
                     help="continue the newest run of this output folder instead of starting a new one")
    run.add_argument("--voice-check", dest="is_voice_check_on", action=argparse.BooleanOptionalAction, default=None,
                     help="after each spoken line, have the transcription server (providers.transcription.url) write it "
                          "down and compare its words with the script line, and speak again a line whose words were "
                          "skipped, repeated or garbled; a server that does not answer is said in one line and the run "
                          "goes on. Left out, the setting narration.voiceLineCheck.isOn decides (on in the code's "
                          "defaults); --no-voice-check switches it off for this run")

    subparsers.add_parser("models", parents=[COMMON], help="what each role resolved to")
    subparsers.add_parser("probe", parents=[COMMON], help="are the configured model hosts reachable")
    fetch = subparsers.add_parser("fetch-assets", parents=[COMMON],
                                  help="download the voices, the speech and image models and the font once, so runs "
                                       "work offline")
    fetch.add_argument("--image-models", default=None,
                       help="the image models of image-models.json to download, by name and comma-separated "
                            "(`iris,klein`), or `none`; every one this machine may use when left out")
    subparsers.add_parser("export-schemas", parents=[COMMON],
                          help="write the JSON Schema of every model answer into schemas/")
    reset = subparsers.add_parser("reset-to", parents=[COMMON],
                                  help="remove every phase after N from a run folder: its files and its progress")
    reset_command.add_reset_arguments(reset)
    answer = subparsers.add_parser("answer", parents=[COMMON],
                                   help="hand a run on the harness host the answer to the request it waits on")
    answer_command.add_answer_arguments(answer)
    render_scene = subparsers.add_parser("render-scene", parents=[COMMON],
                                         help="render one scene again from its spec on disk (items/SLUG.json) and run "
                                              "the code checks, with no model call; the scene's last render is kept "
                                              "under 05_scenes/_edits/, and `run --phase 6` joins the video again")
    render_scene_command.add_render_scene_arguments(render_scene)
    new_request = subparsers.add_parser("new-request", parents=[COMMON],
                                        help="write a request folder to fill: request.md with a section per worker, "
                                             "and resources/ for pictures; `run --request FOLDER` makes the video")
    request_command.add_new_request_arguments(new_request)
    draw = subparsers.add_parser("draw", parents=[COMMON],
                                 help="draw a video's list of pictures on the model server, each from its words, its "
                                      "look and a real photo of its person, and print each one's seconds; starts the "
                                      "model server when nobody answers")
    draw_command.add_draw_arguments(draw)
    make_music = subparsers.add_parser("make-music", parents=[COMMON],
                                       help="make a new music track that follows a story's feeling on the model server, even in "
                                            "loudness and with no silent stretch, and put it into the sound library with its "
                                            "licence and credit, under the name a project's `music` takes")
    make_music_command.add_make_music_arguments(make_music)
    check_tall = subparsers.add_parser("check-tall", parents=[COMMON],
                                       help="say whether each video or picture is a 9:16 screen whose picture fills "
                                            "its height, read from its pixels; exit 1 when one is not")
    tall_check_command.add_tall_check_arguments(check_tall)
    check_story = subparsers.add_parser("check-story", parents=[COMMON],
                                        help="read a script's or a Studio project's words as their viewer hears them: "
                                             "which sentences nothing leads to, a flat welcome, no one to follow, a "
                                             "scene of numbers; exit 1 when a fault is major")
    story_check_command.add_story_check_arguments(check_story)
    check_script = subparsers.add_parser("check-script", parents=[COMMON],
                                         help="count what a program can see in a who-is script: a missing thread, turn, "
                                              "open end, source or link, a sentence over 15 words, two in a row that open "
                                              "on a time, too many words; exit 1 when there is a fault")
    script_check_command.add_script_check_arguments(check_script)
    check_research = subparsers.add_parser("check-research", parents=[COMMON],
                                           help="say what a finished research is missing: an event with no full source "
                                                "address or no media, a file with no row in the index, no description "
                                                "or no transcript; exit 1 when something is")
    research_check_command.add_research_check_arguments(check_research)
    check_pictures = subparsers.add_parser("check-pictures", parents=[COMMON],
                                           help="check one scene of a built video: a model that reads pictures says "
                                                "what is on screen as each sentence ends, a second model judges "
                                                "whether it belongs to that sentence; exit 1 when a fault is major")
    picture_check_command.add_picture_check_arguments(check_pictures)
    step = subparsers.add_parser("step", parents=[COMMON],
                                 help="make one video with you step by step: the content, the plan, the direction, "
                                      "each scene, the finish; each drafted, changed as you say and approved before "
                                      "the next")
    step_command.add_step_arguments(step)
    skill_setup = subparsers.add_parser("setup-skill-mode", parents=[COMMON],
                                        help="choose a setup for skill mode (the voice, the picture model and the "
                                             "presenter model), see each one's download size and the free disk, and "
                                             "fetch what it needs")
    skill_mode_setup_command.add_skill_mode_setup_arguments(skill_setup)
    build = subparsers.add_parser("build", parents=[_build_common_parser(build_command.BUILD_PROFILE)],
                                  help="make the video of a Media Vibe Studio project with no worker: the owner chose "
                                       "every scene, so the voice is spoken, the scenes are rendered from their specs "
                                       "and the clips, the voice and the avatars are joined; no model is called")
    build_command.add_build_arguments(build)
    serve_models = subparsers.add_parser("serve-models", parents=[COMMON],
                                         help="serve this machine's models to the program in a container: the known "
                                              "providers' REST endpoints (`/v1/models`, `/v1/audio/speech`), put as a "
                                              "URL in the container's settings (`providers.speech.url`)")
    serve_models_command.add_serve_models_arguments(serve_models)
    model_server_setup = subparsers.add_parser("setup-model-server", parents=[COMMON],
                                               help="choose the models `serve-models` has on this machine (the image "
                                                    "models and BEN3's background removal): see what each does, its "
                                                    "download size and whether it is installed, and install the ones "
                                                    "you name")
    model_server_setup_command.add_model_server_setup_arguments(model_server_setup)
    serve_higgs = subparsers.add_parser("serve-higgs", parents=[COMMON],
                                        help="serve the Higgs TTS 3 Arabic voice on port 8794, in the Higgs "
                                             "environment's Python; `serve-models` asks it for the voice "
                                             "`higgs:arabic-thaddeus`")
    serve_higgs_command.add_serve_higgs_arguments(serve_higgs)
    serve_nano = subparsers.add_parser("serve-nano", parents=[COMMON],
                                       help="serve the MOSS-TTS Nano voice that copies the owner's voice on port 8793, "
                                            "in the Nano environment's Python; `serve-models` asks it for the voice "
                                            "`owner-nano`")
    serve_nano_command.add_serve_nano_arguments(serve_nano)
    voice_from_recording = subparsers.add_parser("voice-from-recording", parents=[COMMON],
                                                 help="save the cleanest part of a long recording of one voice as a voice "
                                                      "the voice server can copy (`clone:NAME`): the speech is found, "
                                                      "joined to about 10 seconds and brought to one loudness")
    voice_sample_command.add_voice_from_recording_arguments(voice_from_recording)
    import_recording = subparsers.add_parser("import-recording", parents=[COMMON],
                                             help="take in the owner's own game recording (picture, game sound and voice "
                                                  "track): cut all three where the game ends and the desktop shows, write "
                                                  "down the words of the voice with their times, and keep the four files "
                                                  "in a Studio project's media folder")
    recording_import_command.add_import_recording_arguments(import_recording)
    workflow = subparsers.add_parser("workflow", parents=[COMMON],
                                     help="print the workflow a video in a concept, style and taste is made by: the "
                                          "step packet's base steps changed by each level, each step with its "
                                          "settings and the text it is given")
    workflow_command.add_workflow_arguments(workflow)
    music_video = subparsers.add_parser("music-video", parents=[COMMON],
                                        help="the tools that build a music video, one at a time (beats, split-voice, sing, "
                                             "mouth, mask, shot, plan, render), and `make`, the whole path from a song and "
                                             "the singer's clips to the tall clip under the song")
    music_video_command.add_music_video_arguments(music_video)

    return parser


def _configure_logging(is_verbose: bool) -> logging.Logger:
    """The one place the level, the format and the stream are set, and the playbook's own logger."""

    logging.basicConfig(level=logging.DEBUG if is_verbose else logging.INFO,
                        format="%(message)s", stream=sys.stdout)
    # huggingface_hub's HTTP library logs every request it sends at INFO; a size lookup is not news to the reader
    logging.getLogger("httpx2").setLevel(logging.WARNING)

    return logging.getLogger(config.PLAYBOOK_NAME)


def main(argv: list[str] | None = None) -> int:
    """Parse one command line and dispatch it. What this returns is the process exit code."""

    # A Windows console hands the program cp1252, which has no mark such as ❌ that a workflow or report prints
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    # A shell without Homebrew's folder on its search path (an agent's background shell) still finds ffmpeg
    ffmpeg_path_utils.add_ffmpeg_folder_to_search_path()
    parser = build_parser()
    words = list(sys.argv[1:] if argv is None else argv)
    if words and words[0] in RUN_SHORTHAND_FLAGS:
        # `mvs --topic ...` is `mvs run --topic ...`, with exactly run's flags
        words = ["run", *words]
    args = parser.parse_args(words)
    if not args.command:
        parser.print_help()

        return 0

    args.logger = _configure_logging(getattr(args, "is_verbose", False))
    # Before any handler, so every phase, every child process and every line printed reads the same settings. A name
    # with no file ends here rather than part-way through a run on the settings the profile was meant to replace.
    name = getattr(args, "profile_name", "")
    if name:
        try:
            changed = config.load_profile(name)
        except (FileNotFoundError, ValueError) as exc:
            args.logger.error(str(exc))

            return 2
        os.environ[config.PROFILE_ENV_VAR] = name
        args.logger.info(f"profile {name}: {', '.join(changed)}")
    try:
        return HANDLERS[args.command](args)
    except KeyboardInterrupt:
        args.logger.warning("\ninterrupted")

        return 130
