"""When no image model can draw a picture on this machine now, another machine of the network draws it over SSH
(`image.hosts`, `main.py draw-picture` there). `ssh` and `scp` are faked: no test reaches the network, the image model
is faked too, and no test loads one."""

import contextlib
import io
import json
import shlex
import shutil
import subprocess
import sys
import tempfile
from argparse import Namespace
from pathlib import Path

from PIL import Image
from PIL import ImageDraw

from support import harness

import config
from cli import draw_picture_command
from models.image_generation_errors import PictureNotMadeError
from models.image_model_spec import GeneratedPictureResult
from models.image_model_spec import MachineStateSnapshot
from services import image_cutout_service
from services import image_generation_service
from services import language_model_host_service
from services import machine_host_service
from services import picture_host_service

MACBOOK = config.ImageHostSettings(ssh="user@192.0.2.30",
                                   ssh_options=["-i", "~/.ssh/id_rsa"],
                                   repo="~/media-vibe-studio",
                                   python="~/media-vibe-studio/.venv/bin/python",
                                   env={"HF_HUB_CACHE": "~/.cache/huggingface/hub"})
KLEIN = image_generation_service.find_model(name="klein")
CUTOUT_MODEL = config.PLAYBOOK_ROOT / "assets" / "downloaded" / "cutout" / "silueta.onnx"
HELD_GPU_STATE = MachineStateSnapshot(is_language_model_loaded=True,               # another program's model holds it
                                      unused_memory_gb=1.0,
                                      installed_model_names=frozenset({"iris", "sdxs"}))


class _FakeHostMachine:
    """Plays the other machine: `ssh` runs draw-picture there, which draws with klein into its own folder under the name
    its d2v gives the picture, or says why not; `scp` copies a file of that folder here. Keeps every command."""

    def __init__(self,
                 is_busy: bool = False) -> None:
        self.is_busy = is_busy
        self.folder = Path(tempfile.mkdtemp())
        self.command_list: list[list[str]] = []

    def __call__(self, arguments: list[str], timeout_s: int) -> subprocess.CompletedProcess:
        self.command_list.append(arguments)
        if arguments[0] == "scp":
            shutil.copyfile(arguments[-2].split(":", 1)[1], arguments[-1])
            return subprocess.CompletedProcess(arguments, 0, "", "")
        if self.is_busy:
            return subprocess.CompletedProcess(arguments, 3, "  gpu: left loaded: a d2v run on this machine uses its "
                                                             "model (process 25766)\nnot drawn: busy there\n", "")
        drawn = shlex.split(arguments[-1].split("&&", 1)[1])
        words, kind, description = (drawn[drawn.index(flag) + 1] for flag in ("--words", "--kind", "--description"))
        if kind == "scene":
            path = self.folder / image_generation_service._build_scene_path(words=words, subject=description, spec=KLEIN).name
            Image.new("RGB", (64, 64), "#3366aa").save(path)
        else:
            picture_path = image_generation_service._build_picture_path(words=words, subject=description, spec=KLEIN,
                                                                        screen="green")
            path = self.folder / image_generation_service._build_cutout_path(picture_path, "green").name
            cutout = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
            ImageDraw.Draw(cutout).ellipse((10, 10, 54, 54), fill="#884422")
            cutout.save(path)
        result = json.dumps({"path": str(path), "credit": KLEIN.credit})

        return subprocess.CompletedProcess(arguments, 0, f"  {kind}: {words} (klein on mps)\n"
                                                         f"{picture_host_service.RESULT_PREFIX}{result}\n", "")

    def list_remote_commands(self) -> list[str]:
        return [arguments[-1] for arguments in self.command_list if arguments[0] == "ssh"]


