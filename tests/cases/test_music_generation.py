"""New music from a description with the five music models behind `POST /v1/audio/music`: the host side. Each model runs as a
program of its own in its own Python environment; here that program is a stand-in that writes a sound, so no model is
loaded and nothing is downloaded. What a test checks is the command each model's program is given, the sound that comes
back, and why a model that cannot run here says so."""

from __future__ import annotations

import importlib.util
import json
import os
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import soundfile

from support import harness

import config
from models.music_job import MusicJobSpec
from models.server_model_errors import MusicNotMadeError
from services import music_generation_service

SAMPLE_RATE = 48000
ACE_STEP = music_generation_service.ACE_STEP_MODEL.name
MAGENTA = music_generation_service.MAGENTA_MODEL.name
HEARTMULA = music_generation_service.HEARTMULA_MODEL.name
STABLE_SMALL = music_generation_service.STABLE_AUDIO_SMALL_MODEL.name
STABLE_MEDIUM = music_generation_service.STABLE_AUDIO_MEDIUM_MODEL.name
ACE_MUSIC = music_generation_service.ACE_MUSIC_MODEL.name
# a stand-in for the `acemusic` program: it writes each call's arguments and service address as one line of its log, and
# on `run` writes a file at `-o`, or fails when its folder holds a file named `fail-run`
STAND_IN_ACEMUSIC_TEXT = """import json, os, sys
from pathlib import Path
folder = Path(__file__).parent
with open(folder / "calls.jsonl", "a", encoding="utf-8") as log:
    log.write(json.dumps({"arguments": sys.argv[1:], "host": os.environ.get("ACEMUSIC_HOST")}) + "\\n")
if sys.argv[1] == "run":
    if (folder / "fail-run").exists():
        print("out of memory", file=sys.stderr)
        sys.exit(3)
    Path(sys.argv[sys.argv.index("-o") + 1]).write_bytes(b"RIFF")
"""


class _StandInProgram:
    """Stands in for a music model's program: it writes a stereo tone as long as the command asks to the file the command
    names (`--output` or `--save_path`), or to `generated.wav` in the work folder when the command names none, or fails;
    it keeps the command, the environment and the folders it found."""

    def __init__(self,
                 return_code: int = 0,
                 error_text: str = "",
                 is_writing: bool = True) -> None:
        self.return_code = return_code
        self.error_text = error_text
        self.is_writing = is_writing
        self.command_list: list[list[str]] = []
        self.environment_list: list[dict] = []
        self.link_dict: dict[str, Path] = {}                 # the folders the work folder links to the weights, by name

    def __call__(self,
                 command: list[str],
                 environment: dict[str, str],
                 work_folder: Path) -> SimpleNamespace:
        self.command_list.append(command)
        self.environment_list.append(environment)
        for link in work_folder.rglob("*"):
            if link.is_symlink():
                self.link_dict[link.name] = link.resolve()
        if "--seconds" in command:
            seconds = float(command[command.index("--seconds") + 1])
        elif "--duration" in command:
            seconds = float(command[command.index("--duration") + 1])
        else:
            seconds = int(command[command.index("--max_audio_length_ms") + 1]) / 1000
        output_path = work_folder / "generated.wav"
        for flag in ("--output", "--save_path"):
            if flag in command:
                output_path = Path(command[command.index(flag) + 1])
        if self.is_writing:
            tone = 0.3 * np.sin(2 * np.pi * 220 * np.arange(int(SAMPLE_RATE * seconds)) / SAMPLE_RATE)
            soundfile.write(file=output_path.with_suffix(".wav") if output_path.suffix == ".mp3" else output_path,
                            data=np.stack([tone, tone], axis=1), samplerate=SAMPLE_RATE, format="WAV", subtype="PCM_16")
            if output_path.suffix == ".mp3":
                output_path.with_suffix(".wav").rename(output_path)

        return SimpleNamespace(returncode=self.return_code, stdout="", stderr=self.error_text)


