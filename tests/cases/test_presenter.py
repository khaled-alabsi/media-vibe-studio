"""The talking presenter `--presenter` adds: a face that speaks each scene's narration in a corner of the screen. The
face model (FlashHead-Lite) is faked: no test loads it. The owner asked for it after the POC's clips: "I like it.
Integrate it in the program"."""

import argparse
import contextlib
import importlib.util
import io
import json
import logging
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import cv2
import numpy as np
import soundfile
from PIL import Image

from support import fixtures as fx
from support import harness

import cli
import config
from agent_client.attempt_budget import AttemptBudget
from cli import presenter_clip_command
from cli import run_command
from graph import graph_state
from graph.nodes import finalize_run_node
from graph.nodes import narrate_node
from models import output_contract
from models.assembly_settings import AssemblySettings
from models.image_model_spec import MachineStateSnapshot
from models.run_context import RunContext
from models.run_identity import RunIdentity
from prompts import outline_messages
from schemas import direction_record
from schemas import outline_record
from services import image_generation_service
from services import machine_host_service
from services import media_probe_service
from services import presenter_place_service
from services import presenter_service
from services import run_input_service
from services import tts_service
from services import video_assembly_service
from services.ignore_list_service import IgnoreList
from services.run_store_service import RunStore

RED = "0xFF0000"


def _parse(*words: str) -> argparse.Namespace:
    args = cli.build_parser().parse_args(["run", *words])
    args.logger = logging.getLogger("presenter")

    return args


def _make_clip(path: Path,
               seconds: float,
               colour: str,
               size: str) -> None:
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c={colour}:s={size}:r=30:d={seconds}",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", str(path)], check=True)


def _make_red_face(face_path: Path,
                   audio_path: Path,
                   output_path: Path) -> None:
    """Plays FlashHead: a red square as long as the narration."""

    samples, rate = soundfile.read(audio_path)
    _make_clip(output_path, len(samples) / rate, RED, "64x64")


def test_presenter_is_stored_by_a_new_run_and_refused_by_name_when_it_cannot_be():
    root = Path(tempfile.mkdtemp())
    args = _parse("--topic", "how a queue works", "--output", str(root / "a.mp4"), "--presenter", "young-woman")
    run_input, _reason = run_command._resolve_run_input(run_command.resolve_paths(args), args)
    harness.check("a library face is stored by its name", run_input["presenter"] == "young-woman", str(run_input))
    args = _parse("--topic", "how a queue works", "--output", str(root / "b.mp4"), "--presenter", "none")
    run_input, _reason = run_command._resolve_run_input(run_command.resolve_paths(args), args)
    harness.check("--presenter none stores none", run_input["presenter"] == "", str(run_input))
    for words, expected in ((("--presenter", "nobody"), "names no face"),
                            (("--presenter", "man", "--kind", "silent"), "for a narrated video")):
        args = _parse("--topic", "a queue", "--output", str(root / f"{words[1]}.mp4"), *words)
        try:
            run_command._resolve_run_input(run_command.resolve_paths(args), args)
        except run_command.BadTarget as refusal:
            harness.check(f"{' '.join(words)} is refused by name", expected in str(refusal), str(refusal))
        else:
            harness.check(f"{' '.join(words)} is refused by name", False, "no refusal")


def test_a_resume_adds_a_presenter_to_a_run_that_had_none():
    root = Path(tempfile.mkdtemp())
    args = _parse("--topic", "how a queue works", "--output", str(root / "a.mp4"), "--presenter", "none")
    paths = run_command.resolve_paths(args)
    run_command._resolve_run_input(paths, args)
    args = _parse("--output", str(root / "a.mp4"), "--resume", "--presenter", "man")
    run_input, _reason = run_command._resolve_run_input(paths, args)
    harness.check("the resume's presenter is stored in the run",
                  run_input["presenter"] == "man" and run_input_service.read_run_input(paths.output_root)["presenter"]
                  == "man", str(run_input))


def test_a_resume_changes_the_shape_of_a_run_whose_pictures_are_not_planned_yet_defect():
    # Defect: a long video made wide had to be made again from its plan up to become tall, since a resume could not
    # change the shape. Fix: `--format` on a resume changes it while no picture is planned; with a direction on disk it
    # is refused by name, pointing at `reset-to 3`.
    root = Path(tempfile.mkdtemp())
    args = _parse("--topic", "how a queue works", "--output", str(root / "a.mp4"), "--format", "landscape")
    paths = run_command.resolve_paths(args)
    run_command._resolve_run_input(paths, args)
    harness.check("a run made with --format landscape is wide",
                  run_input_service.read_run_input(paths.output_root)["videoFormat"] == "landscape")
    args = _parse("--output", str(root / "a.mp4"), "--resume", "--format", "shorts")
    run_input, _reason = run_command._resolve_run_input(paths, args)
    harness.check("the resume's shape is stored", run_input["videoFormat"] == "shorts"
                  and run_input_service.read_run_input(paths.output_root)["videoFormat"] == "shorts", str(run_input))
    (paths.output_root / "04_direction.json").write_text("{}", encoding="utf-8")
    args = _parse("--output", str(root / "a.mp4"), "--resume", "--format", "landscape")
    try:
        run_command._resolve_run_input(paths, args)
    except run_command.BadTarget as refusal:
        harness.check("with the pictures planned, it names reset-to 3", "reset-to 3" in str(refusal), str(refusal))
    else:
        harness.check("with the pictures planned, it names reset-to 3", False, "no refusal")
    args = _parse("--output", str(root / "a.mp4"), "--resume")
    run_input, _reason = run_command._resolve_run_input(paths, args)
    harness.check("a resume with no --format keeps the shape", run_input["videoFormat"] == "shorts", str(run_input))


def test_a_later_line_on_a_run_keeps_the_profile_the_run_was_started_with_defect():
    # Defect: a skill-mode run started with `--profile harness-own-machines-kokoro` was given an `--item` line with no
    # profile; it ran on the plain settings and sent its pictures to the MacBook's model, a machine the owner had said
    # to leave alone. Fix: a run records its profile, and a line on the folder that names none reads it.
    root = Path(tempfile.mkdtemp())
    saved_settings, saved_name = config.settings, config.PROFILE_NAME
    try:
        args = _parse("--topic", "how a queue works", "--output", str(root / "a.mp4"), "--profile", "harness")
        paths = run_command.resolve_paths(args)
        run_command._resolve_run_input(paths, args)
        harness.check("a new run records its profile",
                      run_input_service.read_run_input(paths.output_root)["profile"] == "harness")
        config.settings, config.PROFILE_NAME = saved_settings, saved_name
        args = _parse("--output", str(root / "a.mp4"), "--item", "s01-a")
        run_command._resolve_run_input(paths, args)
        harness.check("a later line with no profile runs on the run's own", config.PROFILE_NAME == "harness"
                      and config.settings.models["default"].spec.startswith("harness"),
                      f"{config.PROFILE_NAME} {config.settings.models['default'].spec}")
    finally:
        config.settings, config.PROFILE_NAME = saved_settings, saved_name
        os.environ.pop(config.PROFILE_ENV_VAR, None)


def test_only_the_build_command_defaults_to_the_studio_build_profile_defect():
    # Defect: `mvs build` names the profile `studio-build` as its own default, set through the arguments every command
    # shares, so every command (a `run` line too) read `studio-build` as its profile when it named none: a later line on
    # a run was given that profile instead of the run's own, and a plain `run` spoke English with the build's voice.
    # Fix: the build command has a parent parser of its own.
    parser = cli.build_parser()
    saved = os.environ.pop(config.PROFILE_ENV_VAR, None)
    try:
        run_profile = parser.parse_args(["run", "--topic", "x", "--output", "a.mp4"]).profile_name
        models_profile = parser.parse_args(["models"]).profile_name
        build_profile = parser.parse_args(["build", "--project", "p.json"]).profile_name
    finally:
        if saved is not None:
            os.environ[config.PROFILE_ENV_VAR] = saved
    harness.check("a run line with no --profile names none", run_profile == "", repr(run_profile))
    harness.check("another command with no --profile names none", models_profile == "", repr(models_profile))
    harness.check("the build command names the studio-build profile", build_profile == "studio-build",
                  repr(build_profile))


