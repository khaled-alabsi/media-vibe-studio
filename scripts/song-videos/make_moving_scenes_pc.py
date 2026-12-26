"""Makes short moving scenes from pictures with a video model, for the sport films: each one starts exactly on its picture.

It runs on the PC, started by make_moving_scenes.sh, with Wan 2.2 TI2V 5B (Alibaba, Apache 2.0) in its fast form of three steps,
through WanGP, which has a Python environment of its own.

Usage: python make_moving_scenes_pc.py <folder with scenes.json and the pictures> <number of the card as PyTorch counts>
scenes.json is a list of {"id", "picture", "prompt", "seconds", "seed"}, and "size": "704x1280" for a scene of a tall picture. It writes <id>.mp4 beside each picture and leaves out a scene
that has one newer than its picture and its words.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

WANGP_DIR = Path(r"C:\Users\Khale\Wan2GP")                       # the program that runs the model
WEIGHT_DIR_LIST = [r"C:\models\video\wan2gp\ckpts",              # the text reader and the picture decoder
                   r"D:\models\video\wan22-5b"]                  # the video model itself, its 8-bit file of 5.2 GB
FRAMES_PER_SECOND = 24                                           # the rate the model makes its films at
FRAME_STEP = 4                                                   # its frame count is a multiple of 4 plus 1
MAX_FRAMES = 121                                                 # what it was trained on: 5 seconds
DEFAULT_SIZE = "1280x704"                                        # the size it was trained on; it was trained on 704x1280 too
NEGATIVE_PROMPT = ("text, letters, logo, watermark, blurry, deformed hands, extra limbs, extra fingers, distorted face, "
                   "second person, cut to another scene")
OUTPUT_TAIL_CHARACTERS = 1500                                    # how much of the program's last words a failure shows


def _build_settings(scene: dict,
                    folder: Path) -> dict:
    """Give me WanGP's settings for one scene."""

    steps = round(scene["seconds"] * FRAMES_PER_SECOND / FRAME_STEP)

    return {"model_type": "ti2v_2_2_fastwan", "prompt": scene["prompt"], "negative_prompt": NEGATIVE_PROMPT, "resolution": scene.get("size", DEFAULT_SIZE),
            "video_length": min(MAX_FRAMES, steps * FRAME_STEP + 1), "num_inference_steps": 3, "guidance_scale": 1, "flow_shift": 3,
            "seed": scene["seed"], "image_prompt_type": "S", "image_start": str(folder / f"{scene['picture']}.png")}


def _write_program_config(config_dir: Path) -> None:
    """Write WanGP's own config with the two folders that hold the weights."""

    config_dir.mkdir(exist_ok=True)
    program_config = json.loads((WANGP_DIR / "wgp_config.json").read_text(encoding="utf-8-sig"))
    program_config["checkpoints_paths"] = WEIGHT_DIR_LIST
    (config_dir / "wgp_config.json").write_text(json.dumps(program_config), encoding="utf-8")


def _make_scene(scene: dict,
                folder: Path,
                card_number: str) -> bool:
    """Make one scene; say whether it is there afterwards."""

    settings_path, clip_dir = folder / f"{scene['id']}-settings.json", folder / f"{scene['id']}-clips"
    settings_path.write_text(json.dumps(_build_settings(scene=scene, folder=folder)), encoding="utf-8")
    shutil.rmtree(clip_dir, ignore_errors=True)
    environment = {**os.environ, "HF_HUB_OFFLINE": "1", "PYTHONUNBUFFERED": "1", "CUDA_VISIBLE_DEVICES": card_number}
    command = [str(WANGP_DIR / ".venv" / "Scripts" / "python.exe"), "wgp.py", "--offline", "--process", str(settings_path),
               "--config", str(folder / "config"), "--output-dir", str(clip_dir)]
    finished = subprocess.run(command, cwd=WANGP_DIR, env=environment, capture_output=True, text=True, encoding="utf-8",
                              errors="replace", check=False)
    clip_list = sorted(clip_dir.glob("*.mp4")) if clip_dir.is_dir() else []
    if finished.returncode != 0 or not clip_list:
        print((finished.stdout + finished.stderr).strip()[-OUTPUT_TAIL_CHARACTERS:], flush=True)
        return False
    shutil.move(str(clip_list[-1]), str(folder / f"{scene['id']}.mp4"))

    return True


def main() -> None:
    """Make every scene of the folder's list."""

    folder, card_number = Path(sys.argv[1]).resolve(), sys.argv[2]
    scenes_path = folder / "scenes.json"
    _write_program_config(config_dir=folder / "config")
    for scene in json.loads(scenes_path.read_text(encoding="utf-8")):
        settings = json.dumps(_build_settings(scene=scene, folder=folder))
        clip_path, settings_path = folder / f"{scene['id']}.mp4", folder / f"{scene['id']}-settings.json"
        is_same = settings_path.exists() and settings_path.read_text(encoding="utf-8") == settings
        if is_same and clip_path.exists() and clip_path.stat().st_mtime > (folder / f"{scene['picture']}.png").stat().st_mtime:
            continue
        started = time.time()
        is_made = _make_scene(scene=scene, folder=folder, card_number=card_number)
        print(f"{'made' if is_made else 'FAILED'} {scene['id']} in {time.time() - started:.0f} s", flush=True)


if __name__ == "__main__":
    main()
