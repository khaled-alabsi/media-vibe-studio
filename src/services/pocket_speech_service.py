"""Speak an animation with Pocket TTS Turkish (CC-BY-4.0, wite-tech): a small Turkish voice that runs on the CPU and takes one
emotion per animation."""

from __future__ import annotations

import importlib
import re
from functools import lru_cache
from pathlib import Path

import numpy as np

from services import memory_release_service

MODEL_REPOSITORY = "wite-tech/pocket-tts-turkish"            # the Hugging Face repository of the voice and of its voice recordings
VOICE_FILES = "voices/*.wav"                                  # the model's own recordings, one per voice
HUB_CACHE_DIR: str | None = None                            # the folder the repository was downloaded into; None is the models folder
SEED = 7                                                      # the same animation comes out the same, so the cache holds
# the voice knows five emotions (calm, happy, surprised, sad, angry); an animation's other moods take the nearest one
NEAREST_EMOTIONS = {"neutral": "calm", "warm": "happy", "excited": "happy", "serious": "calm", "curious": "surprised", "unsure": "sad"}


@lru_cache(maxsize=1)
def _load_pocket():
    # imported here: a model package, which only the model server's computer has
    pocket_tts_turkish = importlib.import_module("pocket_tts_turkish")

    return pocket_tts_turkish.TurkishTTS.from_pretrained()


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

    huggingface_hub = importlib.import_module("huggingface_hub")      # a model package, which only the model server's computer has
    not_found_error = importlib.import_module("huggingface_hub.errors").LocalEntryNotFoundError
    try:
        model_folder = huggingface_hub.snapshot_download(repo_id=MODEL_REPOSITORY, allow_patterns=[VOICE_FILES],
                                                         cache_dir=HUB_CACHE_DIR, local_files_only=True)
    except not_found_error:                                   # the model is not downloaded, so it speaks no voice
        return []
    voice_name_list = [recording.stem for recording in (Path(model_folder) / "voices").glob("*.wav")]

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