def test_a_new_video_is_tall_with_the_presenter_unless_its_line_says_otherwise():
    # The owner asked that every video be tall with the presenter `young-woman` by default, from the CLI and the skill
    # alike, so no run has to remember a flag; a wide video or no presenter is the flag a run gives. The defaults are
    # the shipped playbook.default.json's, read as every run reads them.
    root = Path(tempfile.mkdtemp())
    case_list = ((("--output", str(root / "plain.mp4")), ("shorts", "young-woman")),
                 (("--output", str(root / "wide.mp4"), "--format", "landscape"), ("landscape", "young-woman")),
                 (("--output", str(root / "none.mp4"), "--presenter", "none"), ("shorts", "")),
                 (("--output", str(root / "empty.mp4"), "--presenter", ""), ("shorts", "")),
                 (("--output", str(root / "man.mp4"), "--presenter", "man"), ("shorts", "man")),
                 (("--output", str(root / "silent.mp4"), "--kind", "silent"), ("shorts", "")),
                 (("--output", str(root / "animation.mp4"), "--kind", "animation"), ("shorts", "")),
                 (("--output", str(root / "picture.png")), ("landscape", "")))
    for words, expected in case_list:
        args = _parse("--topic", "how a queue works", *words)
        run_input, _reason = run_command._resolve_run_input(run_command.resolve_paths(args), args)
        label = " ".join(words[2:]) or Path(words[1]).name
        harness.check(f"{label}: stores {expected}", (run_input["videoFormat"], run_input["presenter"]) == expected,
                      str(run_input))

    # a resume keeps what its run recorded, never the default; `--presenter none` on a resume takes her out
    paths = run_command.resolve_paths(_parse("--output", str(root / "none.mp4")))
    run_input, _reason = run_command._resolve_run_input(paths, _parse("--output", str(root / "none.mp4"), "--resume"))
    harness.check("a resume of a run with no presenter keeps none", run_input["presenter"] == "", str(run_input))
    paths = run_command.resolve_paths(_parse("--output", str(root / "plain.mp4")))
    args = _parse("--output", str(root / "plain.mp4"), "--resume", "--presenter", "none")
    run_input, _reason = run_command._resolve_run_input(paths, args)
    harness.check("a resume with --presenter none takes her out",
                  run_input_service.read_run_input(paths.output_root)["presenter"] == "", str(run_input))


def test_a_scene_clip_is_made_once_and_kept_by_its_face_and_voice():
    root = Path(tempfile.mkdtemp())
    audio = root / "03_audio" / "s02-b" / "scene.wav"
    audio.parent.mkdir(parents=True)
    soundfile.write(audio, np.zeros(24000, dtype=np.float32), 24000)
    face = presenter_service.find_face("man")
    made = []

    def maker(face_path, audio_path, output_path):
        made.append(output_path)
        _make_red_face(face_path, audio_path, output_path)

    free = MachineStateSnapshot(is_language_model_loaded=False, unused_memory_gb=20.0, installed_model_names=frozenset())
    previous_maker = presenter_service.set_clip_maker(maker)
    previous_reader = image_generation_service.read_machine_state
    image_generation_service.read_machine_state = lambda: free
    previous_hosts, config.settings.image.hosts = config.settings.image.hosts, []   # no other machine is asked here
    previous_nvidia_hosts, config.settings.presenter.hosts = config.settings.presenter.hosts, []
    try:
        first = presenter_service.build_scene_clip(face, audio, root / "presenter")
        second = presenter_service.build_scene_clip(face, audio, root / "presenter")
        image_generation_service.read_machine_state = lambda: MachineStateSnapshot(
            is_language_model_loaded=False, unused_memory_gb=2.0, installed_model_names=frozenset())
        other_face = presenter_service.find_face("young-woman")
        try:
            presenter_service.build_scene_clip(other_face, audio, root / "presenter")
            short_memory = ""
        except presenter_service.PresenterNotMade as refused:
            short_memory = str(refused)
    finally:
        presenter_service.set_clip_maker(previous_maker)
        image_generation_service.read_machine_state = previous_reader
        config.settings.image.hosts = previous_hosts
        config.settings.presenter.hosts = previous_nvidia_hosts
    harness.check("the clip is made once and served again", first == second and len(made) == 1, str(made))
    harness.check("a new face with too little memory free is not made, and says why", "GB of memory" in short_memory,
                  short_memory)


def test_a_machine_with_no_vm_stat_or_pgrep_leaves_the_clip_to_a_host_instead_of_crashing_defect():
    # Defect: on the Windows laptop the presenter step stopped the run with `FileNotFoundError: vm_stat` while it asked
    # how much memory was free, so no other machine was ever asked for the clip. Fix: a machine that has neither `vm_stat`
    # nor `pgrep` reads as having no memory to take, and the clip goes to the hosts.
    root = Path(tempfile.mkdtemp())
    audio = root / "scene.wav"
    soundfile.write(audio, np.zeros(2400, dtype=np.float32), 24000)
    previous_path, os.environ["PATH"] = os.environ["PATH"], ""        # no program is found by its name
    previous_lms, image_generation_service.LMS_PATH = image_generation_service.LMS_PATH, root / "no-lms"
    try:
        presenter_service.make_clip_here(presenter_service.find_face("man"), audio, root / "clip.mp4")
        refusal = ""
    except presenter_service.PresenterNotMade as refused:
        refusal = str(refused)
    except FileNotFoundError as crashed:
        refusal = f"crashed: {crashed}"
    finally:
        os.environ["PATH"], image_generation_service.LMS_PATH = previous_path, previous_lms
    harness.check("the clip is refused here by name, not a crash", refusal.startswith("only 0.0 GB of memory"), refusal)


