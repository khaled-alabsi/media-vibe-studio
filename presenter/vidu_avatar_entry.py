"""The presenter's own process for Vidu S3 Avatar: Wan2GP makes the face speak the narration, with the weights of the
models folder, and the clip is written where the program asked.

It runs with the server's own Python and imports only the standard library: Wan2GP keeps its own environment, which holds
its CUDA packages. It writes Wan2GP's settings for the clip and a copy of Wan2GP's own config whose `checkpoints_paths`
name the models folder's copies of the three repositories, then runs `wgp.py --process` headless in Wan2GP's folder with
downloads switched off, so a missing file fails instead of being fetched. It is started by `vidu_avatar_service` for each
clip.

    python presenter/vidu_avatar_entry.py --wan2gp-dir <Wan2GP> --wan2gp-python <its Python> \
        --checkpoints <Vidu-S3 folder> <Wan2.1 folder> <Wan2.2 folder> --face face.png --audio voice.wav --output clip.mp4"""

from __future__ import annotations

import argparse
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

MODEL_TYPE = "vidu_s3_avatar_mini_w4a8"       # Wan2GP's Vidu S3 Avatar Mini with its main layers in 4 bits
TEXT_ENCODER_CONFIG = "w4a8"                  # Wan2GP's choice of the 4-bit T5Gemma text encoder for it
# what the face does while it speaks: bench-lab's tested prompt (vidu-s3-avatar-female.json) with "she" made anyone
PROMPT = "The person looks into the camera and talks with lively expressions, with small natural nods."
# the settings bench-lab measured on the PC's RTX 3070 Ti (experiments/video-models/vidu-s3-avatar-test.json): a 7.6 s clip
# in 4 min 9 s with the load; given this size, Wan2GP kept the square portrait's shape and made it 704 x 704
RESOLUTION = "544x960"
STEPS = 3
GUIDANCE = 1
SEED = 7                                      # the same face and narration make the same clip
# Wan2GP's frame rule for Vidu S3 Avatar (models/vidu_s3/vidu_s3_handler.py): 24 frames a second, a head frame of 13, then
# chunks of 12
FPS = 24
HEAD_FRAMES = 13
CHUNK_FRAMES = 12
WAN2GP_CONFIG_NAME = "wgp_config.json"        # the config file Wan2GP reads from its `--config` folder
CLIP_SUFFIX = ".mp4"
ERROR_TAIL_CHARACTERS = 300                   # how much of Wan2GP's last words the error carries


def _parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Make a face speak a narration with Vidu S3 Avatar in Wan2GP.")
    parser.add_argument("--wan2gp-dir", required=True, help="Wan2GP's folder, the one that holds wgp.py")
    parser.add_argument("--wan2gp-python", required=True, help="the Python of Wan2GP's own environment")
    parser.add_argument("--checkpoints", nargs="+", required=True,
                        help="the models folder's copies of DeepBeepMeep/Vidu-S3, DeepBeepMeep/Wan2.1 and DeepBeepMeep/Wan2.2")
    parser.add_argument("--face", required=True, help="the picture of the face, the clip's first frame")
    parser.add_argument("--audio", required=True, help="the narration as a WAV")
    parser.add_argument("--output", required=True, help="where the clip is written")
    parser.add_argument("--prompt", default=PROMPT, help="what the face does while the audio plays (default: it talks to the "
                                                         "camera with small nods)")

    return parser.parse_args()


def calculate_frame_count(seconds: float) -> int:
    """Give me the fewest frames Wan2GP accepts that last at least `seconds`."""

    wanted_frames = seconds * FPS
    chunk_count = max(0, math.ceil((wanted_frames - HEAD_FRAMES) / CHUNK_FRAMES))

    return HEAD_FRAMES + CHUNK_FRAMES * chunk_count


def _read_seconds(audio_path: Path) -> float:
    with wave.open(str(audio_path), "rb") as recording:
        return recording.getnframes() / recording.getframerate()