class _Seams:
    """The settings, the folders of the weights and the program a test replaces, put back by `restore`."""

    def __init__(self,
                 program: _StandInProgram,
                 directory: str = "/models/program",
                 python: str = "/models/program/.venv/bin/python") -> None:
        self.saved_music = config.settings.music
        self.saved_program = music_generation_service._run_music_program
        self.saved_finder = music_generation_service._find_checkpoint_dir
        self.saved_hub_environment_builder = music_generation_service._build_hub_environment
        self.weights_root = Path(tempfile.mkdtemp())
        program_settings = config.MusicProgramSettings(directory=directory, python=python)
        config.settings.music = config.MusicSettings(ace_step=program_settings, magenta_rt=program_settings,
                                                     heartmula=program_settings, stable_audio=program_settings,
                                                     ace_music=program_settings)
        music_generation_service._run_music_program = program
        music_generation_service._find_checkpoint_dir = self._find_weights
        music_generation_service._build_hub_environment = lambda model: {"HF_HUB_CACHE": str(self.weights_root)}

    def _find_weights(self,
                      repository: str,
                      file_patterns: tuple[str, ...]) -> Path:
        weights_dir = self.weights_root / repository.replace("/", "--")
        weights_dir.mkdir(exist_ok=True)
        (weights_dir / "config.json").write_text("{}", encoding="utf-8")

        return weights_dir

    def find_weights_dir(self,
                         repository: str) -> Path:
        return (self.weights_root / repository.replace("/", "--")).resolve()

    def restore(self) -> None:
        config.settings.music = self.saved_music
        music_generation_service._run_music_program = self.saved_program
        music_generation_service._find_checkpoint_dir = self.saved_finder
        music_generation_service._build_hub_environment = self.saved_hub_environment_builder


def _make(model: str,
          description: str = "calm piano",
          seconds: float = 12.5,
          program: _StandInProgram | None = None) -> tuple[_StandInProgram, _Seams, np.ndarray, int]:
    """Make music with `model` through a stand-in program: give me the program, the seams (restored), the samples and the rate."""

    program = program or _StandInProgram()
    seams = _Seams(program=program)
    try:
        samples, rate = music_generation_service.make_music(model=model, description=description, seconds=seconds)
    finally:
        seams.restore()

    return program, seams, samples, rate


def test_a_music_request_that_names_no_model_is_made_by_stable_audio_small_not_by_ace_step_defect():
    # Defect: a music request with no model went to ACE-Step 1.5, which holds up to 30.9 GB while it works and restarted
    # the owner's 32 GB Mac. Fix: Stable Audio 3 small-music, which held 4.04 GB there, is first in the list, the default.
    first_model = music_generation_service.MUSIC_MODEL_LIST[0]
    harness.check("the server's default music model is Stable Audio 3 small-music", first_model.name == STABLE_SMALL,
                  first_model.name)


def test_acestep_is_run_by_its_entry_script_in_its_own_python_on_the_weights_of_the_models_folder_with_no_network():
    program, seams, samples, rate = _make(model=ACE_STEP)
    command = program.command_list[0]
    harness.check("the program is ACE-Step's own Python running this program's entry script",
                  command[0] == "/models/program/.venv/bin/python"
                  and Path(command[1]) == music_generation_service.ACE_STEP_ENTRY_PATH and Path(command[1]).is_file(),
                  str(command))
    harness.check("it is given ACE-Step's folder, the description and the length",
                  command[command.index("--acestep-dir") + 1] == "/models/program"
                  and command[command.index("--description") + 1] == "calm piano"
                  and float(command[command.index("--seconds") + 1]) == 12.5, str(command))
    harness.check("its `checkpoints` folder is the weights in the models folder",
                  program.link_dict["checkpoints"] == seams.find_weights_dir("ACE-Step/Ace-Step1.5"), str(program.link_dict))
    harness.check("it may not reach the network", program.environment_list[0]["HF_HUB_OFFLINE"] == "1"
                  and program.environment_list[0]["TRANSFORMERS_OFFLINE"] == "1", str(program.environment_list[0]))
    harness.check("the music is stereo at the model's rate and as long as asked",
                  rate == SAMPLE_RATE and samples.shape == (int(12.5 * SAMPLE_RATE), 2) and samples.dtype == np.float32,
                  str((rate, samples.shape, samples.dtype)))


def test_acestep_music_shorter_than_its_shortest_is_made_at_that_length_and_cut_to_the_length_asked():
    program, _, samples, rate = _make(model=ACE_STEP, seconds=3.0)
    command = program.command_list[0]
    harness.check("ACE-Step is asked for its shortest piece",
                  float(command[command.index("--seconds") + 1]) == music_generation_service.MIN_SECONDS, str(command))
    harness.check("the answer is cut to the 3 seconds asked for", len(samples) == 3 * rate, str(len(samples)))


