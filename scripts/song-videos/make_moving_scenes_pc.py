"""Makes short moving scenes from pictures with a video model, for the sport films: each one starts exactly on its picture.

It runs on the PC, started by make_moving_scenes.sh, through WanGP, which has a Python environment of its own, with one of two models:
"wan" is Wan 2.2 TI2V 5B (Alibaba, Apache 2.0) in its fast form of three steps, "h3" is MiniMax H3 in its smaller 20B build with
the eight steps of LightX2V.

Usage: python make_moving_scenes_pc.py <folder with scenes.json and the pictures> <number of the card as PyTorch counts>
scenes.json is a list of {"id", "picture", "prompt", "seconds", "seed"}, "model": "h3" for a scene MiniMax H3 films (else "wan"),
and "size": "704x1280" for a scene of a tall picture. It writes <id>.mp4 beside each picture and leaves out a scene that has one
newer than its picture and its words.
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
WEIGHT_DIR_LIST = [r"C:\models\video\wan2gp\ckpts",              # Wan's text reader and picture decoder
                   r"D:\models\video\wan22-5b",                  # Wan's video model, its 8-bit file of 5.2 GB
                   r"D:\models\video\minimax-h3"]                # MiniMax H3 with its text reader and decoders, 39 GB
H3_LORA = ("https://huggingface.co/DeepBeepMeep/MiniMax-H3/resolve/main/loras/"
           "minimax_h3_lightx2v_fl2v_turbo_8step_alpha8_v1.1_768p_bf16.safetensors")  # WanGP's profile "Lightx2v FL2V 8 Steps v1.1 768p"
FRAMES_PER_SECOND = 24                                           # the rate both models make their films at
FRAME_STEP = 4                                                   # Wan's frame count is a multiple of 4 plus 1
MAX_FRAMES = 121                                                 # what Wan was trained on: 5 seconds
H3_FRAME_STEP = 17                                               # H3's frame count is a multiple of 17 plus 5 (WanGP's handler)
H3_MIN_FRAMES = 107                                              # the shortest film H3 makes (WanGP's handler)
H3_MAX_FRAMES = 362                                              # what H3 was trained on: 15 seconds (WanGP's handler)
DEFAULT_SIZE = "1280x704"                                        # the size Wan was trained on; it was trained on 704x1280 too
NEGATIVE_PROMPT = ("text, letters, logo, watermark, blurry, deformed hands, extra limbs, extra fingers, distorted face, "
                   "second person, cut to another scene")
OUTPUT_TAIL_CHARACTERS = 1500                                    # how much of the program's last words a failure shows


def _build_wan_settings(scene: dict,
                        folder: Path) -> dict:
    """Give me WanGP's settings for one scene filmed by Wan 2.2."""

    steps = round(scene["seconds"] * FRAMES_PER_SECOND / FRAME_STEP)

    return {"model_type": "ti2v_2_2_fastwan", "prompt": scene["prompt"], "negative_prompt": NEGATIVE_PROMPT, "resolution": scene.get("size", DEFAULT_SIZE),
            "video_length": min(MAX_FRAMES, steps * FRAME_STEP + 1), "num_inference_steps": 3, "guidance_scale": 1, "flow_shift": 3,
            "seed": scene["seed"], "image_prompt_type": "S", "image_start": str(folder / f"{scene['picture']}.png")}


def _build_h3_settings(scene: dict,
                       folder: Path) -> dict:
    """Give me WanGP's settings for one scene filmed by MiniMax H3, its words laid out the way its maker describes a shot."""

    frames = round((scene["seconds"] * FRAMES_PER_SECOND - 5) / H3_FRAME_STEP) * H3_FRAME_STEP + 5
    prompt = (f"integrated_multimodal_description: [Shot 1] {scene['prompt']}\n"
              "overall_soundscape: Quiet wind.\nnon_diegetic_music: N/A")

    return {"model_type": "minimax_h3_fl2va_pruned", "prompt": prompt, "resolution": scene.get("size", DEFAULT_SIZE),
            "video_length": max(H3_MIN_FRAMES, min(H3_MAX_FRAMES, frames)), "num_inference_steps": 8, "guidance_scale": 1, "flow_shift": 6,
            "sample_solver": "euler", "activated_loras": [H3_LORA], "loras_multipliers": "1.0", "config": "gguf_q4_k_m",
            "seed": scene["seed"], "image_prompt_type": "S", "image_start": str(folder / f"{scene['picture']}.png")}


SETTINGS_BUILDER_DICT = {"wan": _build_wan_settings, "h3": _build_h3_settings}  # the function that builds the settings, for each model


def _build_settings(scene: dict,
                    folder: Path) -> dict:
    """Give me WanGP's settings for one scene, for the model the scene names."""

    return SETTINGS_BUILDER_DICT[scene.get("model", "wan")](scene=scene, folder=folder)


def _write_program_config(config_dir: Path) -> None:
    """Write WanGP's own config with the folders that hold the weights."""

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