def test_the_presenter_stands_in_its_corner_only_while_its_scene_plays():
    root = Path(tempfile.mkdtemp())
    scenes = []
    for index, seconds in enumerate((1.0, 1.5), start=1):
        slug = f"s0{index}-a"
        _make_clip(root / f"{slug}.mp4", seconds, "black", "640x360")
        audio_dir = root / "03_audio" / slug
        audio_dir.mkdir(parents=True)
        soundfile.write(audio_dir / "scene.wav", np.zeros(int(24000 * seconds), dtype=np.float32), 24000)
        scenes.append({"slug": slug, "duration": seconds, "sampleRate": 24000, "audio": f"03_audio/{slug}/scene.wav",
                       "animations": [{"index": 1, "start": 0.0, "end": seconds - 0.2, "text": f"Scene {index}."}]})
    _make_red_face(Path(), root / "03_audio" / "s02-a" / "scene.wav", root / "face.mp4")
    clips = [{"slug": scene["slug"], "path": str(root / f"{scene['slug']}.mp4")} for scene in scenes]
    saved = config.settings.video
    config.settings.video = saved.model_copy(update={"width": 640, "height": 360})
    try:
        video_assembly_service.assemble_video(clips, {"language": "en", "scenes": scenes}, root, root / "out.mp4",
                                              AssemblySettings(is_burning_captions=False,
                                                               presenter_clips={"s02-a": str(root / "face.mp4")}))
        x, y, side = presenter_place_service.find_presenter_place(video=config.settings.video, is_tall=False)
    finally:
        config.settings.video = saved
    facts = media_probe_service.probe_media(root / "out.mp4")
    harness.check("the video keeps its length", abs(facts["duration"] - 2.5) < 0.05, str(facts))
    frames = media_probe_service.extract_frames(root / "out.mp4", [0.5, 1.8], root / "frames", width=640)
    middle = (x + side // 2, y + side // 2)
    first, second = (Image.open(frame).convert("RGB").getpixel(middle) for frame in frames)
    harness.check("scene 1 has no presenter: its corner stays black", max(first) < 40, str(first))
    harness.check("scene 2 shows the presenter in the bottom-right corner",
                  second[0] > 200 and second[1] < 60 and x > 320 and y > 90, f"{second} at {middle}")
    # Defect: the presenter's photo stood in a grey box over the scene. Fix: a round frame; the square's corner shows
    # the scene through it
    corner = Image.open(frames[1]).convert("RGB").getpixel((x + 2, y + 2))
    harness.check("the presenter is round: the corner of her square shows the scene, not her picture",
                  max(corner) < 40, str(corner))


def test_the_presenter_is_a_small_round_face_at_the_top_right_in_a_tall_video():
    x, y, side = presenter_place_service.find_presenter_place(video=config.settings.video, is_tall=True)
    video = config.settings.video
    presenter = config.settings.presenter
    harness.check("at the right edge, its gap from the edge the setting names",
                  x + side == video.shorts_width - presenter.shorts_face_right_px, f"{x} {side}")
    harness.check("on the title's row, under the route strip and far above the captions",
                  y == presenter.shorts_face_top_px and y >= 150 and y + side < video.shorts_caption_top_px // 2,
                  f"{y} {side}")


def test_a_tall_video_opens_on_a_big_presenter_then_keeps_her_small_in_the_corner_defect():
    # Defect: a tall video's presenter was a 460 px square in every scene, and each scene was fitted into the top half
    # of the screen above her; the owner: "they need to be full screen". Fix: she stands big in the middle over the
    # opening title, and small in the corner of every later scene, under a third of the screen's width.
    video = config.settings.video
    x, y, side = presenter_place_service.find_presenter_place(video=video, is_tall=True)
    opening_x, opening_y, opening_side = presenter_place_service.find_presenter_place(video=video, is_tall=True,
                                                                                      is_opening=True)
    harness.check("small, a face at the top right of a later scene", side < video.shorts_width / 3, str(side))
    # the owner's accepted opening (demo 7): the face in a large round window at the top right, half the width, so the
    # title has the middle of the screen
    harness.check("large at the opening: half the width", opening_side == video.shorts_width // 2, str(opening_side))
    harness.check("the opening's presenter stands at the top right",
                  opening_x + opening_side > video.shorts_width - 60 and opening_y < 100, f"{opening_x} {opening_y}")
    harness.check("both stand above the captions' row",
                  y + side <= video.shorts_caption_top_px and opening_y + opening_side <= video.shorts_caption_top_px)
    harness.check("a tall title has her, a wide title and the hosts do not",
                  presenter_place_service.is_presenter_shown("title", is_tall=True)
                  and not presenter_place_service.is_presenter_shown("title", is_tall=False)
                  and not presenter_place_service.is_presenter_shown("hosts", is_tall=True))


class _FakePresenterHost:
    """Plays the MacBook: `mkdir` and `scp` keep files in its own home folder, and `make-presenter-clip` there writes
    the clip, or prints why not when it is busy. Keeps every command."""

    def __init__(self,
                 busy_reason: str = "") -> None:
        self.busy_reason = busy_reason
        self.home = Path(tempfile.mkdtemp())
        self.command_list: list[list[str]] = []

    def _find_local_path(self,
                         remote_path: str) -> Path:
        for prefix in ("~/", "$HOME/"):
            if remote_path.startswith(prefix):
                return self.home / remote_path[len(prefix):]

        return Path(remote_path)

    def __call__(self, arguments: list[str], timeout_s: int) -> subprocess.CompletedProcess:
        self.command_list.append(arguments)
        if arguments[0] == "scp" and arguments[-2].startswith(f"{PRESENTER_HOST.ssh}:"):
            shutil.copyfile(self._find_local_path(arguments[-2].split(":", 1)[1]), arguments[-1])
            return subprocess.CompletedProcess(arguments, 0, "", "")
        if arguments[0] == "scp":
            folder = self._find_local_path(arguments[-1].split(":", 1)[1])
            for name in arguments[1:-1]:
                if Path(name).is_file():
                    shutil.copyfile(name, folder / Path(name).name)
            return subprocess.CompletedProcess(arguments, 0, "", "")
        remote = arguments[-1]
        if remote.startswith("mkdir -p "):
            self._find_local_path(shlex.split(remote)[-1]).mkdir(parents=True, exist_ok=True)
            return subprocess.CompletedProcess(arguments, 0, "", "")
        if self.busy_reason:
            return subprocess.CompletedProcess(arguments, 3, f"not made: {self.busy_reason}\n", "")
        command = shlex.split(remote.split("&&", 1)[1])
        repo = self.home / "media-vibe-studio"
        repo.mkdir(parents=True, exist_ok=True)
        face, audio, output = (repo / command[command.index(flag) + 1] for flag in ("--face", "--audio", "--output"))
        if not (face.is_file() and audio.is_file()):
            return subprocess.CompletedProcess(arguments, 1, "the face or the narration was never copied here\n", "")
        output.write_bytes(b"a clip of the face speaking")

        return subprocess.CompletedProcess(arguments, 0, presenter_service.RESULT_PREFIX
                                           + json.dumps({"path": str(output.resolve())}) + "\n", "")

    def list_clip_commands(self) -> list[str]:
        return [arguments[-1] for arguments in self.command_list
                if arguments[0] == "ssh" and "make-presenter-clip" in arguments[-1]]


PRESENTER_HOST = config.ImageHostSettings(ssh="me@192.0.2.30",
                                          ssh_options=["-i", "~/.ssh/id_rsa"],
                                          repo="~/media-vibe-studio",
                                          python="~/media-vibe-studio/.venv/bin/python")
SHORT_MEMORY = MachineStateSnapshot(is_language_model_loaded=False,      # another program's work fills this Mac
                                    unused_memory_gb=2.0,
                                    installed_model_names=frozenset())


def _make_scene_clip_with_host(host,
                               hosts: list,
                               root: Path,
                               nvidia_hosts: list | None = None) -> tuple[Path | str, list]:
    """Build the young woman's clip of one scene with this machine short of memory, `hosts` as `image.hosts` and
    `nvidia_hosts` as `presenter.hosts`, the SSH calls going to `host` and the workers calling another machine's LM
    Studio. Gives me the clip (or the refusal's words) and what was made here."""

    audio = root / "03_audio" / "s02-b" / "scene.wav"
    audio.parent.mkdir(parents=True, exist_ok=True)
    soundfile.write(audio, np.zeros(24000, dtype=np.float32), 24000)
    made_here: list = []
    settings = config.settings
    previous_hosts, settings.image.hosts = settings.image.hosts, hosts
    previous_nvidia_hosts, settings.presenter.hosts = settings.presenter.hosts, nvidia_hosts or []
    previous_url, settings.lmstudio_base_url = settings.lmstudio_base_url, "http://192.0.2.27:1234/v1"
    previous_runner = machine_host_service.set_command_runner(host)
    previous_maker = presenter_service.set_clip_maker(lambda face, voice, output: made_here.append(output))
    previous_reader = image_generation_service.read_machine_state
    image_generation_service.read_machine_state = lambda: SHORT_MEMORY
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            result = presenter_service.build_scene_clip(presenter_service.find_face("young-woman"), audio,
                                                        root / "presenter")
    except presenter_service.PresenterNotMade as refused:
        result = str(refused)
    finally:
        settings.image.hosts, settings.lmstudio_base_url = previous_hosts, previous_url
        settings.presenter.hosts = previous_nvidia_hosts
        machine_host_service.set_command_runner(previous_runner)
        presenter_service.set_clip_maker(previous_maker)
        image_generation_service.read_machine_state = previous_reader

    return result, made_here


def test_a_clip_this_mac_cannot_make_is_made_on_a_host_and_kept_defect():
    # Defect: the long video was joined without the presenter its run asked for, because this Mac's GPU was taken,
    # while the MacBook could have made her clips. Fix: a clip this machine cannot make now is made on a machine of
    # `image.hosts` over SSH (`main.py make-presenter-clip` there) and copied back into the clip cache.
    host = _FakePresenterHost()
    root = Path(tempfile.mkdtemp())
    clip, made_here = _make_scene_clip_with_host(host, [PRESENTER_HOST], root)
    harness.check("the clip came back from the host", isinstance(clip, Path) and clip.is_file()
                  and clip.read_bytes() == b"a clip of the face speaking", str(clip))
    harness.check("nothing was made here", made_here == [], str(made_here))
    clip_commands = host.list_clip_commands()
    harness.check("the host made it from the copied face and narration, in a folder named like the clip",
                  len(clip_commands) == 1 and f"--face temp/presenter-clips/{clip.stem}/young-woman.png"
                  in clip_commands[0] and "--audio" in clip_commands[0], str(clip_commands))
    harness.check("the workers call another machine: the host's model is never unloaded for her",
                  "--free-gpu" not in clip_commands[0], clip_commands[0])
    again, _ = _make_scene_clip_with_host(host, [PRESENTER_HOST], root)
    harness.check("the same face and voice are served from the cache, the host not asked again",
                  again == clip and len(host.list_clip_commands()) == 1, str(host.command_list[-1]))


def test_a_clip_no_machine_can_make_names_every_machines_reason():
    busy = _FakePresenterHost(busy_reason="a run (`main.py run`) on this machine may be using its model (process 25766)")
    refused, made_here = _make_scene_clip_with_host(busy, [PRESENTER_HOST], Path(tempfile.mkdtemp()))
    harness.check("the refusal names this Mac's reason and the host's",
                  isinstance(refused, str) and "here: only 2.0 GB of memory is unused" in refused
                  and "me@192.0.2.30: not made: a run" in refused, str(refused))
    alone, _ = _make_scene_clip_with_host(busy, [], Path(tempfile.mkdtemp()))
    harness.check("with no host set, the refusal is this Mac's reason alone",
                  isinstance(alone, str) and alone.startswith("only 2.0 GB"), str(alone))


WINDOWS_HOST = config.PresenterHostSettings(ssh="me@192.0.2.35",
                                         ssh_options=["-i", "~/.ssh/id_rsa"],
                                         python="C:/tools/flashhead/venv/Scripts/python.exe",
                                         flashhead_dir="C:/tools/flashhead/SoulX-FlashHead-main",
                                         work_dir="C:/tools/flashhead/clips",
                                         ffmpeg="C:/tools/tp/ffmpeg/bin/ffmpeg.exe")


class _FakeWindowsHost:
    """Plays a Windows machine with an NVIDIA card over SSH: it has no `mkdir -p`, no `cd` and no `env`, so a command
    using them fails as cmd fails it; its folders `C:/...` live under one temporary folder here. Every other ssh or scp
    call (the Mac host's) goes to `other`."""

    def __init__(self,
                 other: _FakePresenterHost,
                 is_broken: bool = False,
                 is_asleep: bool = False) -> None:
        self.other = other
        self.is_broken = is_broken
        self.is_asleep = is_asleep
        self.drive = Path(tempfile.mkdtemp())
        self.command_list: list[str] = []

    def _find_local_path(self,
                         remote_path: str) -> Path:
        return self.drive / remote_path.removeprefix("C:/")

    def __call__(self, arguments: list[str], timeout_s: int) -> subprocess.CompletedProcess:
        is_mine = any(argument.startswith(WINDOWS_HOST.ssh) for argument in arguments)
        if not is_mine:
            return self.other(arguments, timeout_s)
        if arguments[0] == "scp" and arguments[-2].startswith(f"{WINDOWS_HOST.ssh}:"):
            shutil.copyfile(self._find_local_path(arguments[-2].split(":", 1)[1]), arguments[-1])
            return subprocess.CompletedProcess(arguments, 0, "", "")
        if arguments[0] == "scp":
            folder = self._find_local_path(arguments[-1].split(":", 1)[1])
            if not folder.is_dir():
                return subprocess.CompletedProcess(arguments, 1, "", "scp: dest open: No such file or directory\n")
            for name in arguments[1:-1]:
                if Path(name).is_file():
                    shutil.copyfile(name, folder / Path(name).name)
            return subprocess.CompletedProcess(arguments, 0, "", "")
        remote = arguments[-1]
        self.command_list.append(remote)
        if self.is_asleep:
            return subprocess.CompletedProcess(arguments, 255, "",
                                               "ssh: connect to host 192.0.2.35 port 22: Operation timed out\n")
        words = shlex.split(remote, posix=True)
        if words[0] != WINDOWS_HOST.python:
            return subprocess.CompletedProcess(arguments, 1, "", f"'{words[0]}' is not recognized as a command\n")
        if words[1] == "-c":
            self._find_local_path(words[3]).mkdir(parents=True, exist_ok=True)
            return subprocess.CompletedProcess(arguments, 0, "", "")
        if self.is_broken:
            return subprocess.CompletedProcess(arguments, 1, "", "torch.OutOfMemoryError: CUDA out of memory\n")
        if "--jobs" in words:
            job_entry_list = json.loads(self._find_local_path(words[words.index("--jobs") + 1]).read_text())
            for job in job_entry_list:
                if not (self._find_local_path(job["face"]).is_file() and self._find_local_path(job["audio"]).is_file()):
                    return subprocess.CompletedProcess(arguments, 1, "", "a face or a voice was never copied\n")
                self._find_local_path(job["output"]).write_bytes(b"a clip of " + Path(job["audio"]).name.encode())
            return subprocess.CompletedProcess(arguments, 0, json.dumps([{"seconds": 90.0}]) + "\n", "")
        entry, face, audio, output = (self._find_local_path(words[1]),
                                      *(self._find_local_path(words[words.index(flag) + 1])
                                        for flag in ("--face", "--audio", "--output")))
        if not (entry.is_file() and face.is_file() and audio.is_file()):
            return subprocess.CompletedProcess(arguments, 1, "", "the entry, face or narration was never copied\n")
        output.write_bytes(b"a clip the NVIDIA card made")

        return subprocess.CompletedProcess(arguments, 0, json.dumps({"seconds": 90.0}) + "\n", "")


def test_a_clip_this_mac_cannot_make_is_made_on_the_nvidia_machine_first():
    # The owner gave the Windows machine (Windows, a 4 GB NVIDIA card) to the presenter: a clip this Mac cannot make goes to an
    # NVIDIA machine of `presenter.hosts` before any Mac of `image.hosts`, with the CUDA entry copied beside the face.
    mac = _FakePresenterHost()
    windows_host = _FakeWindowsHost(other=mac)
    clip, made_here = _make_scene_clip_with_host(windows_host,[PRESENTER_HOST], Path(tempfile.mkdtemp()), [WINDOWS_HOST])
    harness.check("the clip came back from the Windows machine", isinstance(clip, Path) and clip.is_file()
                  and clip.read_bytes() == b"a clip the NVIDIA card made", str(clip))
    harness.check("nothing was made here, and the Mac host was never asked",
                  made_here == [] and mac.list_clip_commands() == [], f"{made_here} {mac.command_list}")
    harness.check("the Windows machine ran the copied CUDA entry on the copied face and narration, with its own FlashHead and ffmpeg",
                  len(windows_host.command_list) == 2
                  and f"clips/{clip.stem}/flashhead_cuda_entry.py --flashhead-dir {WINDOWS_HOST.flashhead_dir}"
                  in windows_host.command_list[1] and f"--ffmpeg {WINDOWS_HOST.ffmpeg}" in windows_host.command_list[1],
                  str(windows_host.command_list))

    broken = _FakeWindowsHost(other=_FakePresenterHost(), is_broken=True)
    clip, _ = _make_scene_clip_with_host(broken, [PRESENTER_HOST], Path(tempfile.mkdtemp()), [WINDOWS_HOST])
    harness.check("when the Windows machine fails, the Mac host makes it", isinstance(clip, Path)
                  and clip.read_bytes() == b"a clip of the face speaking", str(clip))
    refused, _ = _make_scene_clip_with_host(broken, [], Path(tempfile.mkdtemp()), [WINDOWS_HOST])
    harness.check("with the Windows machine alone failing, the refusal names its error",
                  isinstance(refused, str) and "me@192.0.2.35: torch.OutOfMemoryError" in refused, str(refused))


def test_a_machine_whose_engine_is_anytalker_makes_the_clip_with_the_anytalker_entry():
    # FlashHead's mouth and the program's listening lean looked poor, so AnyTalker runs on an NVIDIA machine: a machine
    # of `presenter.hosts` whose engine is `anytalker` runs `anytalker_entry.py` with its AnyTalker folder.
    pc_host = WINDOWS_HOST.model_copy(update={"engine": "anytalker", "flashhead_dir": "",
                                           "anytalker_dir": "C:/tools/anytalker"})
    pc = _FakeWindowsHost(other=_FakePresenterHost())
    clip, _ = _make_scene_clip_with_host(pc, [], Path(tempfile.mkdtemp()), [pc_host])
    harness.check("the clip came back from the NVIDIA machine", isinstance(clip, Path) and clip.is_file(), str(clip))
    harness.check("the NVIDIA machine ran the AnyTalker entry with its AnyTalker folder",
                  len(pc.command_list) == 2
                  and f"clips/{clip.stem}/anytalker_entry.py --anytalker-dir C:/tools/anytalker"
                  in pc.command_list[1], str(pc.command_list))


def test_a_machine_makes_its_own_presenter_clip_with_no_ssh_defect():
    # Defect: a Windows laptop made its presenter clips through an ssh to itself, and that ssh stayed open for ever
    # after the clip was written, so the run never went on. Fix: a presenter host whose ssh is `local` is this machine:
    # its program is started here and its files are copied here, with no ssh or scp.
    root = Path(tempfile.mkdtemp())
    face, narration, clip = root / "young-woman.png", root / "scene.wav", root / "cache" / "s01-clip.mp4"
    face.write_bytes(b"a face")
    narration.write_bytes(b"a voice")
    clip.parent.mkdir()
    started_list = []

    def run_here(arguments, timeout_s):
        started_list.append(arguments)
        if arguments[1].endswith("flashhead_cuda_entry.py"):           # the entry writes the clip it is asked for
            Path(arguments[arguments.index("--output") + 1]).write_bytes(b"a clip of the voice")
        return subprocess.CompletedProcess(arguments, 0, "", "")

    own_host = WINDOWS_HOST.model_copy(update={"ssh": "local", "ssh_options": [], "work_dir": str(root / "work")})
    previous_runner = machine_host_service.set_command_runner(run_here)
    try:
        presenter_service._make_clip_on_nvidia_host(host=own_host, face_path=face, audio_path=narration, clip_path=clip)
    finally:
        machine_host_service.set_command_runner(previous_runner)
    harness.check("no ssh or scp is started", all(arguments[0] not in ("ssh", "scp") for arguments in started_list),
                  str(started_list))
    harness.check("the face and the narration are copied into the work folder",
                  (root / "work" / clip.stem / "young-woman.png").read_bytes() == b"a face"
                  and (root / "work" / clip.stem / "scene.wav").read_bytes() == b"a voice")
    harness.check("the entry runs with the host's own Python, on the files there",
                  any(arguments[0] == own_host.python and str(root / "work") in arguments[1]
                      for arguments in started_list), str(started_list))
    harness.check("the clip comes back to the cache under its name", clip.read_bytes() == b"a clip of the voice")


def test_a_lessons_clips_are_made_in_one_anytalker_run_on_the_pc_a_speed_defect():
    # Defect: each of a lesson's 21 clips started AnyTalker on the NVIDIA machine again, 6 minutes of loading each time. Fix: the
    # clips not yet kept go to that machine together, every voice under its clip's name, and come back under those names.
    pc_host = WINDOWS_HOST.model_copy(update={"engine": "anytalker", "flashhead_dir": "",
                                           "anytalker_dir": "C:/tools/anytalker"})
    pc = _FakeWindowsHost(other=_FakePresenterHost())
    root = Path(tempfile.mkdtemp())
    job_list = []
    for scene in ("s01-narrator", "s01-zoe", "s02-narrator"):
        (root / scene).mkdir()
        (root / scene / "character.wav").write_bytes(f"the voice of {scene}".encode())
        face = root / f"{scene.split('-')[1]}.png"
        face.write_bytes(face.name.encode())
        job_list.append((face, root / scene / "character.wav"))
    cache_dir = root / "cache"
    kept = presenter_service.find_scene_clip_path(face_path=job_list[0][0], audio_path=job_list[0][1],
                                                  cache_dir=cache_dir)
    cache_dir.mkdir()
    kept.write_bytes(b"made before")
    previous_runner = machine_host_service.set_command_runner(pc)
    previous_hosts = config.settings.presenter.hosts
    config.settings.presenter.hosts = [pc_host]
    try:
        clip_list = presenter_service.build_scene_clips_on_anytalker_host(job_list=job_list, cache_dir=cache_dir,
                                                                           steps=20)
    finally:
        machine_host_service.set_command_runner(previous_runner)
        config.settings.presenter.hosts = previous_hosts
    entry_runs = [command for command in pc.command_list if "--jobs" in command]
    harness.check("one AnyTalker run on the NVIDIA machine for the two clips not kept yet", len(entry_runs) == 1, str(pc.command_list))
    harness.check("the kept clip is not made again, the two others come back under their own names",
                  [path.read_bytes() for path in clip_list]
                  == [b"made before", f"a clip of {clip_list[1].stem}.wav".encode(),
                      f"a clip of {clip_list[2].stem}.wav".encode()], str(clip_list))


def _load_anytalker_entry():
    spec = importlib.util.spec_from_file_location("anytalker_entry", presenter_service.ANYTALKER_ENTRY)
    module = importlib.util.module_from_spec(spec)
    # its dataclasses look their module up by name while they are built
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)

    return module


def _make_speech(entry, seconds: float) -> np.ndarray:
    return (0.2 * np.sin(np.arange(round(seconds * entry.SAMPLE_RATE)) * 0.05)).astype(np.float32)


def _make_silence(entry, seconds: float) -> np.ndarray:
    return np.zeros(round(seconds * entry.SAMPLE_RATE), dtype=np.float32)


def _write_brightening_clip(entry, path: Path, frame_count: int) -> None:
    # AnyTalker's clip of one piece: frames that grow brighter, so their order can be read back
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), entry.FPS, (64, 64))
    for number in range(frame_count):
        writer.write(np.full((64, 64, 3), 40 + number * 2, dtype=np.uint8))
    writer.release()