def _run_with_hosts(machine: _FakeHostMachine,
                    run,
                    hosts: list = (MACBOOK,),
                    state: MachineStateSnapshot = HELD_GPU_STATE,
                    worker_base_url: str = "http://192.0.2.30:1234/v1") -> tuple[object, list, str]:
    """Run `run()` with `hosts` set, the SSH calls going to `machine`, this machine in `state`, a fake image model and an
    empty cache, the workers calling LM Studio at `worker_base_url` (the MacBook's by default: this Mac's model is then
    another program's). Gives me what `run()` gave, what the image model here drew, and what was printed."""

    drawn_here: list = []

    def maker(spec, device, prompt):
        drawn_here.append((spec.name, device))
        picture = Image.new("RGB", (512, 512), (250, 250, 250))
        ImageDraw.Draw(picture).ellipse((110, 110, 400, 400), fill="#884422")
        return picture

    settings = config.settings
    previous_hosts, settings.image.hosts = settings.image.hosts, list(hosts)
    previous_url, settings.lmstudio_base_url = settings.lmstudio_base_url, worker_base_url
    previous_runner = machine_host_service.set_command_runner(machine)
    previous_lms = language_model_host_service.set_command_runner(
        lambda arguments, timeout_s: subprocess.CompletedProcess(arguments, 0, "[]", ""))
    previous_maker = image_generation_service.set_picture_maker(maker)
    previous_reader = image_generation_service.set_machine_state_reader(lambda: state)
    previous_cache, previous_cutout = image_generation_service.CACHE_DIR, image_cutout_service.MODEL_PATH
    image_generation_service.CACHE_DIR, image_cutout_service.MODEL_PATH = Path(tempfile.mkdtemp()), CUTOUT_MODEL
    printed = io.StringIO()
    try:
        with contextlib.redirect_stdout(printed):
            result = run()
    finally:
        settings.image.hosts, settings.lmstudio_base_url = previous_hosts, previous_url
        machine_host_service.set_command_runner(previous_runner)
        language_model_host_service.set_command_runner(previous_lms)
        image_generation_service.set_picture_maker(previous_maker)
        image_generation_service.set_machine_state_reader(previous_reader)
        image_generation_service.CACHE_DIR, image_cutout_service.MODEL_PATH = previous_cache, previous_cutout

    return result, drawn_here, printed.getvalue()


def test_a_scene_no_model_here_can_draw_is_drawn_on_a_picture_host_and_kept_defect():
    # Defect: with another program's language model on this Mac's GPU, the opening picture and every `scene:` picture
    # was left out ("no image model can draw ... on this Mac now"), while the MacBook's image model could draw it; the
    # owner: "you forget you have the image generator". Fix: the words and description go over SSH to the MacBook's
    # d2v, which draws the picture, and the PNG comes back into this Mac's cache with its credit.
    machine = _FakeHostMachine()
    described: list[str] = []
    previous_describer = image_generation_service.set_picture_describer(
        lambda words, draws: described.append(words) or "An empty bright home kitchen, morning light.")

    def draw_twice():
        first = image_generation_service.build_generated_scene("empty bright home kitchen")
        second = image_generation_service.build_generated_scene("empty bright home kitchen")
        return first, second, image_generation_service.CACHE_DIR

    try:
        (first, second, cache_dir), drawn_here, printed = _run_with_hosts(machine, draw_twice)
    finally:
        image_generation_service.set_picture_describer(previous_describer)
    remote_list = machine.list_remote_commands()
    harness.check("the MacBook drew it once, and nothing was drawn here", len(remote_list) == 1 and not drawn_here,
                  str(remote_list) + str(drawn_here))
    harness.check("the host was sent the words and the picture writer's description, nothing else",
                  "--words 'empty bright home kitchen'" in remote_list[0]
                  and "--description 'An empty bright home kitchen, morning light'" in remote_list[0]
                  and "--kind scene" in remote_list[0], remote_list[0])
    harness.check("the host runs its own d2v and Python, with its models' folder, `~` read there",
                  remote_list[0].startswith("cd \"$HOME\"/media-vibe-studio && env HF_HUB_CACHE=\"$HOME\"/.cache/huggingface/hub "
                                            "PATH=/opt/homebrew/bin:/usr/local/bin:\"$PATH\" "
                                            "\"$HOME\"/media-vibe-studio/.venv/bin/python main.py draw-picture"),
                  remote_list[0])
    ssh_arguments = next(arguments for arguments in machine.command_list if arguments[0] == "ssh")
    harness.check("SSH never asks for a password", "BatchMode=yes" in ssh_arguments, str(ssh_arguments))
    harness.check("the picture is a file in this Mac's cache with the host model's credit",
                  Path(first.path).is_file() and Path(first.path).parent == cache_dir
                  and first.credit == KLEIN.credit, str(first))
    harness.check("the second picture of the same words is served from this Mac's cache, the host not asked again",
                  second.path == first.path and len(described) == 2, f"{second} {described}")
    harness.check("the console names the host it was drawn on", "on user@192.0.2.30" in printed, printed)


