"""Point at what a sentence names in a picture with Molmo 3 8B (Ai2, Apache 2.0): "Point to each engine." gives one
point per engine, in the picture's own pixels, so a video can aim an arrow or a zoom there. It is the host side of
`POST /v1/images/points`, run by `mvs serve-models` on a Mac, where Apple's MLX runs it (the 4-bit MLX copy
`VisualInference/Molmo3-8B-MLX-4bit`; in bench-lab's open models trial it put 10 of 10 points right, 7 to 12 s a
question).

`mvs setup-model-server` fetches its files into the models folder, and nothing is downloaded when a picture comes.
Its packages (mlx, mlx-vlm, huggingface_hub) are imported when the first picture comes, so the program starts without
them.
"""

from __future__ import annotations

import importlib
from pathlib import Path

from models.server_model_spec import ServerModelSpec
from services import background_removal_service  # imports config, which points the Hugging Face cache at the models folder
from services import memory_release_service

__all__ = ["MOLMO3_MODEL", "find_points", "is_molmo3_loaded", "load_molmo3", "read_points", "release_molmo3"]

MOLMO3_MODEL = ServerModelSpec(kind="pointing", name="molmo3", repository="VisualInference/Molmo3-8B-MLX-4bit",
                               file_patterns=("*.json", "*.jinja", "*.py", "*.safetensors"),
                               does="Points at what a sentence names in a picture (\"Point to each engine.\"), in the "
                                    "picture's pixels; about 10 s a question on the owner's Mac, Apple's MLX only",
                               full_name="Molmo3-8B (4-bit copy for Apple's MLX)",
                               maker="Ai2 (Allen Institute for AI); MLX copy by VisualInference", licence="Apache 2.0")
MAX_ANSWER_TOKENS = 128                       # a points answer took 30 to 60 tokens in the trial
MLX_CACHE_LIMIT_BYTES = 512 * 1024 * 1024     # MLX keeps freed buffers for reuse; uncapped, a model of the trial grew past 11 GB

_loaded: dict[str, tuple[object, object]] = {}  # the one Molmo 3 held: its model and its processor


def _load_molmo3() -> tuple[object, object]:
    if not _loaded:
        # host side only: these packages come with the model server's requirements on a Mac
        huggingface_hub = importlib.import_module("huggingface_hub")
        mlx_core = importlib.import_module("mlx.core")
        mlx_vlm = importlib.import_module("mlx_vlm")
        mlx_core.set_cache_limit(MLX_CACHE_LIMIT_BYTES)
        folder = Path(huggingface_hub.snapshot_download(MOLMO3_MODEL.repository,
                                                        allow_patterns=list(MOLMO3_MODEL.file_patterns),
                                                        local_files_only=True))
        _loaded["molmo3"] = mlx_vlm.load(str(folder), trust_remote_code=False)

    return _loaded["molmo3"]


def is_molmo3_loaded() -> bool:
    """Is Molmo 3 in memory?"""

    return bool(_loaded)


def load_molmo3() -> None:
    """Load Molmo 3 into memory now, so its next question starts at once."""

    _load_molmo3()


def release_molmo3() -> None:
    """Free the memory Molmo 3 holds."""

    _loaded.clear()
    memory_release_service.release_unused_memory()


def read_points(decoded: dict) -> list[dict]:
    """Give me one `{"label", "x", "y"}` per point of Molmo 3's decoded answer: each coordinate of each `points` entry,
    in the picture's pixels, under the words the entry names (Molmo 3 ends them with a full stop, "engine.", which is
    left out). An answer that points at nothing gives no point."""

    return [{"label": entry.get("label", "").strip().rstrip("."), "x": float(coordinate["x"]), "y": float(coordinate["y"])}
            for entry in decoded.get("multi_modal") or [] if entry.get("type") == "points"
            for coordinate in entry.get("coordinates", [])]


def find_points(picture_bytes: bytes,
                prompt: str) -> list[dict]:
    """Give me the points of the picture that the sentence `prompt` names ("Point to each engine."), each with its label;
    ValueError saying so when the bytes are no picture."""

    picture = background_removal_service.read_picture(picture_bytes=picture_bytes)
    model, processor = _load_molmo3()
    mlx_vlm = importlib.import_module("mlx_vlm")
    prompt_utils = importlib.import_module("mlx_vlm.prompt_utils")
    cache = model.make_cache()                # a fresh cache: the points are read back from this question's own cache
    chat_prompt = prompt_utils.apply_chat_template(processor, model.config, prompt, num_images=1)
    result = mlx_vlm.generate(model, processor, chat_prompt, image=[picture], prompt_cache=cache,
                              max_tokens=MAX_ANSWER_TOKENS, temperature=0, verbose=False)
    decoded = processor.decode_text(result.text, model.grounding(cache)[0], images=[picture])

    return read_points(decoded=decoded)
