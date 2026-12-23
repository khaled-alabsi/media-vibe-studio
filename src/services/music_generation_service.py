"""Make new music from a description with a model that allows commercial use: the host side of `POST /v1/audio/music`, run by
`mvs serve-models`. The music is new, made for the request, so a video can have music in the spirit of a film or a play
without copying its music. The request's `model` picks one of six:

- ACE-Step 1.5 (MIT), run here from `ace-step-1.5`: the 2B turbo model, instrumental, in its own Python environment.
- Magenta RealTime 2 small (CC BY 4.0, a credit line), on Apple's MLX only.
- HeartMuLa 3B (Apache 2.0), which its program documents for an NVIDIA graphics card only.
- Stable Audio 3 small-music and medium (Stability AI Community License: free commercial use under USD 1,000,000 a year,
  registration and "Powered by Stability AI"), medium on an NVIDIA card with Flash Attention only.
- ACE Music V1 Flash (ACE Music v1 Flash Community License: free commercial use under USD 500,000 of revenue, the credit
  "ACE Music" with its link, and a music-making service for others needs ACE Music's own licence), run by its `acemusic`
  program, which keeps its own environment.

Each model runs as a program of its own in the Python environment its folder holds (`music.<model>.directory` in the
settings), so its pinned packages never meet this program's, and its memory is freed when the piece is done. The weights are
read from the Hugging Face cache of the models folder, which `mvs setup-model-server` fills; the program may not reach the
network. A model this machine cannot run (the wrong graphics chip, no program folder in the settings) is listed as
unavailable with the reason, and a request for it is refused with HTTP 503.

Only ACE-Step has been run on the owner's Mac. The `acemusic` program made songs on the owner's PC with the files it
downloaded itself; its run through this server and the programs of the other four were written from their published
instructions and have not been run here.
"""

from __future__ import annotations

import importlib
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import soundfile

import config  # first: it points the Hugging Face cache at the repository's models folder
from models.music_job import MusicJobSpec
from models.server_model_errors import MusicNotMadeError
from models.server_model_spec import ServerModelSpec
from services import models_folder_service

__all__ = ["ACE_MUSIC_MODEL", "ACE_STEP_MODEL", "HEARTMULA_MODEL", "MAGENTA_MODEL", "MAX_SECONDS_DICT", "MUSIC_MODEL_LIST",
           "STABLE_AUDIO_MEDIUM_MODEL", "STABLE_AUDIO_SMALL_MODEL", "find_unavailable_reason", "make_music"]

ACE_STEP_MODEL = ServerModelSpec(
    kind="music", name="ace-step-1.5", repository="ACE-Step/Ace-Step1.5",
    # the 2B turbo model, its decoder and its text reader; the language model (3.5 GB) is not used for instrumental music
    file_patterns=("config.json", "acestep-v15-turbo/*", "vae/*", "Qwen3-Embedding-0.6B/*"),
    does="Makes up to 30 seconds of new instrumental music from a description of its style and mood (the model itself "
         "makes up to 10 minutes); about 20 s of work for a 10 s piece on the owner's Mac, after loading the model from "
         "the disk, which took 3 minutes the first time",
    full_name="ACE-Step 1.5 (2B turbo)", maker="ACE-Music (ACE-Step)", licence="MIT", memory_gb=30.9, seconds_per_item=20)
MAGENTA_MODEL = ServerModelSpec(
    kind="music", name="magenta-realtime-2-small", repository="google/magenta-realtime-2",
    file_patterns=("models/mrt2_small/*", "resources/*"),
    does="Makes new, mostly instrumental music from a style description on Apple's MLX; its small model (230 million "
         "parameters) is meant to run in real time on any Mac with Apple silicon",
    full_name="Magenta RealTime 2 small (230 million parameters, MLX export)", maker="Google (Magenta)",
    licence="CC BY 4.0 (the weights); Apache 2.0 (the code)", conditions="the music needs a credit line",
    credit_line="Music made with Magenta RealTime 2 by Google, CC BY 4.0")
