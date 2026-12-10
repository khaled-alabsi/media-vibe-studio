"""Speak an animation with Pocket TTS Turkish (CC-BY-4.0, wite-tech): a small Turkish voice that runs on the CPU and takes one
emotion per animation."""

from __future__ import annotations

import importlib
from functools import lru_cache

import numpy as np

from services import memory_release_service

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


def speak_pocket(text: str,
                 voice: str,
                 mood: str) -> tuple[np.ndarray, int]:
    """Give me the animation spoken in the built-in `voice` (`female_1` ... `male_3`) in its `mood` (calm, happy, surprised,
    sad, angry, or the nearest of them for warm, excited, serious, curious and unsure), the voice's emotion tag."""

    model = _load_pocket()
    emotion = NEAREST_EMOTIONS.get(mood, mood)
    samples = np.asarray(model.generate(text, voice=voice, emotion=emotion, seed=SEED), dtype=np.float32)

    return samples, int(model.sample_rate)
