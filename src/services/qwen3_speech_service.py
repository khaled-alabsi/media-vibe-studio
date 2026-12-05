"""Speak an animation with Alibaba's Qwen3-TTS 1.7B CustomVoice in 4 bits (Apache-2.0), in the voice server's own process through
the `mlx-audio` package on a Mac: nine speakers of its own, no voice copying, the mood told as one English sentence.

First line spoken downloads the model's files (2.3 GB) from Hugging Face into `narration.qwen3Tts.modelDir`."""

from __future__ import annotations

import importlib
from functools import lru_cache
from pathlib import Path

import numpy as np

import config
from services import chatterbox_speech_service
from services import model_fetch_service
from services import stock_voice_service
from services import voice_personality_service

QWEN3_ENGINE = "qwen3-tts"                                    # the engine name this voice is spoken under
MODEL_MARK_FILE_LIST = ("config.json", "model.safetensors")   # files whose presence says the model was fetched whole
# our language code -> the language name the model is given
LANGUAGE_NAME_DICT = {"en": "English", "de": "German", "fr": "French", "es": "Spanish", "it": "Italian", "pt": "Portuguese",
                      "ru": "Russian", "ja": "Japanese", "ko": "Korean", "zh": "Chinese"}


class Qwen3TtsUnavailable(RuntimeError):
    """Qwen3-TTS cannot speak this line: the message says why in plain words."""


def find_model_dir() -> Path:
    """Give me the folder of Qwen3-TTS's files: `narration.qwen3Tts.modelDir`, or `assets/downloaded/models/qwen3-tts`."""

    configured = config.settings.narration.qwen3_tts.model_dir

    return Path(configured) if configured else config.MODELS_DIR / "qwen3-tts"


def find_instruct(mood: str,
                  personality: str = "") -> str | None:
    """Give me the sentence Qwen3-TTS is told to speak in for `mood` (None for no mood), from `narration.qwen3Tts.moods`, or
    from the voice personality `personality` for the moods it sets."""

    mood_dict = voice_personality_service.find_qwen3_moods(personality=personality)
    if mood not in mood_dict:
        raise Qwen3TtsUnavailable(f"Qwen3-TTS has no sentence for the mood {mood!r}: set `narration.qwen3Tts.moods.{mood}` "
                                  f"in playbook.default.json; set: {sorted(mood_dict)}")

    return mood_dict[mood] or None


def fetch_model_if_missing(model_dir: Path) -> None:
    """Fetch Qwen3-TTS's files into `model_dir` when it does not hold the model yet."""

    if all((model_dir / name).is_file() for name in MODEL_MARK_FILE_LIST):
        return
    repository = config.settings.narration.qwen3_tts.repository
    file_name_list = model_fetch_service.list_repository_file_names(repository=repository)
    model_fetch_service.fetch_repository_files(repository=repository, file_name_list=file_name_list, target_dir=model_dir)


@lru_cache(maxsize=1)
def load_model():
    """Give me the model, loaded once on this machine's graphics chip."""

    # imported here: a model package, which only the model server's computer has
    mlx_audio_utils = importlib.import_module("mlx_audio.tts.utils")
    model_dir = find_model_dir()
    fetch_model_if_missing(model_dir=model_dir)

    return mlx_audio_utils.load_model(model_path=model_dir)


def speak_qwen3(text: str,
                voice: str,
                speed: float,
                language: str,
                mood: str,
                personality: str = "") -> tuple[np.ndarray, int]:
    """Give me the animation spoken by Qwen3-TTS's speaker `voice` (Ryan, Aiden, Vivian, ...) in `mood` of the voice personality
    `personality` (the default table for none), as mono samples and their rate; a speed other than 1.0 is applied afterwards,
    since the model has none."""

    if language not in LANGUAGE_NAME_DICT:
        raise Qwen3TtsUnavailable(f"Qwen3-TTS does not speak {language!r}: it speaks {sorted(LANGUAGE_NAME_DICT)}; "
                                  f"set another engine for it")
    speaker = stock_voice_service.find_stock_voice_id(engine=QWEN3_ENGINE, voice=voice)
    if speaker is None:
        speaker_name_list = [stock_voice["id"] for stock_voice in stock_voice_service.list_stock_voices(engine=QWEN3_ENGINE)]
        raise Qwen3TtsUnavailable(f"Qwen3-TTS has no speaker {voice!r} and copies no voice: its speakers are {speaker_name_list}")
    instruct = find_instruct(mood=mood, personality=personality)
    model = load_model()
    result_list = list(model.generate_custom_voice(text=text,
                                                   speaker=speaker,
                                                   language=LANGUAGE_NAME_DICT[language],
                                                   instruct=instruct))
    if not result_list:
        raise Qwen3TtsUnavailable(f"Qwen3-TTS produced no sound for {text!r}")
    sample_rate = int(result_list[0].sample_rate)
    samples = np.concatenate([np.array(result.audio) for result in result_list]).astype(np.float32)  # np.array makes the chip finish
    if speed != 1.0:
        samples = chatterbox_speech_service.apply_speech_speed(samples=samples, sample_rate=sample_rate, speed=speed)

    return samples, sample_rate
