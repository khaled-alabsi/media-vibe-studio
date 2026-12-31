"""Draws the same pictures with another picture model, so that two models can be laid side by side: is this skin or plastic?

It runs on the PC, started by try_picture_models.sh. "klein" is FLUX.2 klein 4B and "zimage" is Z-Image Turbo, both drawn here with diffusers;
"qwen" is Qwen-Image 2.1 Turbo and "h3-image" MiniMax H3-Image in its smaller 20B build, both through WanGP. All but "zimage", which draws from
words alone, take a reference picture.

Usage: python try_picture_models_pc.py <folder with pictures.json> <klein|zimage|qwen|h3-image> <number of the card as PyTorch counts>
pictures.json is a list of {"id", "prompt", "seed", "size"}, and "reference" for a picture of a person drawn before. It writes <id>-<model>.png,
and for the two models drawn here a line for each picture into runs.jsonl: its seconds, the load's seconds and the card's peak memory.
"""

from __future__ import annotations

import json
import os
import sys
import time
from collections.abc import Callable
from pathlib import Path
from typing import BinaryIO

import make_moving_scenes_pc

try:
    import msvcrt  # Windows' own file locks: Windows frees them by itself when a program ends or is stopped
except ImportError:
    msvcrt = None  # another system reads this file only for its tests

SEAT_DIR = Path(rf"{make_moving_scenes_pc.DRIVE}\mvs-picture-models")  # the lock files of the cards' seats lie beside the pictures
SEATS_PER_CARD = 2                                              # klein uses 4 GB at its peak (runs.jsonl); three filled the RTX 3060's 12 GB
SEAT_PAUSE_SECONDS = 5                                          # a picture takes 20 to 45 seconds
DIFFUSERS_MODEL_DICT = {                                        # builds, steps and guidance from mvs-sp's settings/image-models.json
    "klein": {"repository": "Disty0/FLUX.2-klein-4B-SDNQ-4bit-dynamic", "pipeline": "Flux2KleinPipeline", "steps": 4, "guidance": 1.0},
    "zimage": {"repository": "Disty0/Z-Image-Turbo-SDNQ-uint4-svd-r32", "pipeline": "ZImagePipeline", "steps": 9, "guidance": 0.0},
}
H3_SIZE_DICT = {"1344x768": "2720x1536", "768x1344": "1536x2720"}  # H3-Image draws at 4 megapixels or more (its settings in WanGP)
WANGP_SETTINGS_DICT = {                                         # each model's own steps and sampler, from WanGP's defaults folder
    "qwen": {"model_type": "qwen_image_21_turbo_7B", "num_inference_steps": 8, "sample_solver": "qwen21_turbo"},
    "h3-image": {"model_type": "minimax_h3_image_pruned", "num_inference_steps": 6, "sample_solver": "euler", "config": "gguf_q4_k_m"},
}


def _lock_first_byte(seat_file: BinaryIO) -> bool:
    """Tell me whether this program holds the seat's file now."""

    try:
        msvcrt.locking(seat_file.fileno(), msvcrt.LK_NBLCK, 1)
    except OSError:  # another program holds it: the caller tries the next seat
        return False

    return True


def take_card_seat(card_number: str,
                   seat_folder: Path,
                   lock_file: Callable[[BinaryIO], bool] = _lock_first_byte,
                   pause: Callable[[float], None] = time.sleep) -> BinaryIO:
    """Give me the open file of a free seat on the card; the seat is mine until the file is closed or the program ends."""

    has_told = False
    while True:
        for seat_number in range(1, SEATS_PER_CARD + 1):
            seat_file = (seat_folder / f"card-{card_number}-seat-{seat_number}.lock").open("ab")
            seat_file.seek(0)
            if lock_file(seat_file):
                return seat_file
            seat_file.close()
        if not has_told:
            print(f"waits: {SEATS_PER_CARD} picture programs draw on card {card_number}", flush=True)
            has_told = True
        pause(SEAT_PAUSE_SECONDS)


