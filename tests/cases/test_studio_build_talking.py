"""`mvs build --talking`: the studio's Full video. Each scene that shows an avatar gets its face speaking the narration
(FlashHead-Lite, faked here by a red square as long as the narration), a scene whose avatar is none gets no face, and a
face that cannot be made (the other machine does not answer) stops the build with the reason, with no video and never a
still photo in its place. The projects are made with the studio's own `project_store`."""

import json
import logging
import subprocess
import sys
import tempfile
from pathlib import Path

import soundfile

from support import harness
from support import kokoro_voice

import cli
import config
from cli import build_command
from models import output_contract
from models.image_model_spec import MachineStateSnapshot
from services import image_generation_service
from services import machine_host_service
from services import presenter_service
from services import run_input_service
from services import studio_project_service

STUDIO_SERVER_DIR = Path(__file__).resolve().parents[2] / "studio" / "server"
sys.path.insert(0, str(STUDIO_SERVER_DIR))
import project_store  # noqa: E402  the studio's own project file writer

PROFILE_FILE = config.build_profile_path("studio-full")
FREE_MEMORY = MachineStateSnapshot(is_language_model_loaded=False, unused_memory_gb=20.0,
                                   installed_model_names=frozenset())
TALKING_CLIP_RGB = "red"
GPU_BOX = config.ImageHostSettings(ssh="gpu-box",                      # a made-up machine that makes the face
                                   name="GPU box",
                                   repo="~/media-vibe-studio",
                                   python="~/media-vibe-studio/.venv/bin/python")


def _make_project(first_avatar: dict,
                  second_avatar: dict) -> tuple[dict, Path]:
    """A project the studio made: a chapter card and a pie scene, both with words and each with its own avatar."""

    projects_dir = Path(tempfile.mkdtemp())
    project = project_store.create_project(projects_dir, "Traffic report", "short", "admin")
    project["scenes"][0]["animations"] = [{"words": "Welcome to the traffic report.", "mood": "warm",
                                      "events": [{"action": "show", "targets": []}]}]
    project["scenes"][0]["avatar"] = first_avatar
    project["scenes"].append({"id": "scene-2", "title": "Traffic sources", "template": "pie",
                              "data": {"donut": True, "centre": {"value": "48,000", "caption": "visits a month"},
                                       "slices": [{"id": "search", "label": "Search", "value": 52},
                                                  {"id": "social", "label": "Social", "value": 21},
                                                  {"id": "direct", "label": "Direct", "value": 27}]},
                              "animations": [{"words": "Search brings more than half of the visits.", "mood": "happy",
                                         "events": [{"action": "highlight", "targets": ["search"]}]}],
                              "avatar": second_avatar})
    project_store.save_project(projects_dir, project["folder"], project, "admin")

    return project, projects_dir / project["folder"] / project_store.PROJECT_FILE


def _make_red_clip(face_path: Path,
                   audio_path: Path,
                   output_path: Path) -> None:
    """Plays FlashHead: a red square as long as the narration."""

    samples, rate = soundfile.read(audio_path)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c={TALKING_CLIP_RGB}:s=512x512:r=25",
                    "-t", f"{len(samples) / rate:.3f}", "-pix_fmt", "yuv420p", str(output_path)], check=True)


def _build(project_file: Path,
           output_file: Path,
           argument_list: list[str]) -> tuple[int, list[str]]:
    """The command line run as the studio runs it; gives the exit code and the lines printed."""

    args = cli.build_parser().parse_args(["build", "--project", str(project_file), "--output", str(output_file),
                                          *argument_list])
    lines: list[str] = []

    class _Catcher(logging.Handler):
        def emit(self, record: logging.LogRecord) -> None:
            lines.append(record.getMessage())

    args.logger = logging.getLogger("build-talking-test")
    args.logger.setLevel(logging.INFO)
    args.logger.propagate = False
    catcher = _Catcher()
    args.logger.addHandler(catcher)
    try:
        with kokoro_voice.speak_english_with_kokoro():
            exit_code = build_command.cmd_build(args)
    finally:
        args.logger.removeHandler(catcher)

    return exit_code, lines


def _read_pixel(video: Path,
                second: float,
                left: int,
                top: int) -> tuple[int, int, int]:
    """The colour of one pixel of the video's frame at `second`."""

    shown = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{second}", "-i", str(video), "-frames:v", "1", "-vf",
                            f"crop=1:1:{left}:{top},format=rgb24", "-f", "rawvideo", "-"], capture_output=True)

    return shown.stdout[0], shown.stdout[1], shown.stdout[2]


def _is_red(pixel: tuple[int, int, int]) -> bool:
    return pixel[0] > 200 and pixel[1] < 60 and pixel[2] < 60


def test_a_talking_build_writes_the_final_stage_and_requires_the_face():
    first = {"shape": "circle", "corner": "top-right", "size": "small"}
    project, _ = _make_project(first, {"shape": "none"})
    for is_talking, stage in ((False, "draft"), (True, "final")):
        output_file = Path(tempfile.mkdtemp()) / "video.mp4"
        studio_project_service.write_run_folder(project, output_file, "studio-full", is_talking)
        run_input = run_input_service.read_run_input(output_file.with_suffix(""))
        harness.check(f"talking {is_talking}: the presenter stage is {stage} and the face is "
                      f"{'required' if is_talking else 'not required'}",
                      run_input["presenterStage"] == stage and run_input["isPresenterRequired"] is is_talking,
                      str(run_input))
    args = cli.build_parser().parse_args(["build", "--project", "p.json", "--talking"])
    harness.check("--talking is read by the build command", args.is_talking is True)
    harness.check("without --talking the build makes the still photo", cli.build_parser().parse_args(
        ["build", "--project", "p.json"]).is_talking is False)