def test_a_host_command_finds_the_macs_homebrew_tools_defect():
    # Defect: the presenter's clips were made on the MacBook over SSH and failed in 8.8 s with "No such file or directory:
    # 'ffmpeg'": an SSH command's search path holds only /usr/bin:/bin:/usr/sbin:/sbin, and ffmpeg is in
    # /opt/homebrew/bin. Fix: every host command puts Homebrew's folders in front of the search path, the host's own after.
    host = config.ImageHostSettings(ssh="user@192.0.2.30", repo="~/media-vibe-studio", python="/usr/bin/python3")
    sent_list: list[list[str]] = []
    previous_runner = machine_host_service.set_command_runner(
        lambda arguments, timeout_s: sent_list.append(arguments) or subprocess.CompletedProcess(arguments, 0, "", ""))
    try:
        machine_host_service.run_main_command(host=host, argument_list=["probe"], timeout_s=5)
    finally:
        machine_host_service.set_command_runner(previous_runner)
    remote_command = sent_list[0][-1]
    harness.check("the host's command searches /opt/homebrew/bin and /usr/local/bin before its own path",
                  'env PATH=/opt/homebrew/bin:/usr/local/bin:"$PATH" /usr/bin/python3 main.py probe' in remote_command,
                  remote_command)


def test_a_host_command_reads_no_standard_input_defect():
    # Defect: a run started inside a Windows SSH session made its presenter clip on the same laptop, and its `ssh` command
    # stayed open after the clip was written, so the run waited for ever: ssh took the session's open pipe as its
    # standard input. Fix: ssh and scp run with a closed standard input, so a command that reads it sees its end at once.
    held_open_code = ("import subprocess, sys\n"
                      "sys.path.insert(0, sys.argv[1])\n"
                      "from services import machine_host_service\n"
                      "ended = machine_host_service._run_command(\n"
                      "    [sys.executable, '-c', 'import sys; print(sys.stdin.read() == \"\")'], 60)\n"
                      "print(ended.stdout.strip())\n")
    parent = subprocess.Popen([sys.executable, "-c", held_open_code, str(config.PLAYBOOK_ROOT / "src")],
                              stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)     # a pipe nobody closes
    try:
        parent.wait(timeout=60)                          # not `communicate`, which closes the pipe the test holds open
        printed = parent.stdout.read()
    except subprocess.TimeoutExpired:
        parent.kill()
        printed = "the command waited for the open standard input"
    finally:
        parent.stdin.close()
        parent.stdout.close()
    harness.check("a host command sees its standard input end at once", printed.strip() == "True", printed)


def test_a_host_command_writes_to_files_and_not_to_pipes_defect():
    # Defect: on a Windows laptop the presenter's `ssh` command to its own host stayed open after the remote command
    # had ended, whenever this program read its output through a pipe, so a run waited for ever for a finished clip.
    # Fix: ssh and scp write their output to files, which the program reads after they end.
    kind_code = ("import os, stat, sys\n"
                 "print('pipe' if stat.S_ISFIFO(os.fstat(1).st_mode) or stat.S_ISFIFO(os.fstat(2).st_mode) else 'file')\n"
                 "print('written to stderr', file=sys.stderr)\n")
    ended = machine_host_service._run_command([sys.executable, "-c", kind_code], 60)
    harness.check("a host command's output goes to a file, not a pipe", ended.stdout.strip() == "file", ended.stdout)
    harness.check("what it wrote to stderr is still given back", ended.stderr.strip() == "written to stderr", ended.stderr)


