"""The voices a voice server offers: the built-in voices of Kokoro and Piper, the stock voices of ZONOS3-Mini and
VelvetVoice, and the sounds a person saved to copy a voice from; `GET /v1/voices` answers this list."""

from __future__ import annotations

import json

import numpy as np

from services import saved_voice_service
from services import stock_voice_service
from services import tts_service
from services import velvet_speech_service
from services import zonos3_speech_service

STOCK_ENGINE_LIST = (zonos3_speech_service.ZONOS3_ENGINE, velvet_speech_service.VELVET_ENGINE)
KOKORO_ENGINE = "kokoro"
PIPER_ENGINE = "piper"
# the first letter of a Kokoro voice's id says its accent and the second its sex (`af_heart`, `bm_george`); the program
# speaks Kokoro in English only, so the voices of the other languages (`jf_alpha`, `zm_yunxi`) are not listed
KOKORO_ACCENT_DICT = {"a": "American", "b": "British"}
KOKORO_SEX_DICT = {"f": "woman", "m": "man"}


def _list_kokoro_voices() -> list[dict]:
    """Give me Kokoro's English voices in the order of its voice table, none when the table is not on this machine."""

    if not tts_service.KOKORO_VOICES.is_file():
        return []
    with np.load(tts_service.KOKORO_VOICES) as voice_table:
        voice_id_list = list(voice_table.files)
    voice_list = []
    for voice_id in voice_id_list:
        prefix, _, first_name = voice_id.partition("_")
        if len(prefix) == 2 and prefix[0] in KOKORO_ACCENT_DICT and prefix[1] in KOKORO_SEX_DICT:
            voice_list.append({"engine": KOKORO_ENGINE, "id": voice_id,
                               "label": f"{first_name.title()}, {KOKORO_ACCENT_DICT[prefix[0]]} {KOKORO_SEX_DICT[prefix[1]]}",
                               "language": "en", "kind": "stock"})

    return voice_list


def _list_piper_voices() -> list[dict]:
    """Give me the Piper voices of this machine by their file names: a model file with its `.onnx.json` description beside it,
    the one Piper loads a voice from."""

    voice_list = []
    for model_path in sorted(tts_service.PIPER_DIR.glob("*.onnx")):
        description_path = model_path.with_suffix(".onnx.json")
        if not description_path.is_file():
            continue
        description = json.loads(description_path.read_text(encoding="utf-8-sig"))
        language = description["language"]
        quality = description["audio"]["quality"].replace("_", " ")
        voice_list.append({"engine": PIPER_ENGINE, "id": model_path.stem,
                           "label": f"{description['dataset']}, {language['name_english']} ({language['country_english']}), "
                                    f"{quality} quality",
                           "language": language["family"], "kind": "stock"})

    return voice_list


def list_voices() -> list[dict]:
    """Give me every voice as `{"engine", "id", "label", "language", "kind"}`: a stock voice (`kind` `stock`, spoken by its
    `engine` alone; Kokoro's and Piper's built-in voices are of this kind) or a saved sound (`kind` `saved`, `id`
    `clone:<name>`, spoken by every engine in `engine_list`)."""

    voice_list = [*_list_kokoro_voices(), *_list_piper_voices()]
    for engine in STOCK_ENGINE_LIST:
        for stock_voice in stock_voice_service.list_stock_voices(engine=engine):
            voice_list.append({"engine": engine, "id": stock_voice["id"], "label": stock_voice["label"],
                               "language": stock_voice["language"], "kind": "stock"})
    for voice in saved_voice_service.list_saved_voices():
        voice_list.append({"engine_list": sorted(tts_service.CLONE_ENGINES), "id": voice,
                           "label": voice.removeprefix(saved_voice_service.CLONE_PREFIX), "language": "", "kind": "saved"})

    return voice_list