HEARTMULA_MODEL = ServerModelSpec(
    kind="music", name="heartmula-3b", repository="HeartMuLa/HeartMuLa-oss-3B-happy-new-year",
    file_patterns=("*.json", "*.safetensors"),
    does="Makes songs of up to 4 minutes from lyrics and style tags (here instrumental, from a description); its program "
         "documents an NVIDIA graphics card only, and the two models take 22.4 GB",
    helper_repository_list=(("HeartMuLa/HeartCodec-oss-20260123", ("*.json", "*.safetensors")),),
    full_name="HeartMuLa 3B (with the HeartCodec decoder)", maker="HeartMuLa", licence="Apache 2.0")
STABLE_AUDIO_FILE_PATTERNS = ("LICENSE.md", "LICENSE_GEMMA.md", "NOTICE", "model.safetensors", "model_config.json",
                              "t5gemma-b-b-ul2/*")
STABLE_AUDIO_CONDITIONS = ("free commercial use only while you and your affiliates stay under USD 1,000,000 a year in "
                           "revenue; register with Stability AI; the model may not train another foundation model; "
                           "the weights are gated and also come under the Gemma Terms of Use")
STABLE_AUDIO_CREDIT = "Powered by Stability AI"
STABLE_AUDIO_SMALL_MODEL = ServerModelSpec(
    kind="music", name="stable-audio-3-small-music", repository="stabilityai/stable-audio-3-small-music",
    file_patterns=STABLE_AUDIO_FILE_PATTERNS,
    does="Makes up to 2 minutes of new instrumental music from a description; on the owner's MacBook Pro M1 Pro 32 GB a 30 s "
         "piece took 2.5 s after a 40.7 s load, holding at most 4.04 GB (bench-lab experiments/music-models)",
    full_name="Stable Audio 3 small-music", maker="Stability AI", licence="Stability AI Community License",
    conditions=STABLE_AUDIO_CONDITIONS, credit_line=STABLE_AUDIO_CREDIT, is_gated=True, memory_gb=4.04,
    seconds_per_item=2.5)
STABLE_AUDIO_MEDIUM_MODEL = ServerModelSpec(
    kind="music", name="stable-audio-3-medium", repository="stabilityai/stable-audio-3-medium",
    file_patterns=STABLE_AUDIO_FILE_PATTERNS,
    does="Makes up to 6 minutes 20 seconds of new instrumental music from a description; it needs an NVIDIA graphics card "
         "with Flash Attention",
    full_name="Stable Audio 3 medium", maker="Stability AI", licence="Stability AI Community License",
    conditions=STABLE_AUDIO_CONDITIONS, credit_line=STABLE_AUDIO_CREDIT, is_gated=True)
# what the licence on ACE Music V1 Flash's model card asks beyond its name
ACE_MUSIC_CONDITIONS = ("free commercial use only while revenue stays under USD 500,000; the work shows the credit "
                        "\"ACE Music\" linked to https://acemusic.ai; a service whose main purpose is music generation for "
                        "others needs ACE Music's own licence")
ACE_MUSIC_MODEL = ServerModelSpec(
    kind="music", name="ace-music-v1-flash", repository="ACE-Music/ACE-Music-V1-Flash",
    # the files `acemusic download` picked on the owner's PC for its 8 GB card: the language model at 4 bits, the music
    # model and its decoder (8.6 GB)
    file_patterns=("lm-int4/*", "dit/*", "decoder/*"),
    does="Makes songs and instrumental music from a description (here instrumental, up to 75 seconds); on the owner's PC "
         "with an RTX 3070 Ti 8 GB a 30 s instrumental took 12.1 s and a 75 s sung song 33.2 s",
    full_name="ACE Music V1 Flash (language model at 4 bits)", maker="ACE Music",
    licence="ACE Music v1 Flash Community License", conditions=ACE_MUSIC_CONDITIONS,
    credit_line="ACE Music (https://acemusic.ai)",
    seconds_per_item=12.1)                    # a 30 s instrumental on the PC (bench-lab experiments/music-models/records.jsonl)