def test_the_anytalker_entry_animates_only_the_turns_with_speech_and_joins_them_in_place():
    entry = _load_anytalker_entry()
    root = Path(tempfile.mkdtemp())
    samples = np.concatenate([_make_silence(entry, 3.0), _make_speech(entry, 2.0), _make_silence(entry, 2.0)])
    piece_record_list = entry._cut_pieces(samples=samples, piece_dir=root / "clip-anytalker" / "pieces",
                                          is_animating_all=False)
    piece_frames = [(piece.start_frame, piece.frame_count) for piece in piece_record_list]
    # the turn is 3.0 s to 5.0 s: from 0.1 s before it to 0.2 s after it, frames 69 to 125, 56 rounded up to 4n+1
    harness.check("one piece, the turn alone", piece_frames == [(69, 57)], str(piece_frames))
    every_list = entry.plan_pieces(samples=samples, is_animating_all=True)
    harness.check("a listening clip animates the whole voice in 81-frame pieces, the last one at least 25",
                  every_list == [(0, 81), (81, 81), (162, 25)], str(every_list))

    output_dir = root / "pieces-out"
    output_dir.mkdir()
    _write_brightening_clip(entry=entry, path=output_dir / f"{piece_record_list[0].wav_path.stem}_audio0_cfg_4.5.mp4",
                            frame_count=57)
    frame_count = round(len(samples) / entry.SAMPLE_RATE * entry.FPS)
    frame_list = entry._join_pieces(piece_record_list=piece_record_list, output_dir=output_dir,
                                    face_path=root / "unused.png", frame_count=frame_count)
    harness.check("the clip is as long as the voice", len(frame_list) == frame_count == 168, str(len(frame_list)))
    before, spoken_first, spoken_last, after = (float(frame_list[index].mean()) for index in (0, 69, 125, -1))
    harness.check("the frames before the turn show its first frame, the frames after it its last",
                  abs(before - spoken_first) < 4 and abs(after - spoken_last) < 4 and spoken_last > spoken_first + 80,
                  f"{before} {spoken_first} {spoken_last} {after}")


