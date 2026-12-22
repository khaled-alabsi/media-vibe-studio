"""The voices a voice server offers: the built-in voices of Kokoro, Piper, Pocket TTS (Turkish and English), tiny-voca,
Chatterbox, Ming and Nano, the stock voices of ZONOS3-Mini and VelvetVoice, and the sounds a person saved to copy a voice
from; `GET /v1/voices` answers this list."""

from __future__ import annotations

import json
import re

import numpy as np

import config
from services import ming_speech_service
from services import higgs_speech_service
from services import nano_speech_service
from services import pocket_english_speech_service
from services import pocket_speech_service
from services import saved_voice_service
from services import stock_voice_service
from services import tiny_voca_speech_service
from services import tts_service
from services import velvet_speech_service
from services import zonos3_speech_service

STOCK_ENGINE_LIST = (zonos3_speech_service.ZONOS3_ENGINE, velvet_speech_service.VELVET_ENGINE)
KOKORO_ENGINE = "kokoro"
PIPER_ENGINE = "piper"
CHATTERBOX_ENGINE = "chatterbox"
TINY_VOCA_ENGINE = "tiny-voca"
# the Turkish Pocket model names its recordings `female_1` ... `male_3`
POCKET_TURKISH_NAME = re.compile(r"(female|male)_(\d+)")
POCKET_TURKISH_SEX_DICT = {"female": "woman", "male": "man"}
# tiny-voca's two voices, as its module describes them
TINY_VOCA_LABEL_DICT = {"F2": "F2, a woman who sounds young", "M2": "M2, a man"}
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


def _build_stock_voice(engine: str,
                       voice_id: str,
                       label: str,
                       language: str) -> dict:
    return {"engine": engine, "id": voice_id, "label": label, "language": language, "kind": "stock"}


def _list_pocket_turkish_voices() -> list[dict]:
    """Give me the voices of Pocket TTS Turkish: the recordings its model holds, none when it is not downloaded."""

    voice_list = []
    for name in pocket_speech_service.list_voice_names():
        match = POCKET_TURKISH_NAME.fullmatch(name)
        label = f"Turkish {POCKET_TURKISH_SEX_DICT[match[1]]} {match[2]}" if match else f"{name.replace('_', ' ')}, Turkish"
        voice_list.append(_build_stock_voice(engine=pocket_speech_service.POCKET_ENGINE, voice_id=name, label=label, language="tr"))

    return voice_list


def _list_pocket_english_voices() -> list[dict]:
    """Give me the voices of Pocket TTS English by the studio's names (`pocket-jean`), none when its package is not installed."""

    try:
        name_list = pocket_english_speech_service.find_builtin_names()
    except ModuleNotFoundError:                               # this machine has no Pocket TTS package, so it speaks no voice
        return []

    return [_build_stock_voice(engine=pocket_english_speech_service.POCKET_ENGLISH_ENGINE,
                               voice_id=f"{pocket_english_speech_service.VOICE_PREFIX}{name}",
                               label=name.replace("_", " ").title(), language="en") for name in name_list]


def _list_tiny_voca_voices() -> list[dict]:
    """Give me tiny-voca's two voices."""

    return [_build_stock_voice(engine=TINY_VOCA_ENGINE, voice_id=voice, label=TINY_VOCA_LABEL_DICT[voice], language="en")
            for voice in tiny_voca_speech_service.VOICES]


def _list_chatterbox_voices() -> list[dict]:
    """Give me Chatterbox's own voice, and the copy of the recording the settings name when that recording is there."""

    voice_list = [_build_stock_voice(engine=CHATTERBOX_ENGINE, voice_id=tts_service.CHATTERBOX_OWN_VOICE,
                                     label="Chatterbox's own voice", language="")]
    try:
        pocket_english_speech_service.find_voice_source(voice=pocket_english_speech_service.COPY_VOICE)
    except pocket_english_speech_service.PocketEnglishUnavailable:    # no recording is set or it is not there: nothing to copy
        return voice_list
    voice_list.append(_build_stock_voice(engine=CHATTERBOX_ENGINE, voice_id=tts_service.CHATTERBOX_COPY_VOICE,
                                         label="A copy of the recording named in the settings", language=""))

    return voice_list


def _list_ming_voices() -> list[dict]:
    """Give me the voices the settings describe for Ming, which designs each from its description."""

    return [_build_stock_voice(engine=ming_speech_service.MING_ENGINE, voice_id=name, label=f"{name.title()}, a voice described in the settings",
                               language="en") for name in config.settings.narration.ming.voices]


def _list_nano_voices() -> list[dict]:
    """Give me the voices Nano's server speaks."""

    return [_build_stock_voice(engine=nano_speech_service.NANO_ENGINE, voice_id=name,
                               label="A copy of the studio's own recording", language="")
            for name in sorted(nano_speech_service.NANO_VOICES)]


def _list_higgs_voices() -> list[dict]:
    """Give me the voices Higgs's server speaks: each a stock voice spoken by the Higgs engine, named `higgs:<voice>`."""

    return [_build_stock_voice(engine=higgs_speech_service.HIGGS_ENGINE, voice_id=name,
                               label="Arabic, copied from a short recording", language="ar")
            for name in sorted(higgs_speech_service.HIGGS_VOICES)]


def list_voices() -> list[dict]:
    """Give me every voice as `{"engine", "id", "label", "language", "kind"}`: a stock voice (`kind` `stock`, spoken by its
    `engine` alone; the built-in voices of Kokoro, Piper, Pocket TTS, tiny-voca, Chatterbox, Ming and Nano are of this kind) or
    a saved sound (`kind` `saved`, `id` `clone:<name>`, spoken by every engine in `engine_list`)."""

    voice_list = [*_list_kokoro_voices(), *_list_piper_voices(), *_list_pocket_turkish_voices(),
                  *_list_pocket_english_voices(), *_list_tiny_voca_voices(), *_list_chatterbox_voices(),
                  *_list_ming_voices(), *_list_nano_voices(), *_list_higgs_voices()]
    for engine in STOCK_ENGINE_LIST:
        for stock_voice in stock_voice_service.list_stock_voices(engine=engine):
            voice_list.append({"engine": engine, "id": stock_voice["id"], "label": stock_voice["label"],
                               "language": stock_voice["language"], "kind": "stock"})
    for voice in saved_voice_service.list_saved_voices():
        voice_list.append({"engine_list": sorted(tts_service.CLONE_ENGINES), "id": voice,
                           "label": voice.removeprefix(saved_voice_service.CLONE_PREFIX), "language": "", "kind": "saved"})

    return voice_list