# the first is the default of a request that names no model: Stable Audio 3 small-music, since ACE-Step 1.5 holds up to
# 30.9 GB while it works and restarted the owner's 32 GB Mac
MUSIC_MODEL_LIST = [STABLE_AUDIO_SMALL_MODEL, ACE_STEP_MODEL, MAGENTA_MODEL, HEARTMULA_MODEL, STABLE_AUDIO_MEDIUM_MODEL,
                    ACE_MUSIC_MODEL]

# the longest piece this server makes with each model: ACE-Step's own limit is 10 minutes, but only a 10 second piece has been
# measured here, and a video loops its music under its voice; ACE Music's is the longest piece made on the owner's PC (bench-lab
# experiments/music-models: a 75 s song), its program's own limit being 600 s; the others are the limits their cards give
MAX_SECONDS_DICT = {ACE_STEP_MODEL.name: 30, MAGENTA_MODEL.name: 30, HEARTMULA_MODEL.name: 240,
                    STABLE_AUDIO_SMALL_MODEL.name: 120, STABLE_AUDIO_MEDIUM_MODEL.name: 380, ACE_MUSIC_MODEL.name: 75}
MIN_SECONDS = 10.0                            # ACE-Step makes 10 seconds at the least; a shorter piece is made at 10 and cut
ACE_STEP_ENTRY_PATH = config.PLAYBOOK_ROOT / "model_server" / "acestep_entry.py"
STABLE_AUDIO_ENTRY_PATH = config.PLAYBOOK_ROOT / "model_server" / "stable_audio_entry.py"
ACE_MUSIC_ENTRY_PATH = config.PLAYBOOK_ROOT / "model_server" / "acemusic_entry.py"
ACE_MUSIC_PROGRAM_NAME = "acemusic.exe" if os.name == "nt" else "acemusic"   # the program its one-line install puts in its folder
STABLE_AUDIO_KEY_DICT = {STABLE_AUDIO_SMALL_MODEL.name: "small-music", STABLE_AUDIO_MEDIUM_MODEL.name: "medium"}
# the small model ends its piece at the length it is asked for: 120 s asked faded over the last 17 s, 150 s asked gave 120 s with no
# fade (measured on the Dell, 2026-12-22), so it is asked for this much more and the piece is cut to the length wanted
STABLE_AUDIO_ENDING_S = 30
MUSIC_TIMEOUT_S = 1800                        # ACE-Step's first start from a cold disk took 3 minutes
SOUND_SUFFIX_LIST = (".wav", ".flac", ".mp3")  # what a program that picks its own file name may write
NVIDIA_BACKEND = "cuda"
APPLE_BACKEND = "mlx"


def _find_program_settings(model: str) -> tuple[config.MusicProgramSettings, str]:
    """Give me the settings of the program that runs `model` and the name of its place in the settings file."""

    if model == ACE_STEP_MODEL.name:
        return config.settings.music.ace_step, "music.aceStep.directory"
    if model == MAGENTA_MODEL.name:
        return config.settings.music.magenta_rt, "music.magentaRt.directory"
    if model == HEARTMULA_MODEL.name:
        return config.settings.music.heartmula, "music.heartmula.directory"
    if model == ACE_MUSIC_MODEL.name:
        return config.settings.music.ace_music, "music.aceMusic.directory"

    return config.settings.music.stable_audio, "music.stableAudio.directory"


def _find_python(program: config.MusicProgramSettings) -> Path:
    if program.python:
        return Path(program.python)
    environment_folder = Path(program.directory) / ".venv"

    return environment_folder / "Scripts" / "python.exe" if os.name == "nt" else environment_folder / "bin" / "python"


def find_unavailable_reason(model: str,
                            backend: str) -> str | None:
    """Give me why `model` cannot run on this machine, in plain words, or None when it can: a graphics chip its program does
    not support (`backend` is `mlx`, `cuda` or `cpu`), or a program folder the settings do not name."""

    if model == MAGENTA_MODEL.name and backend != APPLE_BACKEND:
        return "needs a Mac with Apple silicon: Magenta RealTime runs on Apple's MLX"
    if model == HEARTMULA_MODEL.name and backend != NVIDIA_BACKEND:
        return "needs an NVIDIA graphics card: HeartMuLa's program documents CUDA only"
    if model == STABLE_AUDIO_MEDIUM_MODEL.name and backend != NVIDIA_BACKEND:
        return "needs an NVIDIA graphics card with Flash Attention: Stable Audio 3 medium runs only there"
    program, setting_name = _find_program_settings(model=model)
    if not program.directory:
        return f"its program is not set up: name its folder in `{setting_name}` in playbook.local.json"

    return None