def test_a_face_that_says_one_word_between_anothers_sentences_costs_one_short_piece_a_speed_defect():
    # Defect: the voice was cut into fixed 3.4 s pieces and every piece with one word in it was animated whole, so in a
    # lesson where the teacher and the native take turns every few seconds most pieces were made for both faces (139
    # pieces, about 10 hours on an 8 GB card). Fix: each turn is one piece as long as the turn, at least about 1 s.
    entry = _load_anytalker_entry()
    word = _make_speech(entry, 0.4)
    samples = np.concatenate([_make_silence(entry, 2.9), word, _make_silence(entry, 2.9), word, _make_silence(entry, 1)])
    piece_list = entry.plan_pieces(samples=samples, is_animating_all=False)
    harness.check("two one-word turns cost two 25-frame pieces, 50 frames in all instead of 3 pieces of 81",
                  [frame_count for _, frame_count in piece_list] == [25, 25], str(piece_list))
    long_turn = entry.plan_pieces(samples=_make_speech(entry, 5.0), is_animating_all=False)
    harness.check("a turn longer than 81 frames is cut at 81, the rest its own piece",
                  long_turn == [(0, 81), (81, 45)], str(long_turn))


def test_several_clips_are_made_in_one_run_of_anytalker_a_speed_defect():
    # Defect: every clip started AnyTalker again, and each start spent about 6 minutes loading and preparing the model,
    # 21 times for one lesson. Fix: `--jobs` makes every clip's pieces, each with its own face, in one run.
    entry = _load_anytalker_entry()
    root = Path(tempfile.mkdtemp())
    for name in ("narrator", "zoe"):
        soundfile.write(root / f"{name}.wav", np.concatenate([_make_speech(entry, 1.0), _make_silence(entry, 1.0)]),
                        entry.SAMPLE_RATE)
    job_list = [entry.ClipJobRecord(face_path=root / f"{name}.png", audio_path=root / f"{name}.wav",
                                    output_path=root / "clips" / f"{name}.mp4", is_animating_all=False)
                for name in ("narrator", "zoe")]
    started_batch_list: list = []
    real_run, real_write = entry.subprocess.run, entry._write_silent_clip

    def run_anytalker(command, **options):
        # a stand-in for AnyTalker's batch program: it keeps the batch it was given and writes each piece's clip
        batch_path = Path(next(part for part in command if part.startswith("--batch_gen_json=")).split("=", 1)[1])
        output_dir = Path(next(part for part in command if part.startswith("--batch_output=")).split("=", 1)[1])
        batch = json.loads(batch_path.read_text(encoding="utf-8"))
        started_batch_list.append(batch)
        output_dir.mkdir(parents=True, exist_ok=True)
        for stem in batch:
            _write_brightening_clip(entry=entry, path=output_dir / f"{stem}_audio0_cfg_4.5.mp4", frame_count=33)
        return subprocess.CompletedProcess(args=command, returncode=0)

    written_list: list = []
    entry.subprocess.run = run_anytalker
    entry._write_silent_clip = lambda frame_list, output_path, ffmpeg: written_list.append((output_path, len(frame_list)))
    try:
        result_list = entry.make_clips(anytalker_dir=root, job_list=job_list, ffmpeg="ffmpeg", steps=entry.STEPS)
    finally:
        entry.subprocess.run, entry._write_silent_clip = real_run, real_write
    faces = sorted(Path(item["image_path"]).name for item in started_batch_list[0].values()) if started_batch_list else []
    harness.check("AnyTalker is started once for both clips, each piece with its own face",
                  len(started_batch_list) == 1 and faces == ["narrator.png", "zoe.png"], str(started_batch_list))
    harness.check("both clips are written, each as long as its voice",
                  [(path.name, count) for path, count in written_list] == [("narrator.mp4", 48), ("zoe.mp4", 48)],
                  str(written_list))
    harness.check("each clip's result is given back", len(result_list) == 2, str(result_list))
    # Defect: a piece was named after its clip, AnyTalker writes the name twice into a path, and Windows refused the
    # 290-character path (Windows' limit is 260). Fix: a piece is named by its job and its number only.
    piece_names = sorted(started_batch_list[0]) if started_batch_list else []
    harness.check("each piece's name is its job and number, short enough for Windows' paths",
                  piece_names == ["j00p000", "j01p000"], str(piece_names))


