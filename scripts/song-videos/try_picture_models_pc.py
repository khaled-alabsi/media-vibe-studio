"""Draws the same pictures with another picture model, so that two models can be laid side by side: is this skin or plastic?

It runs on the PC, started by try_picture_models.sh. "zimage" is Z-Image Turbo, drawn here with diffusers from words alone; "qwen" is
Qwen-Image 2.1 Turbo and "h3-image" MiniMax H3-Image in its smaller 20B build, both through WanGP and with a reference picture.

Usage: python try_picture_models_pc.py <folder with pictures.json> <zimage|qwen|h3-image> <number of the card as PyTorch counts>
pictures.json is a list of {"id", "prompt", "seed", "size"}, and "reference" for a picture of a person drawn before. It writes <id>-<model>.png.
"""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

import make_moving_scenes_pc

ZIMAGE_REPOSITORY = "Disty0/Z-Image-Turbo-SDNQ-uint4-svd-r32"   # the build bench-lab tested on this PC
ZIMAGE_STEPS = 9                                                # settings/image-models.json
H3_SIZE_DICT = {"1344x768": "2720x1536", "768x1344": "1536x2720"}  # H3-Image draws at 4 megapixels or more (its settings in WanGP)
WANGP_SETTINGS_DICT = {                                         # each model's own steps and sampler, from WanGP's defaults folder
    "qwen": {"model_type": "qwen_image_21_turbo_7B", "num_inference_steps": 8, "sample_solver": "qwen21_turbo"},
    "h3-image": {"model_type": "minimax_h3_image_pruned", "num_inference_steps": 6, "sample_solver": "euler", "config": "gguf_q4_k_m"},
}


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


def _draw_with_zimage(picture_list: list[dict],
                      folder: Path,
                      card_number: str) -> None:
    """Draw every picture with Z-Image Turbo; only the part that works sits on the card."""

    os.environ.update({"CUDA_VISIBLE_DEVICES": card_number, "HF_HUB_OFFLINE": "1"})
    import diffusers  # noqa: PLC0415  the other models run without it, in WanGP's own environment
    import sdnq  # noqa: PLC0415, F401  diffusers reads this 4-bit build only once it is loaded
    import torch  # noqa: PLC0415  it reads the card's number when it is loaded

    pipeline = diffusers.ZImagePipeline.from_pretrained(ZIMAGE_REPOSITORY, torch_dtype=torch.bfloat16)
    pipeline.enable_model_cpu_offload()
    for picture in picture_list:
        started = time.time()
        width, height = [int(side) for side in picture["size"].split("x")]
        drawn = pipeline(prompt=picture["prompt"],
                         width=width,
                         height=height,
                         num_inference_steps=ZIMAGE_STEPS,
                         guidance_scale=0.0,
                         generator=torch.Generator("cpu").manual_seed(picture["seed"]))
        drawn.images[0].save(folder / f"{picture['id']}-zimage.png")
        print(f"drawn {picture['id']} in {time.time() - started:.0f} s", flush=True)


def main() -> None:
    """Draw every picture of the folder's list with the model asked for."""

    folder, model_name, card_number = Path(sys.argv[1]).resolve(), sys.argv[2], sys.argv[3]
    picture_list = json.loads((folder / "pictures.json").read_text(encoding="utf-8"))
    if model_name == "zimage":
        _draw_with_zimage(picture_list=picture_list, folder=folder, card_number=card_number)
    else:
        _draw_with_wangp(picture_list=picture_list, model_name=model_name, folder=folder, card_number=card_number)


if __name__ == "__main__":
    main()
