"""Finds the dancer in every frame of a clip and writes a mask for each: white where the dancer is, black elsewhere, hair included.

It runs on the PC, started by cut_out_dancer.sh, with the model BEN3 (Prama LLC, MIT), whose code and weights lie in MODEL_DIR.

Usage: python cut_out_dancer_pc.py <clip> <folder for the masks> <card, such as "RTX 3060">
It writes 0000.png for the first frame, 0001.png for the second, and ends with MASKS DONE.
"""

from __future__ import annotations

import importlib.util
import sys
import time
from pathlib import Path

import cv2
import torch
from PIL import Image

MODEL_DIR = Path(r"D:\models\cut-out\ben3")                   # ben3.py and ben3.pth of huggingface.co/PramaLLC/BEN3
RENAMED_WEIGHTS = MODEL_DIR / "ben3.transformers5.pth"        # transformers 5 nests BEN3's layers one level deeper than its weights name them


def _find_card(name: str) -> str:
    """Give me the graphics card with this name."""

    for number in range(torch.cuda.device_count()):
        if name in torch.cuda.get_device_name(number):
            return f"cuda:{number}"
    raise SystemExit(f"STOPPED: there is no graphics card named {name}")


def _load_model(card: str):
    """Give me BEN3 on the card."""

    # 1. the weights under the names the installed transformers asks for, written once
    if not RENAMED_WEIGHTS.exists():
        weight_dict = torch.load(MODEL_DIR / "ben3.pth", map_location="cpu", weights_only=True)
        renamed_dict = {name.replace("encoder.layer.", "encoder.model.layer.", 1): value for name, value in weight_dict.items()}
        unfinished_path = RENAMED_WEIGHTS.with_suffix(".unfinished")
        torch.save(renamed_dict, unfinished_path)
        unfinished_path.replace(RENAMED_WEIGHTS)

    # 2. the model's own code
    spec = importlib.util.spec_from_file_location("ben3", MODEL_DIR / "ben3.py")
    code = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(code)

    return code.BEN3(checkpoint_path=str(RENAMED_WEIGHTS), device=card)


def main() -> None:
    """Write the mask of every frame of the clip."""

    clip_path, mask_folder, card_name = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
    mask_folder.mkdir(parents=True, exist_ok=True)
    model = _load_model(card=_find_card(name=card_name))
    started = time.time()
    clip, number = cv2.VideoCapture(str(clip_path)), 0
    while True:
        is_read, frame = clip.read()
        if not is_read:
            break
        picture = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        cutout, _ = model.inference(picture)
        cutout.getchannel("A").save(mask_folder / f"{number:04d}.png")
        number += 1
    clip.release()
    if not number:
        raise SystemExit(f"STOPPED: {clip_path} holds no frame")
    print(f"MASKS DONE: {number} frames in {time.time() - started:.0f} s", flush=True)


if __name__ == "__main__":
    main()
