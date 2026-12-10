"""The built-in voices of the small speech engines in `GET /v1/voices`: Pocket TTS Turkish, Pocket TTS English, tiny-voca,
Chatterbox, Ming and Nano, so a page offers a choice of voices and never a typing box. Every model is a stand-in: no model
is loaded and nothing is downloaded."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

import soundfile

from support import harness
from support import model_server_fakes

import config
from models.speech_request import SpeechRequest
from services import chatterbox_speech_service
from services import ming_speech_service
from services import nano_speech_service
from services import pocket_english_speech_service
from services import pocket_speech_service
from services import tiny_voca_speech_service
from services import tts_service
from services import voice_catalogue_service

TURKISH_REVISION = "0123456789abcdef"
KAWAII_DESCRIPTION = "a bright, excited explainer"


class _Machine:
    """What a machine holds for the small speech engines, put in the places the program reads and put back by `restore`:
    the Turkish Pocket voice's recordings in a Hugging Face folder (`None`: not downloaded), the names Pocket TTS English
    ships (`None`: its package is not installed), the recording `chatterbox-copy` copies (`""`: none is set) and the voices
    Ming describes."""

    def __init__(self,
                 turkish_voice_stem_list: list[str] | None,
                 english_name_list: list[str] | None,
                 has_recording: bool,
                 ming_voice_dict: dict[str, str]) -> None:
        folder = Path(tempfile.mkdtemp())
        hub_dir = folder / "hub"
        hub_dir.mkdir()
        if turkish_voice_stem_list is not None:
            repository_dir = hub_dir / "models--wite-tech--pocket-tts-turkish"
            (repository_dir / "refs").mkdir(parents=True)
            (repository_dir / "refs" / "main").write_text(TURKISH_REVISION, encoding="utf-8")
            voices_dir = repository_dir / "snapshots" / TURKISH_REVISION / "voices"
            voices_dir.mkdir(parents=True)
            for model_file in pocket_speech_service.MODEL_FILE_LIST:
                (voices_dir.parent / model_file).write_bytes(b"x")
            for stem in turkish_voice_stem_list:
                (voices_dir / f"{stem}.wav").write_bytes(b"x")
        self.recording = str(folder / "me.wav")
        if has_recording:
            soundfile.write(self.recording, model_server_fakes.build_tone(seconds=0.2), 24000, subtype="PCM_16")
        self.saved = (pocket_speech_service.HUB_CACHE_DIR, pocket_english_speech_service.find_builtin_names,
                      config.settings.narration, os.environ.pop(pocket_english_speech_service.CLONE_RECORDING_ENV, None))
        pocket_speech_service.HUB_CACHE_DIR = str(hub_dir)
        pocket_english_speech_service.find_builtin_names = self._find_english_names
        self.english_name_list = english_name_list
        config.settings.narration = self.saved[2].model_copy(update={
            "pocket_english": config.PocketEnglishSettings(clone_recording=self.recording if has_recording else ""),
            "ming": config.MingSettings(python="ming-python", repository_dir="ming-repository", voices=ming_voice_dict)})

    def _find_english_names(self) -> list[str]:
        if self.english_name_list is None:
            raise ModuleNotFoundError("No module named 'pocket_tts'")

        return self.english_name_list

    def restore(self) -> None:
        pocket_speech_service.HUB_CACHE_DIR, pocket_english_speech_service.find_builtin_names = self.saved[:2]
        config.settings.narration = self.saved[2]
        if self.saved[3] is not None:
            os.environ[pocket_english_speech_service.CLONE_RECORDING_ENV] = self.saved[3]


REFERENCE_CLIP_LIST: list = []                                # the clip Chatterbox was asked to copy, one per line it spoke


def _speak_chatterbox_stand_in(text, reference_clip, speed, language, delivery, is_english_model):
    REFERENCE_CLIP_LIST.append(reference_clip)

    return model_server_fakes.build_tone(seconds=0.2), 24000


def _speak_ming_stand_in(ming_settings, text, voice_description):
    return model_server_fakes.build_tone(seconds=0.2), 24000


def _list_voices_of(engine: str) -> list[dict]:
    return [voice for voice in voice_catalogue_service.list_voices() if voice.get("engine") == engine]


def _build_stock_voice(engine: str,
                       voice_id: str,
                       label: str,
                       language: str) -> dict:
    return {"engine": engine, "id": voice_id, "label": label, "language": language, "kind": "stock"}


def test_every_small_speech_engine_lists_its_voices_as_stock_voices_defect():
    # Defect: GET /v1/voices listed no voice for Chatterbox, Pocket TTS (Turkish and English), tiny-voca, Ming and Nano,
    # so the web app could only show a typing box for their voice, and a request with no voice was refused.
    # Fix: each of these engines lists the voices it speaks, as the stock voices Kokoro's and Piper's are.
    machine = _Machine(turkish_voice_stem_list=["male_10", "female_2", "female_1", "male_2"],
                       english_name_list=["alba", "bill_boerst", "jean"], has_recording=True,
                       ming_voice_dict={"kawaii": KAWAII_DESCRIPTION})
    try:
        listed = {engine: _list_voices_of(engine)
                  for engine in ("pocket", "pocket_en", "tiny-voca", "chatterbox", "ming", "nano")}
    finally:
        machine.restore()
    harness.check("Pocket TTS Turkish lists the recordings of its folder, 1 before 10, as Turkish women and men",
                  listed["pocket"] == [_build_stock_voice("pocket", "female_1", "Turkish woman 1", "tr"),
                                       _build_stock_voice("pocket", "female_2", "Turkish woman 2", "tr"),
                                       _build_stock_voice("pocket", "male_2", "Turkish man 2", "tr"),
                                       _build_stock_voice("pocket", "male_10", "Turkish man 10", "tr")], str(listed["pocket"]))
    harness.check("Pocket TTS English lists its built-in names with the studio's prefix",
                  listed["pocket_en"] == [_build_stock_voice("pocket_en", "pocket-alba", "Alba", "en"),
                                          _build_stock_voice("pocket_en", "pocket-bill_boerst", "Bill Boerst", "en"),
                                          _build_stock_voice("pocket_en", "pocket-jean", "Jean", "en")],
                  str(listed["pocket_en"]))
    harness.check("tiny-voca lists its two voices",
                  listed["tiny-voca"] == [_build_stock_voice("tiny-voca", "F2", "F2, a woman who sounds young", "en"),
                                          _build_stock_voice("tiny-voca", "M2", "M2, a man", "en")], str(listed["tiny-voca"]))
    harness.check("Chatterbox lists its own voice first, then the copy of the recording the settings name",
                  listed["chatterbox"] == [_build_stock_voice("chatterbox", "default", "Chatterbox's own voice", ""),
                                           _build_stock_voice("chatterbox", "chatterbox-copy",
                                                              "A copy of the recording named in the settings", "")],
                  str(listed["chatterbox"]))
    harness.check("Ming lists each voice the settings describe",
                  listed["ming"] == [_build_stock_voice("ming", "kawaii", "Kawaii, a voice described in the settings", "en")],
                  str(listed["ming"]))
    harness.check("Nano lists the one voice its server speaks",
                  listed["nano"] == [_build_stock_voice("nano", "owner-nano", "A copy of the studio's own recording", "")],
                  str(listed["nano"]))


def test_a_machine_without_the_models_lists_only_the_voices_it_can_name():
    machine = _Machine(turkish_voice_stem_list=None, english_name_list=None, has_recording=False, ming_voice_dict={})
    try:
        listed = {engine: _list_voices_of(engine) for engine in ("pocket", "pocket_en", "chatterbox", "ming")}
    finally:
        machine.restore()
    harness.check("Pocket TTS Turkish that is not downloaded lists no voice", listed["pocket"] == [], str(listed["pocket"]))
    harness.check("Pocket TTS English whose package is not installed lists no voice", listed["pocket_en"] == [],
                  str(listed["pocket_en"]))
    harness.check("Chatterbox with no recording set lists its own voice only",
                  [voice["id"] for voice in listed["chatterbox"]] == ["default"], str(listed["chatterbox"]))
    harness.check("Ming with no voice described lists none", listed["ming"] == [], str(listed["ming"]))


def test_every_listed_voice_is_accepted_by_its_engine_defect():
    # Defect: a voice had to be typed, and the one a request needs for Chatterbox's own voice, `default`, was read as a
    # Kokoro voice to copy and refused.
    # Fix: each listed voice is spoken by its engine, and `default` makes Chatterbox speak with its own voice.
    machine = _Machine(turkish_voice_stem_list=["female_1"], english_name_list=["alba", "jean"], has_recording=True,
                       ming_voice_dict={"kawaii": KAWAII_DESCRIPTION})
    saved_speak = chatterbox_speech_service.speak_chatterbox, ming_speech_service.speak_ming
    REFERENCE_CLIP_LIST.clear()
    chatterbox_speech_service.speak_chatterbox, ming_speech_service.speak_ming = _speak_chatterbox_stand_in, _speak_ming_stand_in
    refusal_list = []
    try:
        for voice in voice_catalogue_service.list_voices():
            engine, voice_id = voice.get("engine"), voice["id"]
            try:
                if engine in ("chatterbox", "ming"):
                    tts_service.synthesize_speech(SpeechRequest(engine=engine, voice=voice_id, text="Hello.", speed=1.0,
                                                                language="en", mood="calm"))
                elif engine == "pocket_en":
                    pocket_english_speech_service.find_voice_source(voice=voice_id)
                elif engine == "tiny-voca":
                    assert voice_id in tiny_voca_speech_service.VOICES, voice_id
                elif engine == "nano":
                    assert nano_speech_service.is_nano_voice(voice=voice_id), voice_id
            except (tts_service.NarrationUnavailable, pocket_english_speech_service.PocketEnglishUnavailable,
                    AssertionError) as refused:
                refusal_list.append((engine, voice_id, str(refused)))
        listed_engine_set = {voice.get("engine") for voice in voice_catalogue_service.list_voices()}
    finally:
        chatterbox_speech_service.speak_chatterbox, ming_speech_service.speak_ming = saved_speak
        machine.restore()
    harness.check("every engine of the small ones has a listed voice",
                  {"chatterbox", "ming", "pocket", "pocket_en", "tiny-voca", "nano"} <= listed_engine_set, str(listed_engine_set))
    harness.check("no listed voice is refused by its engine", refusal_list == [], str(refusal_list))
    harness.check("Chatterbox speaks `default` with no recording to copy and `chatterbox-copy` with the recording",
                  REFERENCE_CLIP_LIST == [None, Path(machine.recording)], str(REFERENCE_CLIP_LIST))