def _find_checkpoint_dir(repository: str,
                         file_patterns: tuple[str, ...]) -> Path:
    """Give me the folder of `repository` in the models folders; MusicNotMadeError when it is not there."""

    # host side only: the package comes with the model server's requirements
    not_found_error = importlib.import_module("huggingface_hub.errors").LocalEntryNotFoundError
    try:
        return models_folder_service.find_snapshot_dir(repository=repository, file_patterns=file_patterns)
    except not_found_error as missing:
        raise MusicNotMadeError(f"the weights of {repository} are not in the models folder: install them with "
                                f"`mvs setup-model-server`") from missing


def _build_hub_environment(model: ServerModelSpec) -> dict[str, str]:
    """Give me the setting that points a program, which finds `model`'s weights by name, at the models folder that holds
    them; MusicNotMadeError when no models folder does."""

    # host side only: the package comes with the model server's requirements
    not_found_error = importlib.import_module("huggingface_hub.errors").LocalEntryNotFoundError
    try:
        cache_dir = models_folder_service.find_hub_cache_dir(repository=model.repository, file_patterns=model.file_patterns)
    except not_found_error as missing:
        raise MusicNotMadeError(f"the weights of {model.repository} are not in the models folder: install them with "
                                f"`mvs setup-model-server`") from missing

    return {"HF_HUB_CACHE": str(cache_dir)}


def _run_music_program(command: list[str],
                       environment: dict[str, str],
                       work_folder: Path) -> subprocess.CompletedProcess:
    """Run a music model's own program in `work_folder` and wait for it."""

    try:
        return subprocess.run(command, env=environment, cwd=work_folder, capture_output=True, text=True, timeout=MUSIC_TIMEOUT_S)
    except subprocess.TimeoutExpired as late:
        raise MusicNotMadeError(f"the music program ran for more than {MUSIC_TIMEOUT_S} s and was stopped") from late


def _connect_checkpoints(link_path: Path,
                         checkpoint_dir: Path) -> None:
    """Make `link_path` a folder that shows the weights in `checkpoint_dir`, without copying them."""

    link_path.parent.mkdir(parents=True, exist_ok=True)
    if os.name == "nt":
        # Windows refuses a symbolic link to an account without a special right; a folder junction needs none
        junction = subprocess.run(["cmd", "/c", "mklink", "/J", str(link_path), str(checkpoint_dir)], capture_output=True, text=True)
        if junction.returncode != 0:
            raise MusicNotMadeError(f"Windows could not link the weights folder {checkpoint_dir} into {link_path}: "
                                    f"{junction.stdout.strip()} {junction.stderr.strip()}")
        return

    link_path.symlink_to(checkpoint_dir, target_is_directory=True)


def _build_ace_step_job(description: str,
                        seconds: float,
                        work_folder: Path) -> MusicJobSpec:
    """Give me the run of ACE-Step: its entry script in its own Python, on a folder whose `checkpoints` is the weights of
    the models folder."""

    program, _ = _find_program_settings(model=ACE_STEP_MODEL.name)
    project_root = work_folder / "ace-step"
    _connect_checkpoints(link_path=project_root / "checkpoints",
                         checkpoint_dir=_find_checkpoint_dir(repository=ACE_STEP_MODEL.repository,
                                                             file_patterns=ACE_STEP_MODEL.file_patterns))
    output_path = work_folder / "music.wav"
    command = [str(_find_python(program=program)), str(ACE_STEP_ENTRY_PATH), "--acestep-dir", program.directory,
               "--project-root", str(project_root), "--description", description,
               "--seconds", f"{max(seconds, MIN_SECONDS):g}", "--output", str(output_path)]

    return MusicJobSpec(command=command, output_path=output_path, environment={})