def test_the_studio_full_profile_names_no_machine_and_never_frees_a_model_on_one():
    settings = config.read_settings_file(PROFILE_FILE)
    harness.check("the shared profile names no machine: each computer puts its own in playbook.studio-full.local.json",
                  settings["presenter"]["hosts"] == [] and settings["image"]["hosts"] == [], str(settings))
    previous_url, config.settings.lmstudio_base_url = config.settings.lmstudio_base_url, "http://192.0.2.22:1234/v1"
    try:
        harness.check("the picture machine's language model is not this build's, so no --free-gpu is sent there",
                      machine_host_service.does_program_use_host_models(GPU_BOX) is False)
    finally:
        config.settings.lmstudio_base_url = previous_url


def test_a_talking_build_makes_the_face_speak_where_the_project_chose_and_leaves_none_where_it_said_none():
    first = {"shape": "circle", "corner": "bottom-left", "size": "small"}
    project, project_file = _make_project(first, {"shape": "none"})
    output_file = Path(tempfile.mkdtemp()) / "talking.mp4"
    made_list: list[Path] = []

    def maker(face_path: Path,
              audio_path: Path,
              output_path: Path) -> None:
        made_list.append(output_path)
        _make_red_clip(face_path, audio_path, output_path)

    previous_maker = presenter_service.set_clip_maker(maker)
    previous_reader = image_generation_service.read_machine_state
    image_generation_service.read_machine_state = lambda: FREE_MEMORY
    previous_hosts, config.settings.image.hosts = config.settings.image.hosts, []     # no other machine is asked here
    previous_nvidia, config.settings.presenter.hosts = config.settings.presenter.hosts, []
    try:
        exit_code, lines = _build(project_file, output_file, ["--talking"])
    finally:
        presenter_service.set_clip_maker(previous_maker)
        image_generation_service.read_machine_state = previous_reader
        config.settings.image.hosts, config.settings.presenter.hosts = previous_hosts, previous_nvidia
    harness.check("exit 0", exit_code == 0 and output_file.is_file(), "\n".join(lines))
    harness.check("one talking clip was made, for the scene whose avatar is not none", len(made_list) == 1, str(made_list))
    root = output_file.with_suffix("")
    looks = run_input_service.read_run_input(root)["studioAvatars"]
    slug_list = list(looks)
    left, top, side = looks[slug_list[0]]["place"]
    centre = (left + side // 2, top + side // 2)
    harness.check("scene 1 shows the talking clip in the corner the project chose",
                  _is_red(_read_pixel(output_file, 1.5, *centre)), str(_read_pixel(output_file, 1.5, *centre)))
    report = json.loads((root / output_contract.SUMMARY_FILE).read_text(encoding="utf-8"))
    scene_two_start = report["scenes"][1]["start"]
    harness.check("the report says the video is whole and holds the final stage",
                  report["notWhole"] == [] and report["presenterStage"] == "final", str(report)[:400])
    harness.check("scene 2, whose avatar is none, shows no face where scene 1's face stood",
                  not _is_red(_read_pixel(output_file, scene_two_start + 1.0, *centre)),
                  str(_read_pixel(output_file, scene_two_start + 1.0, *centre)))


def test_a_face_that_cannot_be_made_stops_the_build_and_says_why_with_no_still_photo_defect():
    # Defect: the studio's video was made with a still photo of the face where the face should talk, and a face that
    # could not be made was left out with only a warning, so the video looked finished. Fix: a build that asks for the
    # talking face ends with no video when the other machine gives no clip, and its last lines name the machine and its
    # reason.
    project, project_file = _make_project({"shape": "circle", "corner": "top-right", "size": "small"}, {"shape": "none"})
    output_file = Path(tempfile.mkdtemp()) / "unreached.mp4"
    sent_list: list[list[str]] = []

    def unreachable(arguments: list[str],
                    timeout_s: int) -> subprocess.CompletedProcess:
        sent_list.append(arguments)

        return subprocess.CompletedProcess(arguments, 255, "", "ssh: connect to host gpu-box port 22: Operation timed out")

    previous_hosts, config.settings.image.hosts = config.settings.image.hosts, [GPU_BOX]
    previous_nvidia, config.settings.presenter.hosts = config.settings.presenter.hosts, []
    previous_runner = machine_host_service.set_command_runner(unreachable)
    previous_maker = presenter_service.set_clip_maker(_make_red_clip)
    previous_reader = image_generation_service.read_machine_state
    image_generation_service.read_machine_state = lambda: MachineStateSnapshot(
        is_language_model_loaded=True, unused_memory_gb=1.0, installed_model_names=frozenset())   # this Mac cannot
    presenter_service.clear_unreached_hosts()
    try:
        exit_code, lines = _build(project_file, output_file, ["--talking"])
    finally:
        presenter_service.clear_unreached_hosts()
        machine_host_service.set_command_runner(previous_runner)
        presenter_service.set_clip_maker(previous_maker)
        image_generation_service.read_machine_state = previous_reader
        config.settings.image.hosts, config.settings.presenter.hosts = previous_hosts, previous_nvidia
    text = "\n".join(lines)
    harness.check("the build fails with exit 1", exit_code == 1, text)
    harness.check("no video was written, not even one with a still photo", not output_file.exists(), text)
    harness.check("the line names the other machine and what happened to it",
                  any("presenter's face was not made" in line and "gpu-box" in line and "Operation timed out" in line
                      for line in lines), text)
    harness.check("the other machine was asked", bool(sent_list) and sent_list[0][0] in ("ssh", "scp"), str(sent_list[:1]))