def test_the_python_of_a_programs_environment_is_found_in_its_folder_when_the_settings_name_none():
    program = _StandInProgram()
    seams = _Seams(program=program, directory="/models/ace-step", python="")
    try:
        music_generation_service.make_music(model=ACE_STEP, description="calm piano", seconds=10)
    finally:
        seams.restore()
    harness.check("the Python is the one in the folder's own `.venv`",
                  program.command_list[0][0] == "/models/ace-step/.venv/bin/python", str(program.command_list[0]))


def test_magenta_is_run_by_its_mrt_command_with_the_small_model_and_the_sound_it_writes_is_found_in_the_work_folder():
    program, _, samples, rate = _make(model=MAGENTA, seconds=8)
    command = program.command_list[0]
    harness.check("the command is `mrt mlx generate` of Magenta's environment with the prompt, the length and mrt2_small",
                  command[:3] == ["/models/program/.venv/bin/mrt", "mlx", "generate"]
                  and command[command.index("--prompt") + 1] == "calm piano"
                  and float(command[command.index("--duration") + 1]) == 8
                  and command[command.index("--model") + 1] == "mrt2_small", str(command))
    harness.check("the sound it wrote under a name of its own is the music", len(samples) == 8 * rate, str(len(samples)))


def test_heartmula_is_run_by_heartlibs_script_on_a_ckpt_folder_holding_its_two_models_with_the_description_as_tags():
    program, seams, samples, rate = _make(model=HEARTMULA, description="calm, warm piano", seconds=20)
    command = program.command_list[0]
    harness.check("the command is heartlib's script in HeartMuLa's Python",
                  command[0] == "/models/program/.venv/bin/python"
                  and command[1] == "/models/program/examples/run_music_generation.py", str(command))
    harness.check("the length is given in milliseconds and the version is 3B",
                  command[command.index("--max_audio_length_ms") + 1] == "20000"
                  and command[command.index("--version") + 1] == "3B", str(command))
    harness.check("the `ckpt` folder holds the music model and the decoder of the models folder",
                  program.link_dict["HeartMuLa-oss-3B"] == seams.find_weights_dir("HeartMuLa/HeartMuLa-oss-3B-happy-new-year")
                  and program.link_dict["HeartCodec-oss"] == seams.find_weights_dir("HeartMuLa/HeartCodec-oss-20260123"),
                  str(program.link_dict))
    harness.check("the sound comes back as long as asked", len(samples) == 20 * rate, str(len(samples)))


def test_stable_audio_small_and_medium_are_run_by_the_entry_script_with_their_own_model_key():
    for model, key in ((STABLE_SMALL, "small-music"), (STABLE_MEDIUM, "medium")):
        program, _, samples, rate = _make(model=model, seconds=30)
        command = program.command_list[0]
        harness.check(f"{model} runs the entry script of Stable Audio with the key {key!r}",
                      Path(command[1]) == music_generation_service.STABLE_AUDIO_ENTRY_PATH and Path(command[1]).is_file()
                      and command[command.index("--model-key") + 1] == key, str(command))
        harness.check(f"{model} gives 30 seconds of sound", len(samples) == 30 * rate, str(len(samples)))


def test_stable_audio_small_puts_its_ending_past_the_length_asked_defect():
    # Defect: the model ends its piece at the length it is asked for, so a track of 120 seconds faded to silence over its
    # last 17 seconds and had to be cut by hand. Fix: it is asked for a longer piece, and the track is cut to the length asked.
    program, _, samples, rate = _make(model=STABLE_SMALL, seconds=100)
    command = program.command_list[0]
    asked_seconds = float(command[command.index("--seconds") + 1])
    harness.check("the model is asked for the ending's seconds more",
                  asked_seconds == 100 + music_generation_service.STABLE_AUDIO_ENDING_S, str(command))
    harness.check("the track lasts the length asked", len(samples) == 100 * rate, str(len(samples)))


