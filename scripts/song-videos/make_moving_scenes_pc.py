"""Makes short moving scenes from pictures with MiniMax H3, for the song videos: each one starts exactly on its picture.

It runs on the PC, started by make_moving_scenes.sh, through the program WanGP, which has a Python environment of its own. MiniMax H3, in its
smaller 20B build with the eight steps of LightX2V, films every scene; there is no other video model here.

Usage: python make_moving_scenes_pc.py <folder with scenes.json and the pictures> <number of the card as PyTorch counts>
scenes.json is a list of {"id", "picture", "prompt", "seconds", "seed"}, "picture_end" for a scene that ends exactly on a second picture, and
"size": "704x1280" for a scene of a tall picture. "add_ons": [{"file", "strength"}] lays further add-ons of WanGP's folder loras/minimax_h3 on the
model for that scene. "guide": the name of a clip in the folder, without .mp4, makes the person of "picture" (cut out on a plain background) do what the
person of the clip does; its words are sent as they are, laid out as the page docs/motion-transfer-v2.md of Alissonerdx/Minimax-H3-ComfyUI says.
Every scene without a guide is told to keep its light steady, unless its words name a steady light
themselves or it holds "light_changes": true (lightning, a lamp that goes on). It writes <id>.mp4 beside each picture and leaves out a scene that has one newer than its
picture and its words.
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
IS_ON_PC = Path(r"D:\models\video\minimax-h3").is_dir()          # else it is PC-2, set up by set_up_films_pc.ps1, whose only drive is C:
DRIVE = "D:" if IS_ON_PC else "C:"
WEIGHT_DIR_LIST = [r"C:\models\video\wan2gp\ckpts",              # WanGP's own folder for the parts its models share
                   rf"{DRIVE}\models\video\minimax-h3",         # MiniMax H3 with its text reader and decoders, 39 GB
                   rf"{DRIVE}\models\image\wan2gp"]              # the picture models try_picture_models_pc.py draws with
H3_LORA = ("https://huggingface.co/DeepBeepMeep/MiniMax-H3/resolve/main/loras/"
           "minimax_h3_lightx2v_fl2v_turbo_8step_alpha8_v1.1_768p_bf16.safetensors")  # WanGP's profile "Lightx2v FL2V 8 Steps v1.1 768p"
GUIDED_MODEL = "mvs_h3_guided"                                   # our name for the H3 that also reads a clip and pictures (Ref2VA, pruned)
GUIDED_WEIGHTS = rf"{DRIVE}\models\video\minimax-h3\minimax_h3_ref2va_pruned-Q4_K_M.gguf"  # leejet/MiniMax-H3-GGUF, 11.4 GB
GUIDED_FAST_LORA = rf"{DRIVE}\models\video\minimax-h3\loras\minimax_h3_lightx2v_ref2v_turbo_8step_alpha8_v1.1_768p_bf16.safetensors"  # eight steps
MOTION_LORA = "minimax_h3_motion_transfer_v2.0_ref2va_fro99.safetensors"  # Alissonerdx/Minimax-H3-ComfyUI, in WanGP's folder loras/minimax_h3
FRAMES_PER_SECOND = 24                                          # the rate H3 makes its films at
H3_FRAME_STEP = 17                                               # H3's frame count is a multiple of 17 plus 5 (WanGP's handler)
H3_MIN_FRAMES = 107                                              # the shortest film H3 makes (WanGP's handler)
H3_MAX_FRAMES = 362                                              # what H3 was trained on: 15 seconds (WanGP's handler)
DEFAULT_SIZE = "1280x704"                                        # the size asked of H3, which returns 1248x704 (measured on its first clips)
STEADY_LIGHT = ("The light stays steady: its colour and its strength never change, and the skin keeps its natural colour from the first to "
                "the last picture.")                             # without it H3 let a boxer flash blue, green and white (seen on its clips)
OUTPUT_TAIL_CHARACTERS = 1500                                    # how much of the program's last words a failure shows
SILENCE_LIMIT = 900 if IS_ON_PC else 7200                        # seconds without a new word; the PC's slowest step so far, with a guide clip, took 204 s
SILENCE_FRAMES = 124                                             # the film that step belonged to, 5 seconds; a longer film may be silent for longer
FAILED_WORDS = "Queue completed: 0/"                             # what WanGP writes when it made nothing; it then stands there and never ends
LOOK_SECONDS = 3                                                 # how often its words are read while it works


def _build_guided_settings(scene: dict,
                           folder: Path,
                           frames: int) -> dict:
    """Give me WanGP's settings for a scene in which the person of the picture does what the person of the guide clip does."""

    return {"model_type": GUIDED_MODEL, "prompt": scene["prompt"], "multi_prompts_gen_type": "FG",  # one film, whatever line breaks the words hold
            "resolution": scene.get("size", DEFAULT_SIZE), "video_length": frames,
            "num_inference_steps": 8, "guidance_scale": 1, "flow_shift": 12, "sample_solver": "euler",  # WanGP's profile "Lightx2v Ref2V 8 Steps v1.1 768p"
            "activated_loras": [GUIDED_FAST_LORA, MOTION_LORA], "loras_multipliers": "1.0 1.0", "config": "gguf_q4_k_m", "seed": scene["seed"],
            "video_prompt_type": "V-UI", "video_guide": str(folder / f"{scene['guide']}.mp4"),          # one reference video and a reference picture
            "image_refs": [str(folder / f"{scene['picture']}.png")], "remove_background_images_ref": 0,
            # read whole, a guide clip filled the card's 16 GB in the fifth of eight steps, so what stands still in it is left out
            "custom_settings": {"h3_reference_compression": "on"}, "overrides": "compilation='disabled'"}


