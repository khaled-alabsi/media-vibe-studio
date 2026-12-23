"""Make a small photo four times as wide and as tall with 4xNomos8kDAT (Philip Hofmann, CC BY 4.0), a model made to
enlarge real photos: the host side of `POST /v1/images/upscale`, run by `mvs serve-models` on the machine that holds the
model. A video uses it when the only free photos of its subject are too small for the camera to move through.

Its weights come from its Hugging Face repository into the models folder through `mvs setup-model-server`, and nothing
is downloaded when a photo comes. Its packages (torch, spandrel) are imported when the first photo comes, so the program
starts without them. The photo is enlarged in tiles with an overlap, so a large photo never holds more memory than a
tile needs."""

from __future__ import annotations

import importlib

from PIL import Image

import config  # first: it points the Hugging Face cache at the repository's models folder
from models.server_model_spec import ServerModelSpec
from services import background_removal_service
from services import memory_release_service
from services import models_folder_service

__all__ = ["NOMOS_MODEL", "SCALE", "is_nomos_loaded", "load_nomos", "release_nomos", "upscale"]

WEIGHTS_FILE = "4xNomos8kDAT.safetensors"
NOMOS_MODEL = ServerModelSpec(kind="upscale", name="4x-nomos8k-dat", repository="Phips/4xNomos8kDAT",
                              file_patterns=(WEIGHTS_FILE,), required_package_list=("spandrel", "torchvision"),
                              does="Makes a small photo four times as wide and as tall, made for real photos, so a camera "
                                   "can move through a photo that was too small for it",
                              full_name="4xNomos8kDAT", maker="Philip Hofmann", licence="CC BY 4.0",
                              conditions="the description of a video that shows an enlarged photo credits the model",
                              credit_line="Photos enlarged with 4xNomos8kDAT by Philip Hofmann, CC BY 4.0")
SCALE = 4                                                     # the model's own factor: each side four times as long
TILE_PX = 192                                                 # the side of the photo's square a tile enlarges at once
OVERLAP_PX = 16                                               # the photo a tile reads round its square, so seams stay clean

_loaded: dict[str, object] = {}                               # the one model held, by torch device


def _load_nomos(device: str):
    if device not in _loaded:
        _loaded.clear()
        folder = models_folder_service.find_snapshot_dir(repository=NOMOS_MODEL.repository,
                                                         file_patterns=NOMOS_MODEL.file_patterns)
        spandrel = importlib.import_module("spandrel")
        descriptor = spandrel.ModelLoader().load_from_file(str(folder / WEIGHTS_FILE))
        _loaded[device] = descriptor.model.eval().to(device)

    return _loaded[device]


def is_nomos_loaded() -> bool:
    """Is 4xNomos8kDAT in memory?"""

    return bool(_loaded)


def load_nomos(device: str) -> None:
    """Load 4xNomos8kDAT into memory on `device` now, so its next photo starts at once."""

    _load_nomos(device=device)


def release_nomos() -> None:
    """Free the memory 4xNomos8kDAT holds."""

    _loaded.clear()
    memory_release_service.release_unused_memory()


def _list_tile_starts(length: int) -> list[int]:
    return list(range(0, length, TILE_PX))


def upscale(picture_bytes: bytes,
            device: str) -> Image.Image:
    """Give me the photo four times as wide and as tall, enlarged by 4xNomos8kDAT on `device`; ValueError saying so when
    the bytes are no picture."""

    picture = background_removal_service.read_picture(picture_bytes=picture_bytes)
    torch = importlib.import_module("torch")
    numpy = importlib.import_module("numpy")
    model = _load_nomos(device=device)
    photo_array = numpy.asarray(picture, dtype=numpy.float32) / 255.0
    photo_tensor = torch.from_numpy(photo_array).permute(2, 0, 1).unsqueeze(0)
    height, width = photo_array.shape[0], photo_array.shape[1]
    enlarged = torch.zeros((1, 3, height * SCALE, width * SCALE))
    with torch.no_grad():
        for top in _list_tile_starts(length=height):
            for left in _list_tile_starts(length=width):
                bottom, right = min(top + TILE_PX, height), min(left + TILE_PX, width)
                # the tile reads a margin of the photo round its square, and only its square's own part is kept
                read_top, read_left = max(top - OVERLAP_PX, 0), max(left - OVERLAP_PX, 0)
                read_bottom, read_right = min(bottom + OVERLAP_PX, height), min(right + OVERLAP_PX, width)
                tile = photo_tensor[:, :, read_top:read_bottom, read_left:read_right].to(device)
                tile_enlarged = model(tile).clamp(0, 1).cpu()
                keep_top, keep_left = (top - read_top) * SCALE, (left - read_left) * SCALE
                keep_bottom = keep_top + (bottom - top) * SCALE
                keep_right = keep_left + (right - left) * SCALE
                enlarged[:, :, top * SCALE:bottom * SCALE, left * SCALE:right * SCALE] = \
                    tile_enlarged[:, :, keep_top:keep_bottom, keep_left:keep_right]
    enlarged_array = (enlarged[0].permute(1, 2, 0).numpy() * 255.0).round().astype(numpy.uint8)

    return Image.fromarray(enlarged_array)
