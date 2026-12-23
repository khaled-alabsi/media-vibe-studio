"""English spoken by a stand-in for Kokoro and German by one for Piper, for the tests that need a whole video's narration: a tone
as long as its words."""

from __future__ import annotations

import contextlib

import numpy as np

import config
from support import model_server_fakes

SECONDS_A_WORD = 0.4                                          # about the pace Kokoro's af_heart reads English at
KERSTIN_VOICE = "de_DE-kerstin-low"                           # Piper's Kerstin was recorded at a lower rate than its other voices
KERSTIN_RATE = 16000
PIPER_RATE = 22050


def _build_tone(text: str,
                speed: float,
                rate: int) -> np.ndarray:
    count = int(rate * SECONDS_A_WORD * len(text.split()) / speed)

    return (0.3 * np.sin(2 * np.pi * 220 * np.arange(count) / rate)).astype(np.float32)


def _speak_as_kokoro(text: str,
                     voice: str,
                     speed: float,
                     language: str,
                     mood: str) -> tuple[np.ndarray, int]:
    return _build_tone(text=text, speed=speed, rate=model_server_fakes.SAMPLE_RATE), model_server_fakes.SAMPLE_RATE


def _speak_as_piper(text: str,
                    voice: str,
                    speed: float,
                    language: str,
                    mood: str) -> tuple[np.ndarray, int]:
    rate = KERSTIN_RATE if voice == KERSTIN_VOICE else PIPER_RATE

    return _build_tone(text=text, speed=speed, rate=rate), rate


@contextlib.contextmanager
def speak_english_with_kokoro():
    """English spoken by the voice af_heart of a stand-in for Kokoro, and German by one for Piper, while the block runs, the
    settings as they were after it. A model server on a free port of this machine speaks them and `providers.speech.url`
    names that server."""

    narration = config.settings.narration
    old_engine, old_voice = narration.engines["en"], narration.voices["en"]
    old_speaker_dict = dict(model_server_fakes.SPEAKER_DICT)
    narration.engines["en"], narration.voices["en"] = "kokoro", "af_heart"
    model_server_fakes.SPEAKER_DICT.update({"kokoro": _speak_as_kokoro, "piper": _speak_as_piper})
    try:
        with model_server_fakes.serving_speech_engines():
            yield
    finally:
        narration.engines["en"], narration.voices["en"] = old_engine, old_voice
        model_server_fakes.SPEAKER_DICT.update(old_speaker_dict)