def test_the_host_may_free_its_gpu_only_when_this_machines_workers_call_it():
    machine = _FakeHostMachine()
    _run_with_hosts(machine, lambda: image_generation_service.build_generated_scene("a quiet harbour at dawn"))
    harness.check("the workers call the MacBook's LM Studio: it may unload its model for the picture",
                  "--free-gpu" in machine.list_remote_commands()[0], machine.list_remote_commands()[0])
    other = _FakeHostMachine()
    _run_with_hosts(other, lambda: image_generation_service.build_generated_scene("a quiet harbour at dusk"),
                    worker_base_url="http://192.0.2.27:1234/v1")
    harness.check("the workers call another machine: the MacBook's model is never unloaded for it",
                  "--free-gpu" not in other.list_remote_commands()[0], other.list_remote_commands()[0])


def test_a_busy_host_leaves_the_scene_out_with_its_reason_printed():
    machine = _FakeHostMachine(is_busy=True)
    refusals: list[str] = []

    def draw():
        try:
            image_generation_service.build_generated_scene("a harbour no one drew before")
        except PictureNotMadeError as refused:
            refusals.append(refused.detail)

    _, drawn_here, printed = _run_with_hosts(machine, draw)
    harness.check("the scene is left out, naming this Mac's held GPU and the host's reason",
                  len(refusals) == 1 and "another program's language model holds its GPU" in refusals[0]
                  and "busy there" in refusals[0], str(refusals))
    harness.check("one printed line says why the host did not draw it",
                  [line for line in printed.splitlines() if "not drawn there" in line] != []
                  and "busy there" in printed, printed)
    harness.check("nothing was drawn here", not drawn_here, str(drawn_here))


def test_a_scene_with_no_model_installed_says_none_is_installed():
    bare_state = MachineStateSnapshot(is_language_model_loaded=False, unused_memory_gb=19.0,
                                      installed_model_names=frozenset())
    refusals: list[str] = []

    def draw():
        try:
            image_generation_service.build_generated_scene("a laptop no model can draw", may_free_gpu=False,
                                                           may_ask_hosts=False)
        except PictureNotMadeError as refused:
            refusals.append(refused.detail)

    _run_with_hosts(_FakeHostMachine(), draw, hosts=[], state=bare_state)
    harness.check("the reason says no scene model is installed, and blames no other program's model",
                  len(refusals) == 1 and "is installed here" in refusals[0]
                  and "another program" not in refusals[0], str(refusals))


def test_a_picture_this_machine_can_draw_asks_no_host():
    machine = _FakeHostMachine()
    free_state = MachineStateSnapshot(is_language_model_loaded=False, unused_memory_gb=24.0,
                                      installed_model_names=frozenset({"iris", "sdxs"}))
    picture, drawn_here, _ = _run_with_hosts(
        machine, lambda: image_generation_service.build_generated_scene("a field of sunflowers"), state=free_state)
    harness.check("Iris drew it here on the free GPU, and no host was asked",
                  drawn_here == [("iris", "mps")] and machine.command_list == [], str(drawn_here) + str(machine.command_list))
    harness.check("with Iris's credit", "Iris" in picture.credit, picture.credit)


def test_a_made_thing_goes_to_the_host_before_the_cpu_model_and_falls_to_it_when_the_host_fails():
    machine = _FakeHostMachine()
    made, drawn_here, _ = _run_with_hosts(machine, lambda: image_generation_service.build_generated_cutout("ship lantern"))
    harness.check("the host's klein drew the cut-out, the CPU model here was never asked",
                  len(machine.list_remote_commands()) == 1 and "--kind cutout" in machine.list_remote_commands()[0]
                  and not drawn_here and Path(made.path).is_file() and "FLUX.2 klein" in made.credit,
                  str(made) + str(drawn_here))
    busy = _FakeHostMachine(is_busy=True)
    made_here, drawn_after, printed = _run_with_hosts(
        busy, lambda: image_generation_service.build_generated_cutout("brass compass"))
    harness.check("a busy host: the CPU model here draws it, as before hosts existed",
                  drawn_after and drawn_after[0] == ("sdxs", "cpu") and "SDXS" in made_here.credit,
                  str(drawn_after) + str(made_here))
    harness.check("and the host's reason is printed", "busy there" in printed, printed)