def _build_settings(scene: dict,
                    folder: Path) -> dict:
    """Give me WanGP's settings for one scene filmed by MiniMax H3, its words laid out the way its maker describes a shot."""

    frames = max(H3_MIN_FRAMES, min(H3_MAX_FRAMES, round((scene["seconds"] * FRAMES_PER_SECOND - 5) / H3_FRAME_STEP) * H3_FRAME_STEP + 5))
    if "guide" in scene:
        return _build_guided_settings(scene=scene, folder=folder, frames=frames)
    has_own_light = scene.get("light_changes", False) or "light stays" in scene["prompt"]
    light = "" if has_own_light else f" {STEADY_LIGHT}"
    prompt = (f"integrated_multimodal_description: [Shot 1] {scene['prompt']}{light}\n"
              "overall_soundscape: Quiet wind.\nnon_diegetic_music: N/A")
    add_on_list = [{"file": H3_LORA, "strength": 1.0}, *scene.get("add_ons", [])]
    settings = {"model_type": "minimax_h3_fl2va_pruned", "prompt": prompt, "resolution": scene.get("size", DEFAULT_SIZE),
                "video_length": frames, "num_inference_steps": 8, "guidance_scale": 1, "flow_shift": 6,
                "sample_solver": "euler", "activated_loras": [add_on["file"] for add_on in add_on_list],
                "loras_multipliers": " ".join(str(add_on["strength"]) for add_on in add_on_list), "config": "gguf_q4_k_m",
                "seed": scene["seed"], "image_prompt_type": "S", "image_start": str(folder / f"{scene['picture']}.png")}
    if "picture_end" in scene:
        settings.update({"image_prompt_type": "SE", "image_end": str(folder / f"{scene['picture_end']}.png")})

    return settings


def write_program_config(config_dir: Path) -> None:
    """Write WanGP's own config with the folders that hold the weights and PNG as the form of its pictures."""

    config_dir.mkdir(exist_ok=True)
    program_config = json.loads((WANGP_DIR / "wgp_config.json").read_text(encoding="utf-8-sig"))
    program_config.update({"checkpoints_paths": WEIGHT_DIR_LIST, "image_output_codec": "png"})
    (config_dir / "wgp_config.json").write_text(json.dumps(program_config), encoding="utf-8")


def write_guided_model(model_dir: Path) -> None:
    """Tell WanGP about the model that reads a guide clip, with the weights that lie on the PC's disk; WanGP itself knows only larger ones."""

    model = {"name": "MiniMax H3 with a guide clip", "description": "The person of a picture does what the person of a clip does.",
             "architecture": "minimax_h3_ref2va_pruned", "URLs": [GUIDED_WEIGHTS]}
    (model_dir / f"{GUIDED_MODEL}.json").write_text(json.dumps({"model": model}), encoding="utf-8")


