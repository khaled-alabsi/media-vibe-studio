"""Makes every picture of a folder four times as wide and as tall on a graphics card, for the large version of a sport film.

It runs on the PC, started by enlarge_sport_pictures.sh, with the model 4xNomos8kDAT (Philip Hofmann, CC BY 4.0: the video's
description credits it). On the home server's processor one picture took more than 10 minutes.

Usage: python enlarge_pictures_pc.py <folder with <id>.png> <model file> <card, such as "RTX 3060">
It writes <id>-4x.png beside each picture and leaves out a picture that has a newer one.
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np
import spandrel
import torch
from PIL import Image

SCALE = 4         # the model's own factor
TILE_PX = 256     # the side of the square enlarged at once, small enough to run beside the drawing of videos
OVERLAP_PX = 16   # what a tile reads round its square, so no seam shows; the same as in mvs-sp's photo_upscale_service


def _find_card(name: str) -> str:
    """Give me the graphics card with this name."""

    for number in range(torch.cuda.device_count()):
        if name in torch.cuda.get_device_name(number):
            return f"cuda:{number}"
    raise SystemExit(f"STOPPED: there is no graphics card named {name}")


def _enlarge(model: torch.nn.Module,
             picture: Image.Image,
             card: str) -> Image.Image:
    """Give me the picture four times as wide and as tall."""

    photo = torch.from_numpy(np.asarray(picture.convert("RGB"), dtype=np.float32) / 255.0).permute(2, 0, 1).unsqueeze(0)
    height, width = photo.shape[2], photo.shape[3]
    large = torch.zeros((1, 3, height * SCALE, width * SCALE))
    for top in range(0, height, TILE_PX):
        for left in range(0, width, TILE_PX):
            bottom, right = min(top + TILE_PX, height), min(left + TILE_PX, width)
            read_top, read_left = max(top - OVERLAP_PX, 0), max(left - OVERLAP_PX, 0)
            tile = photo[:, :, read_top:min(bottom + OVERLAP_PX, height), read_left:min(right + OVERLAP_PX, width)].to(card)
            with torch.no_grad(), torch.autocast(device_type="cuda", dtype=torch.bfloat16):
                enlarged = model(tile).float().clamp(0, 1).cpu()
            from_top, from_left = (top - read_top) * SCALE, (left - read_left) * SCALE
            large[:, :, top * SCALE:bottom * SCALE, left * SCALE:right * SCALE] = \
                enlarged[:, :, from_top:from_top + (bottom - top) * SCALE, from_left:from_left + (right - left) * SCALE]

    return Image.fromarray((large[0].permute(1, 2, 0).numpy() * 255.0).round().astype(np.uint8))


def main() -> None:
    """Enlarge every picture of the folder."""

    folder, model_path, card_name = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
    card = _find_card(name=card_name)
    model = spandrel.ModelLoader().load_from_file(str(model_path)).model.eval().to(card)
    for picture_path in sorted(folder.glob("*.png")):
        large_path = folder / f"{picture_path.stem}-4x.png"
        if picture_path.stem.endswith("-4x") or (large_path.exists() and large_path.stat().st_mtime > picture_path.stat().st_mtime):
            continue
        started = time.time()
        _enlarge(model=model, picture=Image.open(picture_path), card=card).save(large_path)
        print(f"enlarged {picture_path.stem} in {time.time() - started:.0f} s", flush=True)


if __name__ == "__main__":
    main()
