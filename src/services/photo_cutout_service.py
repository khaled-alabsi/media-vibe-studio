"""The person of a scene's photo, cut out of that very photo by the program, so a scene that brings the person forward names only the photo.
The cut-out is made once for each photo and kept: by the model server's background remover when one is named and answers, else by the
program's own small model (`image_cutout_service`)."""

from __future__ import annotations

import hashlib
import os
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image
from PIL import ImageOps

import config
from services import image_cutout_service

__all__ = ["CUTOUT_DIR", "CUTOUT_TOOLS", "UNANSWERED_KEY_SET", "add_person_cutout"]

CUTOUT_DIR = config.PLAYBOOK_ROOT / ".cache" / "cutouts"      # one PNG for each photo and remover, named by the photo's content
CUTOUT_TOOLS = ("depth_photo",)                                # the tools whose page draws the person over the photo it was cut out of
SHAPE_TOLERANCE = 0.02                                         # a cut-out has its photo's shape, but for a pixel lost in rounding
SUBJECT_ALPHA = 127                                            # an alpha over this is the person, as `image_cutout_service` reads it
KEY_CHARS = 20                                                 # of the content's hash: enough that no two photos share a name
UNANSWERED_KEY_SET: set[str] = set()                           # photos the server gave nothing for: this process does not ask it again at each drawing


def _keep_cutout(cutout: Image.Image | None,
                 target: Path) -> Path | None:
    """Write the cut-out whole under its name; None, and nothing written, when it holds no person."""

    if cutout is None or not (np.asarray(cutout.getchannel("A")) > SUBJECT_ALPHA).any():
        return None
    target.parent.mkdir(parents=True, exist_ok=True)
    handle, half_written = tempfile.mkstemp(suffix=".png", dir=target.parent)      # a name of its own: two drawings can make the same cut-out at once
    os.close(handle)
    cutout.save(half_written, format="PNG")
    os.replace(half_written, target)

    return target


def _find_person_cutout(photo: Path) -> Path | None:
    """Give me the photo's person on a clear background, at the photo's own size, made once; None when nothing can cut the photo out."""

    key = hashlib.sha256(photo.read_bytes()).hexdigest()[:KEY_CHARS]
    server_file = CUTOUT_DIR / f"{key}-server.png"
    own_file = CUTOUT_DIR / f"{key}-own.png"
    if server_file.is_file():
        return server_file
    is_server_asked = image_cutout_service.is_server_named() and key not in UNANSWERED_KEY_SET
    if not is_server_asked and own_file.is_file():
        return own_file
    with Image.open(photo) as opened:
        image = ImageOps.exif_transpose(opened).convert("RGB")      # turned as a browser turns it

    # 1. The model server's remover, which keeps hair and fine edges.
    if is_server_asked:
        kept = _keep_cutout(cutout=image_cutout_service.build_server_cutout(image=image), target=server_file)
        if kept is not None:
            return kept
        UNANSWERED_KEY_SET.add(key)

    # 2. The program's own small model.
    if own_file.is_file():
        return own_file
    if not image_cutout_service.is_available():
        return None

    return _keep_cutout(cutout=image_cutout_service.build_cutout_image(image=image, is_cropped=False), target=own_file)


def _has_shape_of_photo(cutout: Path,
                        photo: Path) -> bool:
    with Image.open(cutout) as cutout_image, Image.open(photo) as photo_image:
        cutout_width, cutout_height = ImageOps.exif_transpose(cutout_image).size
        photo_width, photo_height = ImageOps.exif_transpose(photo_image).size

    return abs(cutout_width / cutout_height / (photo_width / photo_height) - 1) < SHAPE_TOLERANCE


def add_person_cutout(template: str,
                      template_data: dict) -> dict:
    """Give me the scene's data with the person of its photo cut out in `cutout`, for a tool that draws the person over the photo. A cut-out the
    scene names stays when it has the photo's shape. The data has no `cutout` when the person cannot be cut out."""

    if template not in CUTOUT_TOOLS:
        return template_data
    photo = Path(template_data["src"])
    named = (template_data.get("cutout") or {}).get("src")
    if named and _has_shape_of_photo(cutout=Path(named), photo=photo):
        return template_data
    cutout_file = _find_person_cutout(photo=photo)
    data_without_cutout = {key: value for key, value in template_data.items() if key != "cutout"}

    return data_without_cutout if cutout_file is None else {**data_without_cutout, "cutout": {"src": str(cutout_file)}}
