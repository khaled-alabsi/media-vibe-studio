"""Speak an animation with Pocket TTS Turkish (CC-BY-4.0, wite-tech): a small Turkish voice that runs on the CPU and takes one
emotion per animation."""

from __future__ import annotations

import importlib
import re
from functools import lru_cache
from pathlib import Path

import numpy as np

from services import memory_release_service
from services import models_folder_service

MODEL_REPOSITORY = "wite-tech/pocket-tts-turkish"            # the Hugging Face repository of the voice and of its voice recordings
VOICE_FILES = "voices/*.wav"                                  # the model's own recordings, one per voice
MODEL_FILE_LIST = ["config.yaml", "model.safetensors", "tokenizer.model"]   # what the model needs besides its recordings
POCKET_ENGINE = "pocket"                                      # the engine name this voice is spoken under
HUB_CACHE_DIR: str | None = None                              # the one folder to look in; None is every models folder
SEED = 7                                                    # the same animation comes out the same, so the cache holds
# the voice knows five emotions (calm, happy, surprised, sad, angry); an animation's other moods take the nearest one
NEAREST_EMOTIONS = {"neutral": "calm", "warm": "happy", "excited": "happy", "serious": "calm", "curious": "surprised", "unsure": "sad"}


class PocketUnavailable(RuntimeError):
    """The Turkish Pocket voice cannot speak on this machine: the message says why in plain words."""


def _find_model_folder() -> Path | None:
    """Give me the folder of the downloaded Turkish Pocket model, or None when it is in no models folder. Nothing is
    downloaded."""

    try:
        importlib.import_module("huggingface_hub")            # a model package, which only the model server's computer has
    except ModuleNotFoundError:                               # a machine with no model packages holds no model
        return None
    not_found_error = importlib.import_module("huggingface_hub.errors").LocalEntryNotFoundError
    cache_dir_list = [Path(HUB_CACHE_DIR)] if HUB_CACHE_DIR else None
    try:
        model_folder = models_folder_service.find_snapshot_dir(repository=MODEL_REPOSITORY,
                                                               file_patterns=[*MODEL_FILE_LIST, VOICE_FILES],
                                                               cache_dir_list=cache_dir_list)
    except not_found_error:                                   # the model is not downloaded
        return None
    if not all((model_folder / name).is_file() for name in MODEL_FILE_LIST):
        return None

    return model_folder


def find_unavailable_reason() -> str | None:
    """Give me, in plain words, why the Turkish Pocket voice cannot speak on this machine, or None when its model is
    downloaded."""

    if _find_model_folder() is not None:
        return None

    return (f"Pocket TTS Turkish is not downloaded: its model {MODEL_REPOSITORY} is not in the models folder, and the server "
            f"never downloads a model when a line is asked for")


@lru_cache(maxsize=1)
def _load_pocket():
    model_folder = _find_model_folder()
    if model_folder is None:
        raise PocketUnavailable(find_unavailable_reason())
    # imported here: a model package, which only the model server's computer has
    pocket_tts_turkish = importlib.import_module("pocket_tts_turkish")

    return pocket_tts_turkish.TurkishTTS.from_pretrained(source=model_folder)


def is_pocket_loaded() -> bool:
    """Is the Turkish Pocket voice in memory?"""

    return _load_pocket.cache_info().currsize > 0


def load_pocket() -> None:
    """Load the Turkish Pocket voice into memory now, so its next line starts at once."""

    _load_pocket()


def release_pocket() -> None:
    """Free the memory the Turkish Pocket voice holds."""

    _load_pocket.cache_clear()
    memory_release_service.release_unused_memory()


def _build_natural_key(name: str) -> list:
    """Give me `name` as a sort key that puts `male_2` before `male_10`."""

    return [int(part) if part.isdigit() else part for part in re.split(pattern=r"(\d+)", string=name)]


def list_voice_names() -> list[str]:
    """Give me the voices the Turkish Pocket model holds (`female_1`, `male_10`), 1 before 10, none when the model is not in
    the models folder; they are the recordings in its `voices` folder, the voices `speak_pocket` is given."""

    model_folder = _find_model_folder()
    if model_folder is None:                                  # the model is not downloaded, so it speaks no voice
        return []
    voice_name_list = [recording.stem for recording in (model_folder / "voices").glob("*.wav")]

    return sorted(voice_name_list, key=_build_natural_key)


def speak_pocket(text: str,
                 voice: str,
                 mood: str) -> tuple[np.ndarray, int]:
    """Give me the animation spoken in the built-in `voice` (`female_1` ... `male_3`) in its `mood` (calm, happy, surprised,
    sad, angry, or the nearest of them for warm, excited, serious, curious and unsure), the voice's emotion tag."""

    model = _load_pocket()
    emotion = NEAREST_EMOTIONS.get(mood, mood)
    samples = np.asarray(model.generate(text, voice=voice, emotion=emotion, seed=SEED), dtype=np.float32)

    return samples, int(model.sample_rate)