def test_anytalker_turns_its_frames_into_pictures_in_16_bit_numbers_a_speed_defect():
    # Defect: each 81-frame piece spent about 6 minutes turning its frames into pictures in 32-bit numbers, spilling
    # out of an 8 GB card. Fix: AnyTalker is started with ANYTALKER_HALF_DECODE=1, which takes 9 s.
    entry = _load_anytalker_entry()
    root = Path(tempfile.mkdtemp())
    started_list: list = []
    real_run = entry.subprocess.run
    entry.subprocess.run = lambda command, **options: started_list.append(options) or subprocess.CompletedProcess(
        args=command, returncode=0)
    try:
        entry._run_anytalker(anytalker_dir=root,
                             face_by_piece={root / "p000.wav": root / "face.png"},
                             work_dir=root,
                             ffmpeg="ffmpeg",
                             steps=entry.STEPS)
    finally:
        entry.subprocess.run = real_run
    half_decode_list = [options["env"].get("ANYTALKER_HALF_DECODE") for options in started_list]
    harness.check("AnyTalker is started once, with the 16-bit decode switched on", half_decode_list == ["1"],
                  str(half_decode_list))


def test_a_machine_that_does_not_answer_is_tried_once_a_run_defect():
    # Defect: with the Windows machine asleep, every one of a lesson's 21 clips first waited for SSH to the Windows machine to give up (10 s,
    # once 277 s) before the MacBook made it. Fix: a machine SSH cannot reach is skipped for the rest of the run.
    asleep = _FakeWindowsHost(other=_FakePresenterHost(), is_asleep=True)
    presenter_service.clear_unreached_hosts()
    try:
        first, _ = _make_scene_clip_with_host(asleep, [PRESENTER_HOST], Path(tempfile.mkdtemp()), [WINDOWS_HOST])
        second, _ = _make_scene_clip_with_host(asleep, [PRESENTER_HOST], Path(tempfile.mkdtemp()), [WINDOWS_HOST])
        refused, _ = _make_scene_clip_with_host(asleep, [], Path(tempfile.mkdtemp()), [WINDOWS_HOST])
    finally:
        presenter_service.clear_unreached_hosts()
    harness.check("both clips are made on the Mac host", isinstance(first, Path) and isinstance(second, Path)
                  and second.read_bytes() == b"a clip of the face speaking", f"{first} {second}")
    harness.check("the sleeping Windows machine was asked once, for the first clip only", len(asleep.command_list) == 1,
                  str(asleep.command_list))
    harness.check("with no other machine, the refusal says the Windows machine did not answer earlier",
                  isinstance(refused, str) and "me@192.0.2.35: did not answer earlier in this run" in refused,
                  str(refused))

    broken = _FakeWindowsHost(other=_FakePresenterHost(), is_broken=True)
    _make_scene_clip_with_host(broken, [PRESENTER_HOST], Path(tempfile.mkdtemp()), [WINDOWS_HOST])
    _make_scene_clip_with_host(broken, [PRESENTER_HOST], Path(tempfile.mkdtemp()), [WINDOWS_HOST])
    harness.check("a Windows machine that answers but fails a clip is still tried for the next one", len(broken.command_list) == 4,
                  str(broken.command_list))


def test_make_presenter_clip_never_works_beside_a_run_of_its_own_and_frees_no_model_in_use():
    root = Path(tempfile.mkdtemp())
    audio = root / "scene.wav"
    soundfile.write(audio, np.zeros(24000, dtype=np.float32), 24000)
    face = presenter_service.find_face("man")
    asked_free: list = []
    previous_run, previous_keep = machine_host_service.find_run_on_this_machine, machine_host_service.find_reason_to_keep_gpu
    previous_take = presenter_service._take_gpu_for_presenter

    def take(may_free_gpu):
        asked_free.append(may_free_gpu)
        return previous_take(may_free_gpu)

    previous_maker = presenter_service.set_clip_maker(_make_red_face)
    previous_reader = image_generation_service.read_machine_state
    image_generation_service.read_machine_state = lambda: MachineStateSnapshot(
        is_language_model_loaded=False, unused_memory_gb=20.0, installed_model_names=frozenset())
    presenter_service._take_gpu_for_presenter = take
    arguments = cli.build_parser().parse_args(["make-presenter-clip", "--face", str(face), "--audio", str(audio),
                                               "--output", str(root / "clip.mp4"), "--free-gpu"])
    try:
        machine_host_service.find_run_on_this_machine = lambda: "a run (`main.py run`) on this machine (process 25766)"
        busy_printed = io.StringIO()
        with contextlib.redirect_stdout(busy_printed):
            busy_code = presenter_clip_command.cmd_make_presenter_clip(arguments)
        machine_host_service.find_run_on_this_machine = lambda: None
        machine_host_service.find_reason_to_keep_gpu = lambda: "LM Studio is answering with qwen now"
        made_printed = io.StringIO()
        with contextlib.redirect_stdout(made_printed):
            made_code = presenter_clip_command.cmd_make_presenter_clip(arguments)
    finally:
        machine_host_service.find_run_on_this_machine = previous_run
        machine_host_service.find_reason_to_keep_gpu = previous_keep
        presenter_service._take_gpu_for_presenter = previous_take
        presenter_service.set_clip_maker(previous_maker)
        image_generation_service.read_machine_state = previous_reader
    harness.check("a run of the host's own: not made, exit 3, the reason on the last line",
                  busy_code == presenter_clip_command.NOT_MADE_EXIT
                  and busy_printed.getvalue().strip().splitlines()[-1].startswith("not made: a run"),
                  busy_printed.getvalue())
    last_line = made_printed.getvalue().strip().splitlines()[-1]
    harness.check("no run: the clip is made and named on the last line",
                  made_code == 0 and last_line.startswith(presenter_service.RESULT_PREFIX)
                  and Path(json.loads(last_line[len(presenter_service.RESULT_PREFIX):])["path"]).is_file(),
                  made_printed.getvalue())
    harness.check("a model in use is never unloaded, though the caller allowed it", asked_free == [False],
                  str(asked_free))