def _build_settings(face_path: Path,
                    audio_path: Path,
                    prompt: str) -> dict:
    """Give me Wan2GP's settings for one clip: the face as the first frame, the narration driving it, as many frames as
    the narration lasts, and what the face does as `prompt` says."""

    return {"model_type": MODEL_TYPE, "config": TEXT_ENCODER_CONFIG, "prompt": prompt,
            "image_prompt_type": "S", "image_start": str(face_path),
            "audio_prompt_type": "A", "audio_guide": str(audio_path),
            "video_length": calculate_frame_count(seconds=_read_seconds(audio_path=audio_path)),
            "resolution": RESOLUTION, "num_inference_steps": STEPS, "guidance_scale": GUIDANCE, "seed": SEED}


def _write_wan2gp_config(wan2gp_dir: Path,
                         wan2gp_python: str,
                         config_dir: Path,
                         checkpoint_dir_list: list[str],
                         environment: dict[str, str]) -> bool:
    """Write into `config_dir` Wan2GP's whole config with the models folder's copies as the only places it looks for
    weights: a copy of Wan2GP's own config, or, for a Wan2GP never started, which has none, the defaults Wan2GP writes
    at its start. Say whether it was written."""

    own_config_path = wan2gp_dir / WAN2GP_CONFIG_NAME
    config_path = config_dir / WAN2GP_CONFIG_NAME
    if own_config_path.is_file():
        shutil.copyfile(own_config_path, config_path)
    else:
        # Wan2GP writes its defaults into `--config` before it reads the settings file, and stops on one that is missing
        subprocess.run([wan2gp_python, "wgp.py", "--offline", "--config", str(config_dir),
                        "--process", str(config_dir / "no-settings.json")],
                       cwd=wan2gp_dir, env=environment, capture_output=True, text=True, encoding="utf-8",
                       errors="replace", check=False)
    if not config_path.is_file():
        return False
    wan2gp_config = json.loads(config_path.read_text(encoding="utf-8-sig"))
    wan2gp_config["checkpoints_paths"] = checkpoint_dir_list
    config_path.write_text(json.dumps(wan2gp_config), encoding="utf-8")

    return True


def main() -> int:
    arguments = _parse_arguments()
    wan2gp_dir = Path(arguments.wan2gp_dir).resolve()
    output_path = Path(arguments.output)
    with tempfile.TemporaryDirectory(prefix="vidu-avatar-") as work_name:
        work_dir = Path(work_name)

        # 1. the clip's settings and the config that points Wan2GP at the models folder
        settings_path = work_dir / "settings.json"
        settings = _build_settings(face_path=Path(arguments.face).resolve(), audio_path=Path(arguments.audio).resolve(),
                                   prompt=arguments.prompt)
        settings_path.write_text(json.dumps(settings), encoding="utf-8")
        config_dir = work_dir / "config"
        config_dir.mkdir()
        environment = {**os.environ, "HF_HUB_OFFLINE": "1", "PYTHONUNBUFFERED": "1"}
        is_config_written = _write_wan2gp_config(wan2gp_dir=wan2gp_dir, wan2gp_python=arguments.wan2gp_python,
                                                 config_dir=config_dir, checkpoint_dir_list=arguments.checkpoints,
                                                 environment=environment)
        if not is_config_written:
            print(f"Wan2GP at {wan2gp_dir} wrote no {WAN2GP_CONFIG_NAME}", file=sys.stderr)
            return 1

        # 2. Wan2GP makes the clip headless, with downloads switched off
        clip_dir = work_dir / "clips"
        finished = subprocess.run([arguments.wan2gp_python, "wgp.py", "--offline", "--process", str(settings_path),
                                   "--config", str(config_dir), "--output-dir", str(clip_dir)],
                                  cwd=wan2gp_dir, env=environment, capture_output=True, text=True, encoding="utf-8",
                                  errors="replace", check=False)
        clip_list = sorted(clip_dir.glob(f"*{CLIP_SUFFIX}")) if clip_dir.is_dir() else []
        if finished.returncode != 0 or not clip_list:
            print((finished.stderr or finished.stdout).strip()[-ERROR_TAIL_CHARACTERS:], file=sys.stderr)
            return 1

        # 3. the clip goes where the program asked
        output_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(clip_list[-1]), str(output_path))

    return 0


if __name__ == "__main__":
    sys.exit(main())