def test_ace_music_is_run_by_its_entry_script_on_the_acemusic_program_and_the_weights_of_the_models_folder():
    program, seams, samples, rate = _make(model=ACE_MUSIC, seconds=45)
    command = program.command_list[0]
    acemusic_name = "acemusic.exe" if os.name == "nt" else "acemusic"
    harness.check("the server's own Python runs this program's entry script for ACE Music",
                  command[0] == sys.executable
                  and Path(command[1]) == music_generation_service.ACE_MUSIC_ENTRY_PATH and Path(command[1]).is_file(),
                  str(command))
    harness.check("it is given the `acemusic` program of the folder the settings name",
                  command[command.index("--acemusic") + 1] == str(Path("/models/program") / acemusic_name), str(command))
    harness.check("its models folder is the weights in the models folder",
                  Path(command[command.index("--models") + 1]).resolve()
                  == seams.find_weights_dir("ACE-Music/ACE-Music-V1-Flash"), str(command))
    harness.check("it is given the description and the length",
                  command[command.index("--description") + 1] == "calm piano"
                  and float(command[command.index("--seconds") + 1]) == 45, str(command))
    harness.check("it may not reach the network", program.environment_list[0]["HF_HUB_OFFLINE"] == "1",
                  str(program.environment_list[0]))
    harness.check("the music comes back as long as asked", len(samples) == 45 * rate, str(len(samples)))