def _load_run_context(root: Path) -> RunContext:
    paths = fx.make_paths(root)
    run_dir = root / "run"
    run_dir.mkdir(parents=True, exist_ok=True)
    store = RunStore.create(run_dir / "run.json",
                            RunIdentity(run_id="t", repository=str(paths.repository), module=paths.module,
                                        output_root=str(paths.output_root)),
                            budgets={"maxAttempts": 2}, models=[])

    return RunContext(repository=paths.repository, module=paths.module, paths=paths, store=store,
                      run_dir=run_dir, log=logging.getLogger("presenter-run"), budget=AttemptBudget(10, 30, 40, 60),
                      ignore=IgnoreList(), is_dry_run=True)


class _RecordList(logging.Handler):
    """Keeps every line a logger writes."""

    def __init__(self) -> None:
        super().__init__()
        self.line_list: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.line_list.append(record.getMessage())


def test_a_video_made_without_her_ends_on_not_whole_and_is_assembled_again_on_a_resume_defect():
    # Defect: the long video was joined without the presenter its run asked for, the run ended "complete" with one
    # warning in the middle of the console, and the video was sent. Fix: the assembly's report lists what the video
    # lacks (`notWhole`), the phase is recorded as incomplete so a resume makes it again, and the run's last line
    # says "NOT WHOLE: no presenter, because ...".
    root = Path(tempfile.mkdtemp())
    ctx = _load_run_context(root)
    scene_dir = root / "scene-s02-a"
    scene_dir.mkdir()
    (scene_dir / "timeline.json").write_text(json.dumps({"template": "motion"}), encoding="utf-8")
    audio = ctx.paths.output_root / "03_audio" / "s02-a" / "scene.wav"
    audio.parent.mkdir(parents=True)
    soundfile.write(audio, np.zeros(24000, dtype=np.float32), 24000)
    clips = [{"slug": "s02-a", "path": str(scene_dir / "video.mp4"), "isFallback": False}]
    timing = {"scenes": [{"slug": "s02-a", "audio": "03_audio/s02-a/scene.wav"}]}
    previous_hosts, config.settings.image.hosts = config.settings.image.hosts, []
    previous_nvidia_hosts, config.settings.presenter.hosts = config.settings.presenter.hosts, []
    previous_reader = image_generation_service.read_machine_state
    image_generation_service.read_machine_state = lambda: SHORT_MEMORY
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            presenter_clips, reason = finalize_run_node._build_presenter_clips(ctx, clips, timing,
                                                                              {"presenter": "young-woman"})
    finally:
        config.settings.image.hosts = previous_hosts
        config.settings.presenter.hosts = previous_nvidia_hosts
        image_generation_service.read_machine_state = previous_reader
    harness.check("no clip, and the reason why", presenter_clips == {} and reason.startswith("only 2.0 GB"),
                  f"{presenter_clips} {reason}")

    # the run's end, as phase 6 leaves it
    summary = {"video": str(ctx.paths.output_root / "talk.mp4"),
               "notWhole": [f"no presenter, because {reason}; a scene drawn around her keeps her corner empty"]}
    (ctx.paths.output_root / output_contract.SUMMARY_FILE).write_text(json.dumps(summary), encoding="utf-8")
    ctx.store.set_phase("finalize", finalize_run_node.INCOMPLETE_STATUS)
    lines = _RecordList()
    ctx.log.addHandler(lines)
    try:
        code = run_command._report_run(ctx, ctx.store, {"phases": {"finalize": "incomplete"}, "written": ["s02-a"]})
    finally:
        ctx.log.removeHandler(lines)
    harness.check("the run's last line says the video is not whole and why",
                  lines.line_list[-1].startswith("NOT WHOLE: no presenter, because only 2.0 GB")
                  and "--resume" in lines.line_list[-1], str(lines.line_list[-3:]))
    harness.check("the run is incomplete, not complete", code == 1 and ctx.store.data["status"] == "incomplete",
                  f"{code} {ctx.store.data.get('status')}")
    resumed = finalize_run_node.finalize_node(graph_state.new_run_state(6, 6), {"configurable": {"ctx": ctx}})
    harness.check("a resume makes the assembly again instead of skipping it as complete",
                  resumed["phases"]["finalize"] == "failed", str(resumed))


def test_the_planner_picks_the_face_unless_the_person_named_one_defect():
    # Defect: the face could be chosen only by `--presenter` or the setting, so the owner had to pick it himself; then
    # the director chose it in phase 4, after phase 3 had spoken the narration in the default voice.
    # Fix: the planner is shown every face with when it fits and its voice, and names one in phase 1 (the outline);
    # a face the person named still wins, and the plan of a run made when the director chose is still read.
    root = Path(tempfile.mkdtemp())
    args = _parse("--topic", "how a queue works", "--output", str(root / "plain.mp4"))
    default_input, _reason = run_command._resolve_run_input(run_command.resolve_paths(args), args)
    args = _parse("--topic", "how a queue works", "--output", str(root / "named.mp4"), "--presenter", "man")
    named_input, _reason = run_command._resolve_run_input(run_command.resolve_paths(args), args)
    harness.check("a run with no --presenter leaves the face to the planner",
                  default_input["isPresenterGiven"] is False and default_input["presenter"] == "young-woman",
                  str(default_input))
    harness.check("a run with --presenter keeps the face it was given", named_input["isPresenterGiven"] is True,
                  str(named_input))

    menu_text = outline_messages._render_presenter({"presenter": "young-woman", "isPresenterGiven": False})
    face_name_list = [name for name, _fits in presenter_service.list_face_menu()]
    harness.check("the planner is shown every face of the library not marked for enhancement, each with when it fits",
                  all(f"  - {name}: " in menu_text for name in face_name_list) and "cartoon-woman" in face_name_list
                  , menu_text)
    harness.check("the planner is told a man's face speaks in a man's voice and the default face has no voice of its own",
                  "- young-man-finn: a curious student who always asks why: a learner in a lesson, a question asked "
                  "for the viewer (own voice: a man)" in menu_text
                  and "- young-woman-zoe: " in menu_text and "(own voice: a woman)" in menu_text
                  and "the usual choice\n" in menu_text, menu_text)
    given_text = outline_messages._render_presenter({"presenter": "man", "isPresenterGiven": True})
    harness.check("a face the person named is told to the planner as fixed",
                  "`man`, named by the person" in given_text and "- young-woman" not in given_text, given_text)
    none_text = outline_messages._render_presenter({"presenter": "", "isPresenterGiven": False})
    harness.check("a video without a presenter tells the planner none", none_text == outline_messages.NO_PRESENTER,
                  none_text)

    case_list = (("the planner's face is used when nobody named one", default_input, "cartoon-woman", "", "cartoon-woman"),
                 ("a face the person named wins over the planner's", named_input, "cartoon-woman", "", "man"),
                 ("a face not in the library falls back to the run's default", default_input, "nobody", "", "young-woman"),
                 ("a video without a presenter stays without one", {**default_input, "presenter": ""}, "man", "", ""),
                 ("a run started before the planner chose keeps its face",
                  {key: value for key, value in default_input.items() if key != "isPresenterGiven"}, "man", "",
                  "young-woman"),
                 ("a run made when the director chose still reads the director's face", default_input, "",
                  "anime-woman", "anime-woman"),
                 ("the planner's face wins over an old director's", default_input, "man", "anime-woman", "man"))
    for label, run_input, planned_face, directed_face, expected in case_list:
        chosen = presenter_service.choose_video_face(run_input=run_input,
                                                     outline={"presenter": planned_face},
                                                     direction={"presenter": directed_face})
        harness.check(label, chosen == expected, f"{chosen} != {expected}")
    outline_path = Path(default_input["outputFile"]).with_suffix("") / output_contract.LOOP_ITEMS_FILE
    outline_path.parent.mkdir(parents=True, exist_ok=True)
    outline_path.write_text(json.dumps({"presenter": "anime-man"}), encoding="utf-8")
    harness.check("the narration, the assembly and the final critic read the planner's face from the outline",
                  presenter_service.read_video_face(output_root=outline_path.parent,
                                                    run_input=default_input) == "anime-man",
                  str(outline_path))
    harness.check("the director is no longer asked for a presenter",
                  "presenter" not in direction_record.DirectionRecord.model_fields
                  and "presenter" in outline_record.OutlineRecord.model_fields, "schemas")
    harness.check("the planner's instruction teaches the presenter and the director's does not",
                  "# The presenter" in (config.PLAYBOOK_ROOT / "agent-context" / "instructions" / "outline.md").read_text(
                      encoding="utf-8")
                  and "# The presenter" not in (config.PLAYBOOK_ROOT / "agent-context" / "instructions" /
                                                "direct.md").read_text(encoding="utf-8"), "instructions")