def _build_magenta_job(description: str,
                       seconds: float,
                       work_folder: Path) -> MusicJobSpec:
    """Give me the run of Magenta RealTime 2 small through its `mrt` command, which writes its own file in the work folder."""

    program, _ = _find_program_settings(model=MAGENTA_MODEL.name)
    command = [str(_find_python(program=program).parent / "mrt"), "mlx", "generate", "--prompt", description,
               "--duration", f"{seconds:g}", "--model", "mrt2_small"]

    return MusicJobSpec(command=command, output_path=None, environment=_build_hub_environment(model=MAGENTA_MODEL))


def _build_heartmula_job(description: str,
                         seconds: float,
                         work_folder: Path) -> MusicJobSpec:
    """Give me the run of HeartMuLa 3B through heartlib's `examples/run_music_generation.py`, on a `ckpt` folder that holds
    the two models of the models folder; the lyrics file says the music has none, and the tags are the description's words."""

    program, _ = _find_program_settings(model=HEARTMULA_MODEL.name)
    ckpt_dir = work_folder / "ckpt"
    mula_dir = _find_checkpoint_dir(repository=HEARTMULA_MODEL.repository, file_patterns=HEARTMULA_MODEL.file_patterns)
    _connect_checkpoints(link_path=ckpt_dir / "HeartMuLa-oss-3B", checkpoint_dir=mula_dir)
    codec_repository, codec_patterns = HEARTMULA_MODEL.helper_repository_list[0]
    _connect_checkpoints(link_path=ckpt_dir / "HeartCodec-oss",
                         checkpoint_dir=_find_checkpoint_dir(repository=codec_repository, file_patterns=codec_patterns))
    for file_name in ("config.json", "gen_config.json", "tokenizer.json"):
        if (mula_dir / file_name).is_file():
            (ckpt_dir / file_name).symlink_to(mula_dir / file_name)
    lyrics_path, tags_path, output_path = work_folder / "lyrics.txt", work_folder / "tags.txt", work_folder / "music.mp3"
    lyrics_path.write_text("[Instrumental]\n", encoding="utf-8")
    tags_path.write_text(",".join(description.replace(",", " ").split()), encoding="utf-8")
    command = [str(_find_python(program=program)), str(Path(program.directory) / "examples" / "run_music_generation.py"),
               "--model_path", str(ckpt_dir), "--version", "3B", "--lyrics", str(lyrics_path), "--tags", str(tags_path),
               "--save_path", str(output_path), "--max_audio_length_ms", str(int(seconds * 1000)), "--lazy_load", "true"]

    return MusicJobSpec(command=command, output_path=output_path, environment={})


def _build_stable_audio_job(model: str,
                            description: str,
                            seconds: float,
                            work_folder: Path) -> MusicJobSpec:
    """Give me the run of Stable Audio 3 through this program's entry script, which reads the weights from the Hugging Face
    cache of the models folder that holds them."""

    program, _ = _find_program_settings(model=model)
    is_small = model == STABLE_AUDIO_SMALL_MODEL.name
    stable_audio_model = STABLE_AUDIO_SMALL_MODEL if is_small else STABLE_AUDIO_MEDIUM_MODEL
    asked_seconds = seconds + STABLE_AUDIO_ENDING_S if is_small else seconds
    output_path = work_folder / "music.wav"
    command = [str(_find_python(program=program)), str(STABLE_AUDIO_ENTRY_PATH), "--model-key", STABLE_AUDIO_KEY_DICT[model],
               "--description", description, "--seconds", f"{asked_seconds:g}", "--output", str(output_path)]

    return MusicJobSpec(command=command, output_path=output_path,
                        environment=_build_hub_environment(model=stable_audio_model))