def _load_acemusic_entry():
    spec = importlib.util.spec_from_file_location("acemusic_entry", music_generation_service.ACE_MUSIC_ENTRY_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    return module


def _write_stand_in_acemusic(folder: Path) -> Path:
    """Give me a stand-in `acemusic` program in `folder` that this machine can start by its path."""

    script_path = folder / "stand_in_acemusic.py"
    script_path.write_text(STAND_IN_ACEMUSIC_TEXT, encoding="utf-8")
    if os.name == "nt":
        program_path = folder / "acemusic.cmd"
        program_path.write_text(f'@"{sys.executable}" "{script_path}" %*\n', encoding="utf-8")

        return program_path
    program_path = folder / "acemusic"
    program_path.write_text(f'#!/bin/sh\nexec "{sys.executable}" "{script_path}" "$@"\n', encoding="utf-8")
    program_path.chmod(0o755)

    return program_path


def _run_acemusic_entry(folder: Path) -> tuple[int, list[dict], Path]:
    """Run the ACE Music entry script on a stand-in `acemusic` in `folder`: give me its exit code, the stand-in's calls in
    order and the file it was asked to write."""

    entry = _load_acemusic_entry()
    program_path = _write_stand_in_acemusic(folder=folder)
    output_path = folder / "music.wav"
    saved_argv = sys.argv
    sys.argv = ["acemusic_entry.py", "--acemusic", str(program_path), "--models", str(folder / "weights"),
                "--description", "calm piano", "--seconds", "30", "--output", str(output_path)]
    try:
        exit_code = entry.main()
    finally:
        sys.argv = saved_argv
    call_text = (folder / "calls.jsonl").read_text(encoding="utf-8")
    call_list = [json.loads(line) for line in call_text.splitlines()]

    return exit_code, call_list, output_path


def test_the_ace_music_entry_starts_the_service_on_the_models_folder_makes_the_piece_and_stops_the_service():
    folder = Path(tempfile.mkdtemp())
    exit_code, call_list, output_path = _run_acemusic_entry(folder=folder)
    step_list = [call["arguments"][:2] for call in call_list]
    harness.check("it ends well and the piece is written", exit_code == 0 and output_path.is_file(), str(exit_code))
    harness.check("it starts the service, makes one piece, then stops the service, which frees the model's memory",
                  step_list == [["service", "start"], ["run", "--quiet"], ["service", "stop"]], str(step_list))
    start_arguments, run_arguments = call_list[0]["arguments"], call_list[1]["arguments"]
    harness.check("the service reads the weights from the models folder given",
                  start_arguments[start_arguments.index("--models") + 1] == str(folder / "weights"), str(start_arguments))
    harness.check("all three calls reach the one service it started, on the port it chose",
                  len({call["host"] for call in call_list}) == 1
                  and call_list[0]["host"].endswith(":" + start_arguments[start_arguments.index("--port") + 1]),
                  str(call_list))
    harness.check("the piece is instrumental, as long as asked, from the description, written as WAV",
                  run_arguments[run_arguments.index("--lyrics") + 1] == "[Instrumental]"
                  and run_arguments[run_arguments.index("--duration") + 1] == "30"
                  and run_arguments[-1] == "calm piano" and run_arguments[run_arguments.index("--format") + 1] == "wav",
                  str(run_arguments))


def test_the_ace_music_entry_stops_the_service_when_the_piece_fails_and_ends_with_an_error():
    folder = Path(tempfile.mkdtemp())
    (folder / "fail-run").write_text("", encoding="utf-8")
    exit_code, call_list, output_path = _run_acemusic_entry(folder=folder)
    harness.check("it ends with an error and writes no piece", exit_code != 0 and not output_path.exists(), str(exit_code))
    harness.check("the service is stopped all the same", call_list[-1]["arguments"] == ["service", "stop"], str(call_list))


def test_a_music_job_says_the_command_and_where_the_program_writes_its_sound_and_magenta_writes_to_a_name_of_its_own():
    seams = _Seams(program=_StandInProgram())
    try:
        work_folder = Path(tempfile.mkdtemp())
        stable_job = music_generation_service._build_job(model=STABLE_SMALL, description="calm piano", seconds=30,
                                                         work_folder=work_folder)
        magenta_job = music_generation_service._build_job(model=MAGENTA, description="calm piano", seconds=30,
                                                          work_folder=work_folder)
    finally:
        seams.restore()
    harness.check("the job is a MusicJobSpec", isinstance(stable_job, MusicJobSpec) and isinstance(magenta_job, MusicJobSpec),
                  str((stable_job, magenta_job)))
    harness.check("Stable Audio's job names the file its entry script writes", stable_job.output_path == work_folder / "music.wav"
                  and str(stable_job.output_path) in stable_job.command, str(stable_job))
    harness.check("Magenta's job names no file: its command picks the name", magenta_job.output_path is None, str(magenta_job))


def test_a_request_the_model_cannot_make_is_refused_before_its_program_starts():
    program = _StandInProgram()
    seams = _Seams(program=program)
    longest = music_generation_service.MAX_SECONDS_DICT[ACE_STEP]
    try:
        for name, model, description, seconds, wanted in (("an empty description", ACE_STEP, "  ", 5, "description"),
                                                          ("no length", ACE_STEP, "calm piano", 0, "seconds"),
                                                          ("a length past the longest", ACE_STEP, "calm piano", longest + 1,
                                                           "seconds"),
                                                          ("a model that makes no music", "musicgen-small", "calm piano", 5,
                                                           "'musicgen-small'")):
            try:
                music_generation_service.make_music(model=model, description=description, seconds=seconds)
                harness.check(f"{name} is refused", False, "it was made")
            except ValueError as refused:
                harness.check(f"{name} is refused saying {wanted!r}", wanted in str(refused), str(refused))
        harness.check("a model that makes longer pieces takes a length the other refuses",
                      music_generation_service.MAX_SECONDS_DICT[STABLE_MEDIUM] > longest)
    finally:
        seams.restore()
    harness.check("no program was started", program.command_list == [], str(program.command_list))


def test_a_model_with_no_program_folder_in_the_settings_is_told_which_setting_to_make():
    program = _StandInProgram()
    seams = _Seams(program=program, directory="")
    try:
        music_generation_service.make_music(model=HEARTMULA, description="calm piano", seconds=5)
        harness.check("the request is refused", False, "it was made")
    except MusicNotMadeError as refused:
        harness.check("the message names the setting", "music.heartmula.directory" in str(refused), str(refused))
    finally:
        seams.restore()
    harness.check("no program was started", program.command_list == [], str(program.command_list))


def test_a_program_that_fails_or_writes_no_sound_is_a_music_not_made_error_with_the_last_line_it_printed():
    for name, program, wanted in (("a program that ends with an error",
                                   _StandInProgram(return_code=1, error_text="loading\nRuntimeError: out of memory", is_writing=False),
                                   "RuntimeError: out of memory"),
                                  ("a program that ends well and writes nothing", _StandInProgram(is_writing=False),
                                   "wrote no sound")):
        seams = _Seams(program=program)
        try:
            music_generation_service.make_music(model=ACE_STEP, description="calm piano", seconds=5)
            harness.check(f"{name} is refused", False, "it was made")
        except MusicNotMadeError as refused:
            harness.check(f"{name} says {wanted!r}", wanted in str(refused), str(refused))
        finally:
            seams.restore()


def test_a_model_this_machine_cannot_run_says_why_in_plain_words_and_one_it_can_run_says_nothing():
    program_settings = config.MusicProgramSettings(directory="/models/program")
    saved = config.settings.music
    config.settings.music = config.MusicSettings(ace_step=program_settings, magenta_rt=program_settings,
                                                 heartmula=program_settings, stable_audio=program_settings,
                                                 ace_music=program_settings)
    try:
        reason = {(model, backend): music_generation_service.find_unavailable_reason(model=model, backend=backend)
                  for model in music_generation_service.MAX_SECONDS_DICT for backend in ("mlx", "cuda", "cpu")}
        config.settings.music = config.MusicSettings()
        no_program_reason = music_generation_service.find_unavailable_reason(model=ACE_STEP, backend="mlx")
        no_ace_music_reason = music_generation_service.find_unavailable_reason(model=ACE_MUSIC, backend="cuda")
    finally:
        config.settings.music = saved
    harness.check("ACE-Step, Stable Audio small and ACE Music run on every chip: the `acemusic` program picks its own way",
                  all(reason[(model, backend)] is None for model in (ACE_STEP, STABLE_SMALL, ACE_MUSIC)
                      for backend in ("mlx", "cuda", "cpu")), str(reason))
    harness.check("ACE Music with no program folder says which setting to make",
                  "music.aceMusic.directory" in no_ace_music_reason, str(no_ace_music_reason))
    harness.check("Magenta needs the Apple chip", reason[(MAGENTA, "mlx")] is None
                  and "Apple silicon" in reason[(MAGENTA, "cuda")] and reason[(MAGENTA, "cpu")] is not None, str(reason))
    harness.check("HeartMuLa and Stable Audio medium need an NVIDIA card",
                  all(reason[(model, "cuda")] is None and "NVIDIA graphics card" in reason[(model, "mlx")]
                      and reason[(model, "cpu")] is not None for model in (HEARTMULA, STABLE_MEDIUM)), str(reason))
    harness.check("a model with no program folder in the settings says which setting to make",
                  "music.aceStep.directory" in no_program_reason, str(no_program_reason))


def test_every_music_model_has_a_licence_with_its_conditions_and_credit_and_none_is_non_commercial():
    model_list = music_generation_service.MUSIC_MODEL_LIST
    harness.check("the six models are listed under the names a request takes",
                  [model.name for model in model_list] == [STABLE_SMALL, ACE_STEP, MAGENTA, HEARTMULA, STABLE_MEDIUM,
                                                           ACE_MUSIC],
                  str([model.name for model in model_list]))
    harness.check("every one is the music kind with a licence, a repository and a longest piece",
                  all(model.kind == "music" and model.licence and model.repository
                      and model.name in music_generation_service.MAX_SECONDS_DICT for model in model_list))
    harness.check("none has weights for non-commercial use only", not any("NC" in model.licence for model in model_list),
                  str([model.licence for model in model_list]))
    harness.check("ACE-Step is MIT with no conditions", music_generation_service.ACE_STEP_MODEL.licence == "MIT"
                  and music_generation_service.ACE_STEP_MODEL.conditions == "")
    harness.check("Magenta needs its credit line", "CC BY 4.0" in music_generation_service.MAGENTA_MODEL.credit_line)
    harness.check("both Stable Audio models carry the revenue limit, the credit and the gate",
                  all("USD 1,000,000" in model.conditions and model.credit_line == "Powered by Stability AI" and model.is_gated
                      for model in (music_generation_service.STABLE_AUDIO_SMALL_MODEL,
                                    music_generation_service.STABLE_AUDIO_MEDIUM_MODEL)))
    ace_music = music_generation_service.ACE_MUSIC_MODEL
    harness.check("ACE Music carries its revenue limit, the licence a music service for others needs, and its credit",
                  ace_music.licence == "ACE Music v1 Flash Community License" and "USD 500,000" in ace_music.conditions
                  and "music generation" in ace_music.conditions
                  and ace_music.credit_line == "ACE Music (https://acemusic.ai)", str(ace_music))
    harness.check("ACE Music fetches the files `acemusic download` picks for an 8 GB card",
                  ace_music.file_patterns == ("lm-int4/*", "dit/*", "decoder/*"), str(ace_music.file_patterns))
    harness.check("HeartMuLa fetches its decoder with it",
                  music_generation_service.HEARTMULA_MODEL.helper_repository_list[0][0] == "HeartMuLa/HeartCodec-oss-20260123")