class _FakeKokoro:
    """Plays Kokoro: every spoken line is a tone of 0.3 s, and the voice it was asked for is kept beside its text."""

    def __init__(self) -> None:
        self.call_list: list[tuple[str, str]] = []

    def __call__(self,
                 text: str,
                 voice: str,
                 speed: float,
                 language: str,
                 mood: str) -> tuple[np.ndarray, int]:
        self.call_list.append((text, voice))

        return (0.3 * np.sin(np.linspace(0, 400, 7200))).astype(np.float32), 24000


def _run_narration_phase(root: Path,
                         presenter: str,
                         planned_face: str,
                         is_presenter_given: bool,
                         fake: _FakeKokoro) -> None:
    """Phase 3 of a run started with `presenter`, whose outline names `planned_face`, spoken by the fake Kokoro."""

    ctx = _load_run_context(root)
    run_input = {"schemaVersion": 1, "topic": "how a queue works", "document": "", "paragraphs": [],
                 "isDigest": False, "durationSeconds": 30, "isDurationHard": False, "language": "en",
                 "outputKind": "video", "hasCaptions": True, "outputFile": str(root / "talk.mp4"), "request": None,
                 "videoFormat": "shorts", "presenter": presenter, "isPresenterGiven": is_presenter_given}
    (ctx.paths.output_root / output_contract.INPUT_FILE).write_text(json.dumps(run_input), encoding="utf-8")
    (ctx.paths.output_root / output_contract.LOOP_ITEMS_FILE).write_text(json.dumps({"presenter": planned_face}),
                                                                         encoding="utf-8")
    script = {"characters": [], "scenes": [{"id": "s01-queue", "animations": [
        {"text": "Orders wait in a line.", "cue": "a row"}, {"text": "The cook takes the first one.", "cue": "a token"}]}]}
    (ctx.paths.output_root / output_contract.SCRIPT_FILE).write_text(json.dumps(script), encoding="utf-8")
    narration = config.settings.narration
    old_engine, old_voice = narration.engines["en"], narration.voices["en"]
    old_speaker, old_cache_dir = tts_service.ENGINES["kokoro"], tts_service.CACHE_DIR
    narration.engines["en"], narration.voices["en"] = "kokoro", "af_heart"
    tts_service.ENGINES["kokoro"], tts_service.CACHE_DIR = fake, Path(tempfile.mkdtemp())
    try:
        narrate_node.narrate_node(graph_state.new_run_state(3, 3), {"configurable": {"ctx": ctx}})
    finally:
        narration.engines["en"], narration.voices["en"] = old_engine, old_voice
        tts_service.ENGINES["kokoro"], tts_service.CACHE_DIR = old_speaker, old_cache_dir


def test_a_man_the_planner_chose_speaks_with_his_own_voice_in_phase_3_defect():
    # Defect: the director chose the face in phase 4, after phase 3 had spoken the narration in the default voice, so a
    # man's face spoke with a woman's voice. Fix: the planner chooses the face in phase 1 and phase 3 speaks the
    # narration in that face's own voice (`voice_id` in the faces' credits), here Finn's Kokoro bm_lewis.
    fake = _FakeKokoro()
    _run_narration_phase(root=Path(tempfile.mkdtemp()), presenter="young-woman", planned_face="young-man-finn",
                         is_presenter_given=False, fake=fake)
    harness.check("every animation is spoken in Finn's voice, bm_lewis",
                  [voice for _text, voice in fake.call_list] == ["bm_lewis", "bm_lewis"]
                  and {text for text, _voice in fake.call_list} == {"Orders wait in a line.",
                                                                    "The cook takes the first one."}
                  and presenter_service.find_face_voice_id("young-man-finn") == "bm_lewis", str(fake.call_list))

    # a face the person named wins, and its voice is the one spoken
    fake = _FakeKokoro()
    _run_narration_phase(root=Path(tempfile.mkdtemp()), presenter="young-woman-zoe", planned_face="young-man-finn",
                         is_presenter_given=True, fake=fake)
    harness.check("the face the person named speaks with its own voice, Zoe's af_nova",
                  {voice for _text, voice in fake.call_list} == {"af_nova"}, str(fake.call_list))

    # a face with no voice of its own, and a video with no presenter, keep the narrator's voice
    for label, presenter, planned_face in (("the default face has none", "young-woman", ""),
                                           ("a face of the older library has none", "young-woman", "man"),
                                           ("a video without a presenter has none", "", "young-man-finn")):
        fake = _FakeKokoro()
        _run_narration_phase(root=Path(tempfile.mkdtemp()), presenter=presenter, planned_face=planned_face,
                             is_presenter_given=False, fake=fake)
        harness.check(f"{label}: the narrator keeps the language's voice, af_heart",
                      {voice for _text, voice in fake.call_list} == {"af_heart"}, str(fake.call_list))


def test_a_face_s_voice_is_spoken_only_where_its_engine_takes_a_kokoro_voice():
    narration = config.settings.narration
    harness.check("English by Chatterbox copies the face's Kokoro voice",
                  narration.engines["en"] in ("chatterbox", "kokoro")
                  and tts_service.find_narrator_voice(language="en", face_voice="bm_lewis") == "bm_lewis",
                  f"{narration.engines['en']}")
    harness.check("German keeps its narrator whatever the face",
                  tts_service.find_narrator_voice(language="de", face_voice="bm_lewis")
                  == tts_service.find_voice("de")[1], tts_service.find_voice("de")[1])
    harness.check("Turkish keeps its narrator whatever the face",
                  tts_service.find_narrator_voice(language="tr", face_voice="af_nova")
                  == tts_service.find_voice("tr")[1], tts_service.find_voice("tr")[1])
    old_engine = narration.engines["en"]
    narration.engines["en"] = "piper"
    try:
        harness.check("an English engine that takes no Kokoro voice keeps its narrator",
                      tts_service.find_narrator_voice(language="en", face_voice="bm_lewis") == narration.voices["en"],
                      narration.voices["en"])
    finally:
        narration.engines["en"] = old_engine
    voices = tts_service.find_speaker_voices(characters=[{"id": "c1", "name": "Dot", "voice": "male"}], language="en",
                                             face_voice="bm_lewis")
    harness.check("a cast character never takes the narrator's voice, whichever it is",
                  voices["narrator"] == "bm_lewis" and voices["c1"] != "bm_lewis", str(voices))