def test_no_host_set_keeps_the_scene_refused_before_the_picture_writer_is_asked():
    machine = _FakeHostMachine()
    described: list[str] = []
    previous_describer = image_generation_service.set_picture_describer(
        lambda words, draws: described.append(words) or "a described harbour")
    refusals: list[str] = []

    def draw():
        try:
            image_generation_service.build_generated_scene("a harbour at noon")
        except PictureNotMadeError as refused:
            refusals.append(refused.detail)

    try:
        _run_with_hosts(machine, draw, hosts=[])
    finally:
        image_generation_service.set_picture_describer(previous_describer)
    harness.check("refused as before, with no host and no picture writer asked",
                  len(refusals) == 1 and machine.command_list == [] and described == [],
                  str(refusals) + str(described))


def test_draw_picture_draws_by_the_run_code_with_the_callers_description_and_asks_no_other_host():
    called: list[dict] = []
    original_scene = image_generation_service.build_generated_scene

    def fake_scene(words, may_free_gpu=None, may_ask_hosts=True):
        description = image_generation_service._picture_describer(words, "scene")
        called.append({"words": words, "may_free_gpu": may_free_gpu, "may_ask_hosts": may_ask_hosts,
                       "description": description})
        return GeneratedPictureResult(path="/tmp/scene-kitchen.png", credit="Picture made by klein")

    image_generation_service.build_generated_scene = fake_scene
    printed = io.StringIO()
    try:
        with contextlib.redirect_stdout(printed):
            exit_code = draw_picture_command.cmd_draw_picture(Namespace(
                words="empty kitchen", kind="scene", description="An empty kitchen.", may_free_gpu=False, out=None))
    finally:
        image_generation_service.build_generated_scene = original_scene
    harness.check("drawn with the caller's description, the GPU left alone and no other host asked",
                  called == [{"words": "empty kitchen", "may_free_gpu": False, "may_ask_hosts": False,
                              "description": "An empty kitchen."}], str(called))
    last_line = printed.getvalue().strip().splitlines()[-1]
    harness.check("its last line is what was made, as JSON", exit_code == 0
                  and json.loads(last_line[len(picture_host_service.RESULT_PREFIX):])["credit"] == "Picture made by klein",
                  last_line)

    def refuse(words, may_free_gpu=None, may_ask_hosts=True):
        raise PictureNotMadeError(detail="no image model can draw it here now", fix="leave it out")

    image_generation_service.build_generated_scene = refuse
    refused = io.StringIO()
    try:
        with contextlib.redirect_stdout(refused):
            refused_code = draw_picture_command.cmd_draw_picture(Namespace(
                words="empty kitchen", kind="scene", description="", may_free_gpu=False, out=None))
    finally:
        image_generation_service.build_generated_scene = original_scene
    harness.check("a picture it cannot draw exits 3 with why on the last line",
                  refused_code == draw_picture_command.NOT_DRAWN_EXIT
                  and refused.getvalue().strip().splitlines()[-1] == "not drawn: no image model can draw it here now",
                  refused.getvalue())


def test_a_model_lm_studio_is_answering_with_is_named_in_use():
    listing = [{"type": "llm", "identifier": "qwen3.6-35b-a3b-mtp", "status": "generating"},
               {"type": "llm", "identifier": "small-model", "status": "idle"}]
    previous = language_model_host_service.set_command_runner(
        lambda arguments, timeout_s: subprocess.CompletedProcess(arguments, 0, json.dumps(listing), ""))
    previous_path = language_model_host_service.LMS_PATH
    language_model_host_service.LMS_PATH = Path(tempfile.mkdtemp()) / "lms"
    language_model_host_service.LMS_PATH.write_text("", encoding="utf-8")
    try:
        in_use = language_model_host_service.find_models_in_use()
    finally:
        language_model_host_service.set_command_runner(previous)
        language_model_host_service.LMS_PATH = previous_path
    harness.check("only the model answering now is in use", in_use == ["qwen3.6-35b-a3b-mtp"], str(in_use))