def _stop_program(process: subprocess.Popen) -> None:
    """End a program and wait until it is gone; on Windows with the programs it started, which hold the card otherwise."""

    if sys.platform == "win32":
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(process.pid)], capture_output=True, check=False)
    else:
        process.kill()
    process.wait()


def run_wangp(file_id: str,
              settings: dict,
              folder: Path,
              card_number: str,
              ending: str) -> bool:
    """Let WanGP make one file and put it into the folder as <file_id><ending>; say whether it is there afterwards.
    What WanGP says stands in <file_id>-log.txt while it works; it is stopped once it says that it failed, or says nothing new for SILENCE_LIMIT seconds,
    three times as long for a film three times as long as usual."""

    silence_limit = SILENCE_LIMIT * max(1, settings.get("video_length", 0) / SILENCE_FRAMES)
    settings_path, clip_dir = folder / f"{file_id}-settings.json", folder / f"{file_id}-clips"
    log_path = folder / f"{file_id}-log.txt"
    settings_path.write_text(json.dumps(settings), encoding="utf-8")
    shutil.rmtree(clip_dir, ignore_errors=True)
    environment = {**os.environ, "HF_HUB_OFFLINE": "1", "PYTHONUNBUFFERED": "1", "CUDA_VISIBLE_DEVICES": card_number,
                   # the add-on WanGP lays on a shortened guide clip needs weights with split q, k and v; ours, a GGUF, holds them in one
                   "WGP_H3_REFERENCE_LORA": "0"}
    command = [str(WANGP_DIR / ".venv" / "Scripts" / "python.exe"), "wgp.py", "--offline", "--process", str(settings_path),
               "--config", str(folder / "config"), "--output-dir", str(clip_dir)]
    with log_path.open("w", encoding="utf-8") as log_file:
        process = subprocess.Popen(command, cwd=WANGP_DIR, env=environment, stdout=log_file, stderr=subprocess.STDOUT)
        said_text, last_word_time = "", time.time()
        while process.poll() is None:
            log_text = log_path.read_text(encoding="utf-8", errors="replace")
            if log_text != said_text:
                said_text, last_word_time = log_text, time.time()
            if FAILED_WORDS in log_text:
                _stop_program(process)     # it would stand there until its silence is noticed
            elif time.time() - last_word_time > silence_limit:
                _stop_program(process)
                print(f"STOOD STILL: {file_id} said nothing new for {silence_limit:.0f} s and was stopped", flush=True)
            else:
                time.sleep(LOOK_SECONDS)
    is_ended_well = process.returncode == 0
    clip_list = sorted(clip_dir.glob(f"*{ending}")) if clip_dir.is_dir() else []
    if not is_ended_well or not clip_list:
        last_words = log_path.read_text(encoding="utf-8", errors="replace").strip()[-OUTPUT_TAIL_CHARACTERS:]
        print(last_words.encode("ascii", errors="replace").decode("ascii"), flush=True)  # Windows' console cannot print a progress bar's signs
        return False
    shutil.move(str(clip_list[-1]), str(folder / f"{file_id}{ending}"))

    return True


def main() -> None:
    """Make every scene of the folder's list."""

    folder, card_number = Path(sys.argv[1]).resolve(), sys.argv[2]
    scenes_path = folder / "scenes.json"
    print("starts", flush=True)  # the Mac asks again when it reads no word at all, since the login was refused then (start_on_pc in again_on_pc.sh)
    write_program_config(config_dir=folder / "config")
    write_guided_model(model_dir=WANGP_DIR / "finetunes")
    for scene in json.loads(scenes_path.read_text(encoding="utf-8")):
        settings = _build_settings(scene=scene, folder=folder)
        clip_path, settings_path = folder / f"{scene['id']}.mp4", folder / f"{scene['id']}-settings.json"
        is_same = settings_path.exists() and settings_path.read_text(encoding="utf-8") == json.dumps(settings)
        if is_same and clip_path.exists() and clip_path.stat().st_mtime > (folder / f"{scene['picture']}.png").stat().st_mtime:
            continue
        started = time.time()
        is_made = run_wangp(file_id=scene["id"],
                            settings=settings,
                            folder=folder,
                            card_number=card_number,
                            ending=".mp4")
        print(f"{'made' if is_made else 'FAILED'} {scene['id']} in {time.time() - started:.0f} s", flush=True)


if __name__ == "__main__":
    main()
