"""Cut a person or a thing out of a picture with BEN3 (PramaLLC, MIT): the picture comes back the same size with its
background see-through, hair included. It is the host side of `POST /v1/images/background-removal`, run by
`mvs serve-models` on the machine that holds the model.

BEN3's own code (`ben3.py`) and its weights (`ben3.pth`) come together from its Hugging Face repository into the models
folder; `mvs setup-model-server` fetches them, and nothing is downloaded when a picture comes. Its packages (torch,
transformers, opencv, huggingface_hub) are imported when the first picture comes, so the program starts without them.
"""

from __future__ import annotations

import importlib
import importlib.util
import io
from pathlib import Path

from PIL import Image

import config  # first: it points the Hugging Face cache at the repository's models folder
from models.server_model_spec import ServerModelSpec
from services import memory_release_service

__all__ = ["BEN3_MODEL", "RENAMED_CHECKPOINT_PATH", "is_ben3_loaded", "load_ben3", "read_picture", "release_ben3",
           "remove_background"]

BEN3_MODEL = ServerModelSpec(kind="background-removal", name="ben3", repository="PramaLLC/BEN3",
                             file_patterns=("ben3.py", "ben3.pth"),
                             does="Cuts a person or a thing out of a picture, hair included, and makes the background "
                                  "see-through; about 1 s a picture on the owner's Mac",
                             full_name="BEN3 (Background Erase Network)", maker="Prama LLC", licence="MIT")
# transformers 5 nests the DINOv3 layers one level deeper than BEN3's checkpoint was saved with (measured in bench-lab's
# open models trial: the checkpoint loads only with `encoder.layer.` renamed `encoder.model.layer.`)
RENAMED_CHECKPOINT_PATH = config.MODELS_DIR / "ben3" / "ben3.transformers5.pth"
FIRST_RENAMED_TRANSFORMERS_MAJOR = 5                          # the transformers version from which the names are nested
WHITE = (255, 255, 255, 255)                                  # what a picture's own see-through parts are laid on first

_loaded: dict[str, object] = {}                               # the one BEN3 held, by torch device


def _find_model_folder() -> Path:
    # host side only: the package comes with the model server's requirements
    huggingface_hub = importlib.import_module("huggingface_hub")

    return Path(huggingface_hub.snapshot_download(BEN3_MODEL.repository, allow_patterns=list(BEN3_MODEL.file_patterns),
                                                  local_files_only=True))


def _load_ben3_code(folder: Path):
    """Give me BEN3's own module, `ben3.py` of its repository, as it was installed beside its weights."""

    spec = importlib.util.spec_from_file_location("ben3", folder / "ben3.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    return module


def _find_checkpoint_path(folder: Path) -> Path:
    """Give me the checkpoint the installed transformers loads: BEN3's own, or once transformers nests the DINOv3 layers
    deeper, a copy with those layers renamed, written once beside the models."""

    transformers = importlib.import_module("transformers")
    if int(transformers.__version__.split(".")[0]) < FIRST_RENAMED_TRANSFORMERS_MAJOR:
        return folder / "ben3.pth"
    if not RENAMED_CHECKPOINT_PATH.is_file():
        torch = importlib.import_module("torch")
        state_dict = torch.load(folder / "ben3.pth", map_location="cpu", weights_only=True)
        renamed_state_dict = {key.replace("encoder.layer.", "encoder.model.layer.", 1): value
                              for key, value in state_dict.items()}
        RENAMED_CHECKPOINT_PATH.parent.mkdir(parents=True, exist_ok=True)
        unfinished_path = RENAMED_CHECKPOINT_PATH.with_suffix(".unfinished")
        torch.save(renamed_state_dict, unfinished_path)
        unfinished_path.replace(RENAMED_CHECKPOINT_PATH)      # a stopped write never leaves a half checkpoint under the name

    return RENAMED_CHECKPOINT_PATH


def _load_ben3(device: str):
    if device not in _loaded:
        _loaded.clear()
        folder = _find_model_folder()
        code = _load_ben3_code(folder=folder)
        _loaded[device] = code.BEN3(checkpoint_path=str(_find_checkpoint_path(folder=folder)), device=device)

    return _loaded[device]


def is_ben3_loaded() -> bool:
    """Is BEN3 in memory?"""

    return bool(_loaded)


def load_ben3(device: str) -> None:
    """Load BEN3 into memory on `device` now, so its next picture starts at once."""

    _load_ben3(device=device)


def release_ben3() -> None:
    """Free the memory BEN3 holds."""

    _loaded.clear()
    memory_release_service.release_unused_memory()


def read_picture(picture_bytes: bytes) -> Image.Image:
    """Give me the picture the bytes hold, its own see-through parts laid on white as a frame would show them;
    ValueError saying so when the bytes are no picture. The pointer reads its pictures the same way."""

    try:
        picture = Image.open(io.BytesIO(picture_bytes))
        picture.load()
    except OSError as unreadable:                             # Pillow's "cannot identify image file" is an OSError
        raise ValueError(f"the file is not a picture this server can open: {unreadable}") from unreadable
    if "A" in picture.getbands() or "transparency" in picture.info:
        flat = Image.new("RGBA", picture.size, WHITE)
        flat.alpha_composite(picture.convert("RGBA"))
        picture = flat

    return picture.convert("RGB")


def remove_background(picture_bytes: bytes,
                      device: str) -> Image.Image:
    """Give me the picture with its background see-through: BEN3 keeps the person or thing in front, on `device`."""

    picture = read_picture(picture_bytes=picture_bytes)
    model = _load_ben3(device=device)
    cutout, _mask = model.inference(picture)

    return cutout
