"""Speak an animation with tiny-voca (Apache-2.0, n4ze3m): a 4.5-million-parameter English voice that runs on the CPU in one
of two fixed voices, F2 (a woman who sounds young) and M2 (a man), and sounds like a game character; kept for the
doodle characters."""

from __future__ import annotations

import importlib
import os
from functools import lru_cache
from pathlib import Path

import numpy as np

import config  # first: it points the Hugging Face cache at the repository's models folder
from services import memory_release_service
from services import models_folder_service

MODEL_REPOSITORY = "n4ze3m/tiny-voca"
# pinned: the checkpoint speaks only with the phonemizer code it was trained with (requirements.txt pins that code)
MODEL_REVISION = "5fe06641d0afecb3c04bc9faca2cf64d9b2b1600"
MODEL_FILES = ["config.json", "tiny-voca.pt", "phonemizer/*"]   # 18 MB of weights and 5 MB of phonemizer data
VOICES = ("F2", "M2")                                           # the only two voices the model was trained on
PHONEMIZER_DATA_VARIABLE = "DIZIONE_DATA"                       # where tiny-voca's phonemizer reads its word lists


def _find_model_folder() -> Path:
    """Give me tiny-voca's folder in the models folders, downloaded (about 24 MB) into the models folder the first time an
    animation needs it and no models folder holds it."""

    huggingface_hub = importlib.import_module("huggingface_hub")      # a model package: only the model server's computer has it
    not_found_error = importlib.import_module("huggingface_hub.errors").LocalEntryNotFoundError

    try:
        folder = models_folder_service.find_snapshot_dir(repository=MODEL_REPOSITORY,
                                                         file_patterns=MODEL_FILES,
                                                         revision=MODEL_REVISION)
    except not_found_error:                           # in no models folder yet: fetched once, as Chatterbox is
        print(f"note: downloading the tiny-voca voice (about 24 MB) into {config.MODELS_DIR.name}/")
        folder = huggingface_hub.snapshot_download(MODEL_REPOSITORY, revision=MODEL_REVISION, allow_patterns=MODEL_FILES)

    return Path(folder)


@lru_cache(maxsize=1)
def _load_tiny_voca():
    # imported here, against the rule of imports at the top: tiny-voca imports torch, measured at 1.8 s warm and 4.1 s
    # cold, and every run and test that speaks with another engine imports this module and would pay it for nothing
    infer = importlib.import_module("tiny_voca.infer")
    folder = _find_model_folder()
    os.environ[PHONEMIZER_DATA_VARIABLE] = str(folder / "phonemizer")
    checkpoint = folder / "tiny-voca.pt"
    infer.match_frontend(checkpoint)

    return infer, infer.load_model(checkpoint, device="cpu")


def is_tiny_voca_loaded() -> bool:
    """Is tiny-voca in memory?"""

    return _load_tiny_voca.cache_info().currsize > 0


def load_tiny_voca() -> None:
    """Load tiny-voca into memory now, so its next line starts at once."""

    _load_tiny_voca()


def release_tiny_voca() -> None:
    """Free the memory tiny-voca holds."""

    _load_tiny_voca.cache_clear()
    memory_release_service.release_unused_memory()


def speak_tiny_voca(text: str,
                    voice: str,
                    speed: float) -> tuple[np.ndarray, int]:
    """Give me the animation spoken by tiny-voca in `voice` (F2 or M2) at `speed` (0.9 is 10% slower)."""

    infer, model = _load_tiny_voca()
    wave, _phoneme_list = infer.speak_text(model=model, text=text, voice=voice, speed=speed)

    return wave.numpy().astype(np.float32), int(model.config.sample_rate)
