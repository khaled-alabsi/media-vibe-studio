"""A photo's subject cut out of its background: a small salient-object model (U^2-Net, the `silueta` weights rembg
publishes) gives a mask, the mask becomes the alpha of a PNG cropped to the subject. Run with onnxruntime, which the
voices already need, so no package is added.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import numpy as np
import onnxruntime
from PIL import Image

import config

__all__ = ["MODEL_PATH", "build_cutout", "find_subject_mask", "is_available"]

MODEL_PATH = config.PLAYBOOK_ROOT / "assets" / "downloaded" / "cutout" / "silueta.onnx"   # `fetch-assets` puts it here
MODEL_SIDE_PX = 320                                            # the model's square input
MEAN = (0.485, 0.456, 0.406)                                   # the ImageNet normalisation the model was trained with
STD = (0.229, 0.224, 0.225)
ALPHA_FLOOR = 0.4                                            # mask values under this are background: no faint halo
ALPHA_CEILING = 0.75                                           # over this, fully the subject
MIN_SUBJECT_SHARE = 0.06                                      # a cut-out keeping less of the photo than this is refused
CROP_MARGIN_PX = 12                                           # kept around the subject when cropping
CUTOUT_SUFFIX = "-cut.png"                                     # beside the cached photo: `<key>-cut.png`


def is_available() -> bool:
    return MODEL_PATH.is_file()


@lru_cache(maxsize=1)
def _load_session():
    return onnxruntime.InferenceSession(str(MODEL_PATH), providers=["CPUExecutionProvider"])


def _build_mask(image: Image.Image) -> np.ndarray:
    """The subject's mask at the photo's own size, 0 to 1."""

    pixels = np.asarray(image.resize((MODEL_SIDE_PX, MODEL_SIDE_PX), Image.LANCZOS), dtype=np.float32) / 255.0
    pixels = ((pixels - MEAN) / STD).transpose(2, 0, 1)[None].astype(np.float32)
    session = _load_session()
    prediction = session.run(None, {session.get_inputs()[0].name: pixels})[0][0, 0]
    prediction = (prediction - prediction.min()) / (prediction.max() - prediction.min() + 1e-8)
    mask = Image.fromarray((prediction * 255).astype(np.uint8)).resize(image.size, Image.LANCZOS)

    return np.asarray(mask, dtype=np.float32) / 255.0


def find_subject_mask(image: Image.Image) -> np.ndarray | None:
    """Give me where the picture's subject is, True per pixel, at the picture's size; None when the model is not
    installed."""

    if not is_available():
        return None
    mask = np.clip((_build_mask(image.convert("RGB")) - ALPHA_FLOOR) / (ALPHA_CEILING - ALPHA_FLOOR), 0.0, 1.0)

    return mask > 0.5


def build_cutout(photo_path: str) -> str | None:
    """Give me the PNG of the photo's subject on a clear background, cropped to it, made once and kept beside the
    photo; None when the model is not installed or the mask finds no subject."""

    target = Path(photo_path).with_name(Path(photo_path).stem + CUTOUT_SUFFIX)
    if target.is_file():
        return str(target)
    if not is_available():
        return None
    image = Image.open(photo_path).convert("RGB")
    mask = np.clip((_build_mask(image) - ALPHA_FLOOR) / (ALPHA_CEILING - ALPHA_FLOOR), 0.0, 1.0)
    rows, columns = np.nonzero(mask > 0.5)
    # a subject this small is a part in front, not the object the words named (a portafilter handle cut out of a
    # photo of a whole machine): the framed photo shows more of the truth
    if rows.size < MIN_SUBJECT_SHARE * mask.size:
        return None
    cutout = image.convert("RGBA")
    cutout.putalpha(Image.fromarray((mask * 255).astype(np.uint8)))
    box = (max(0, int(columns.min()) - CROP_MARGIN_PX), max(0, int(rows.min()) - CROP_MARGIN_PX),
           min(image.width, int(columns.max()) + CROP_MARGIN_PX), min(image.height, int(rows.max()) + CROP_MARGIN_PX))
    cutout.crop(box).save(target)

    return str(target)