def _build_wangp_settings(picture: dict,
                          model_name: str,
                          folder: Path) -> dict:
    """Give me WanGP's settings for one picture."""

    size = H3_SIZE_DICT.get(picture["size"], picture["size"]) if model_name == "h3-image" else picture["size"]
    settings = {**WANGP_SETTINGS_DICT[model_name], "image_mode": 1, "batch_size": 1, "guidance_scale": 1.0, "prompt": picture["prompt"],
                "negative_prompt": " ", "resolution": size, "seed": picture["seed"]}
    if picture.get("reference"):
        settings.update({"video_prompt_type": "I", "image_refs": [str(folder / picture["reference"])], "remove_background_images_ref": 0})

    return settings


def _draw_with_wangp(picture_list: list[dict],
                     model_name: str,
                     folder: Path,
                     card_number: str) -> None:
    """Draw every picture with a model WanGP runs."""

    make_moving_scenes_pc.write_program_config(config_dir=folder / "config")
    for picture in picture_list:
        started = time.time()
        settings = _build_wangp_settings(picture=picture, model_name=model_name, folder=folder)
        is_made = make_moving_scenes_pc.run_wangp(file_id=f"{picture['id']}-{model_name}",
                                                  settings=settings,
                                                  folder=folder,
                                                  card_number=card_number,
                                                  ending=".png")
        print(f"{'drawn' if is_made else 'FAILED'} {picture['id']} in {time.time() - started:.0f} s", flush=True)


def _draw_with_diffusers(picture_list: list[dict],
                         model_name: str,
                         folder: Path,
                         card_number: str) -> None:
    """Draw every picture with a model diffusers runs; only the part that works sits on the card."""

    os.environ.update({"CUDA_VISIBLE_DEVICES": card_number, "HF_HUB_OFFLINE": "1"})
    import diffusers  # noqa: PLC0415  the other models run without it, in WanGP's own environment
    import PIL.Image  # noqa: PLC0415
    import sdnq  # noqa: PLC0415, F401  diffusers reads these 4-bit builds only once it is loaded
    import torch  # noqa: PLC0415  it reads the card's number when it is loaded

    model = DIFFUSERS_MODEL_DICT[model_name]
    load_started = time.time()
    pipeline = getattr(diffusers, model["pipeline"]).from_pretrained(model["repository"], torch_dtype=torch.bfloat16)
    pipeline.enable_model_cpu_offload()
    load_seconds = round(time.time() - load_started, 1)

    for picture in picture_list:
        torch.cuda.reset_peak_memory_stats()
        started = time.time()
        width, height = [int(side) for side in picture["size"].split("x")]
        reference_dict = {}
        if picture.get("reference") and model_name == "klein":
            reference_dict["image"] = PIL.Image.open(folder / picture["reference"]).convert("RGB")
        drawn = pipeline(prompt=picture["prompt"],
                         width=width,
                         height=height,
                         num_inference_steps=model["steps"],
                         guidance_scale=model["guidance"],
                         generator=torch.Generator("cpu").manual_seed(picture["seed"]),
                         **reference_dict)
        drawn.images[0].save(folder / f"{picture['id']}-{model_name}.png")
        seconds = round(time.time() - started, 1)
        run_record = {"model": model_name, "id": picture["id"], "size": [width, height], "seed": picture["seed"], "seconds": seconds,
                      "load_seconds": load_seconds, "peak_card_gb": round(torch.cuda.max_memory_allocated() / 1024 ** 3, 2)}
        with (folder / "runs.jsonl").open("a", encoding="utf-8") as runs_file:
            runs_file.write(json.dumps(run_record) + "\n")
        print(f"drawn {picture['id']} in {seconds:.0f} s {json.dumps(run_record)}", flush=True)


def main() -> None:
    """Draw every picture of the folder's list with the model asked for."""

    folder, model_name, card_number = Path(sys.argv[1]).resolve(), sys.argv[2], sys.argv[3]
    print("starts", flush=True)  # the Mac asks again when it reads no word at all, since the login was refused then (start_on_pc in again_on_pc.sh)
    picture_list = json.loads((folder / "pictures.json").read_text(encoding="utf-8"))
    if model_name in DIFFUSERS_MODEL_DICT:
        with take_card_seat(card_number=card_number, seat_folder=SEAT_DIR):
            _draw_with_diffusers(picture_list=picture_list, model_name=model_name, folder=folder, card_number=card_number)
    else:
        _draw_with_wangp(picture_list=picture_list, model_name=model_name, folder=folder, card_number=card_number)


if __name__ == "__main__":
    main()
