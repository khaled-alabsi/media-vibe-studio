"""The voices a voice server offers beyond the built-in ones of each engine: the stock voices of Qwen3-TTS, ZONOS3-Mini and
VelvetVoice, and
the sounds a person saved to copy a voice from; `GET /v1/voices` answers this list."""

from __future__ import annotations

from services import qwen3_speech_service
from services import saved_voice_service
from services import stock_voice_service
from services import tts_service
from services import velvet_speech_service
from services import zonos3_speech_service

STOCK_ENGINE_LIST = (qwen3_speech_service.QWEN3_ENGINE, zonos3_speech_service.ZONOS3_ENGINE,
                     velvet_speech_service.VELVET_ENGINE)


def list_voices() -> list[dict]:
    """Give me every voice as `{"engine", "id", "label", "language", "kind"}`: a stock voice (`kind` `stock`, spoken by its
    `engine` alone) or a saved sound (`kind` `saved`, `id` `clone:<name>`, spoken by every engine in `engine_list`)."""

    voice_list = []
    for engine in STOCK_ENGINE_LIST:
        for stock_voice in stock_voice_service.list_stock_voices(engine=engine):
            voice_list.append({"engine": engine, "id": stock_voice["id"], "label": stock_voice["label"],
                               "language": stock_voice["language"], "kind": "stock"})
    for voice in saved_voice_service.list_saved_voices():
        voice_list.append({"engine_list": sorted(tts_service.CLONE_ENGINES), "id": voice,
                           "label": voice.removeprefix(saved_voice_service.CLONE_PREFIX), "language": "", "kind": "saved"})

    return voice_list