def _build_ace_music_job(description: str,
                         seconds: float,
                         work_folder: Path) -> MusicJobSpec:
    """Give me the run of ACE Music V1 Flash: this program's entry script, which starts the `acemusic` program's service on
    the weights of the models folder, makes the piece and stops the service."""

    program, _ = _find_program_settings(model=ACE_MUSIC_MODEL.name)
    models_dir = _find_checkpoint_dir(repository=ACE_MUSIC_MODEL.repository, file_patterns=ACE_MUSIC_MODEL.file_patterns)
    output_path = work_folder / "music.wav"
    # the entry script needs only the standard library, so the server's own Python runs it
    command = [sys.executable, str(ACE_MUSIC_ENTRY_PATH), "--acemusic", str(Path(program.directory) / ACE_MUSIC_PROGRAM_NAME),
               "--models", str(models_dir), "--description", description, "--seconds", f"{seconds:g}",
               "--output", str(output_path)]

    return MusicJobSpec(command=command, output_path=output_path, environment={})


def _build_job(model: str,
               description: str,
               seconds: float,
               work_folder: Path) -> MusicJobSpec:
    if model == ACE_MUSIC_MODEL.name:
        return _build_ace_music_job(description=description, seconds=seconds, work_folder=work_folder)
    if model == ACE_STEP_MODEL.name:
        return _build_ace_step_job(description=description, seconds=seconds, work_folder=work_folder)
    if model == MAGENTA_MODEL.name:
        return _build_magenta_job(description=description, seconds=seconds, work_folder=work_folder)
    if model == HEARTMULA_MODEL.name:
        return _build_heartmula_job(description=description, seconds=seconds, work_folder=work_folder)

    return _build_stable_audio_job(model=model, description=description, seconds=seconds, work_folder=work_folder)


def _find_sound_path(job: MusicJobSpec,
                     work_folder: Path) -> Path | None:
    """Give me the sound the program wrote: the file the job names, or the newest sound file of the work folder."""

    if job.output_path is not None:
        return job.output_path if job.output_path.is_file() else None
    sound_list = sorted((path for path in work_folder.rglob("*") if path.suffix in SOUND_SUFFIX_LIST),
                        key=lambda path: path.stat().st_mtime)

    return sound_list[-1] if sound_list else None


def make_music(model: str,
               description: str,
               seconds: float) -> tuple[np.ndarray, int]:
    """Give me `seconds` of new music that fits `description`, made by `model`, as samples of shape (count, channels) and their
    sample rate; ValueError when `model` is not a music model, `description` is empty or `seconds` is not above 0 and at
    most the model's longest, MusicNotMadeError when the program is not set up, fails or writes no sound."""

    if model not in MAX_SECONDS_DICT:
        raise ValueError(f"no music model {model!r}: the music models are {sorted(MAX_SECONDS_DICT)}")
    if not description.strip():
        raise ValueError("the description of the music is empty")
    if not 0 < seconds <= MAX_SECONDS_DICT[model]:
        raise ValueError(f"seconds must be above 0 and at most {MAX_SECONDS_DICT[model]:g} for {model}, not {seconds:g}")
    program, setting_name = _find_program_settings(model=model)
    if not program.directory:
        raise MusicNotMadeError(f"{model} has no program on this machine: name its folder in `{setting_name}` in "
                                f"playbook.local.json")
    environment = {**os.environ, "HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1"}
    with tempfile.TemporaryDirectory() as work_name:
        work_folder = Path(work_name)
        job = _build_job(model=model, description=description, seconds=seconds, work_folder=work_folder)
        finished = _run_music_program(command=job.command, environment={**environment, **job.environment},
                                      work_folder=work_folder)
        if finished.returncode != 0:
            # the whole output goes to the server's log: the reply holds only its last line, which often names no cause
            print(f"{model}'s program failed, its output:\n{finished.stdout}\n{finished.stderr}", file=sys.stderr, flush=True)
            last_line =(finished.stderr or finished.stdout).strip().splitlines()[-1:] or ["no output"]
            raise MusicNotMadeError(f"{model}'s program ended with code {finished.returncode}: {last_line[0]}")
        sound_path = _find_sound_path(job=job, work_folder=work_folder)
        if sound_path is None:
            raise MusicNotMadeError(f"{model}'s program ended and wrote no sound")
        samples, rate = soundfile.read(file=sound_path, dtype="float32", always_2d=True)

    return samples[:int(seconds * rate)], int(rate)
