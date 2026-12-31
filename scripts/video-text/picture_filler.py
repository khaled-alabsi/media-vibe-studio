"""Fill holes in a picture with the model LaMa, which paints what most likely stands there from what stands around it.

The model file is big-lama.pt (206 MB, Apache-2.0, https://github.com/advimman/lama), as a TorchScript file from
https://github.com/enesmsahin/simple-lama-inpainting/releases/download/v0.1.0/big-lama.pt . It runs on the processor.
"""
from pathlib import Path

import cv2
import numpy as np
import torch

STEP = 8                        # the model takes widths and heights that are a multiple of it
THREADS = 4


class PictureFiller:
    """LaMa, loaded once for a whole video."""

    def __init__(self, model_file: Path, shrink: int = 1) -> None:
        torch.set_num_threads(THREADS)
        self.model = torch.jit.load(str(model_file), map_location="cpu").eval()
        self.shrink = shrink    # 2 paints at half the size, about four times as fast and a little softer

    def fill(self, picture: np.ndarray, is_missing: np.ndarray) -> None:
        """Fill the missing pixels of a picture (blue, green, red), in place."""

        # 1. Bring picture and hole to a size the model takes.
        height, width = is_missing.shape
        size = (-(-width // (self.shrink * STEP)) * STEP, -(-height // (self.shrink * STEP)) * STEP)
        small = cv2.resize(picture, size, interpolation=cv2.INTER_AREA)
        is_small_missing = cv2.resize(is_missing.astype(np.float32), size, interpolation=cv2.INTER_AREA) > 0

        # 2. Paint.
        picture_tensor = torch.from_numpy(small[..., ::-1].copy()).permute(2, 0, 1)[None].float() / 255
        hole_tensor = torch.from_numpy(is_small_missing)[None, None].float()
        with torch.inference_mode():
            painted_tensor = self.model(picture_tensor, hole_tensor)[0].permute(1, 2, 0)
        painted = (painted_tensor.numpy()[..., ::-1] * 255).clip(0, 255).astype(np.uint8)

        # 3. Take only the missing pixels from it.
        painted = cv2.resize(painted, (width, height), interpolation=cv2.INTER_CUBIC)
        np.copyto(picture, painted, where=is_missing[..., None])
