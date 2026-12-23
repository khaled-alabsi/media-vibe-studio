"""Speak one animation's text with the local voice configured for its language, cached by everything that changes the sound;
words a voice misreads are handed to it respelled, from the language's pronunciation list."""

from __future__ import annotations

import hashlib
import importlib
import io
import json
import logging
import re
import subprocess
from functools import lru_cache
from pathlib import Path

import numpy as np
import soundfile

import config
from config import Zonos3SteerSettings
from models.controlled_line_spec import ControlledLineSpec
from models.model_endpoint import ModelEndpointSpec
from models.model_endpoint_errors import ModelEndpointError
from models.speech_request import SpeechRequest
from services import chatterbox_speech_service
from services import draft_voice_file_service
from services import model_endpoint_client
from services import memory_release_service
from services import ming_speech_service
from services import higgs_speech_service
from services import nano_speech_service
from services import pocket_english_speech_service
from services import pocket_speech_service
from services import pronunciation_service
from services import saved_voice_service
from services import speech_wire_service
from services import tiny_voca_speech_service
from services import velvet_speech_service
from services import voice_personality_service
from services import word_recording_service
from services import zonos3_speech_service
from utils import srt_utils

ASSET_DIR = config.PLAYBOOK_ROOT / "assets" / "downloaded"   # what `fetch-assets` downloads
CACHE_DIR = config.PLAYBOOK_ROOT / ".cache" / "tts"          # one WAV per distinct (engine, voice, speed, text)
WORD_RECORDING_PEAK = 0.9                                     # a real recording's peak, near the voices' own
KOKORO_MODEL = ASSET_DIR / "kokoro" / "kokoro-v1.0.int8.onnx"  # Kokoro-82M, int8, Apache-2.0 weights
KOKORO_VOICES = ASSET_DIR / "kokoro" / "voices-v1.0.bin"      # Kokoro's voice table
PIPER_DIR = ASSET_DIR / "piper"                               # Piper voices: `<voice>.onnx` with `<voice>.onnx.json`
KOKORO_LANGUAGES = {"en": "en-us"}                            # Kokoro's language code per `--language`
# a presenter face's own voice is a Kokoro voice id, spoken by Kokoro itself or copied by Chatterbox, in English only
FACE_VOICE_LANGUAGE = "en"
KOKORO_VOICE_ENGINES = frozenset({"kokoro", "chatterbox"})
CHATTERBOX_OWN_VOICE = "default"                              # Chatterbox's own voice, copying no clip (the voice a request names for it)
CHATTERBOX_COPY_VOICE = "chatterbox-copy"                   # Chatterbox copying the owner's own recording (the page's choice)
SILENCE_LEVEL = 0.01                                          # samples quieter than this at the ends are trimmed
EDGE_PAD_S = 0.04                                             # sound kept before the first and after the last loud sample
LINE_FORMAT = 3                                               # how a written line is made (trim, level, fade); raise it when that changes, so cached lines are made again
LINE_FADE_OUT_S = 0.07                                       # the end of every written line fades to silence over this long
LINE_TARGET_DB = -18.0                                        # every written line's voiced part is brought to this RMS level
LINE_PEAK_LIMIT = 0.95                                        # the gain never lifts a line's peak above this (full scale is 1.0)
LINE_PIECE_S = 0.02                                           # a line's loudness is read in pieces this long
LINE_VOICED_SHARE = 0.1                                       # a piece is voiced when its RMS is above this share of the loudest piece's
# Piper says a short line at its long-sentence pace, far faster than a person: "Tschüss!" lasted 0.27 s and "Du und
# ich!" 0.58 s in a German lesson. A line of at most N words is stretched this much (1.6 is 60% of the pace)
PIPER_SHORT_LINE_STRETCH = ((2, 1.6), (5, 1.3))
PHONEMIZER_LOGGER = "phonemizer"                              # the library Kokoro turns text into sounds with
SPEECH_PATH = "audio/speech"                                  # where a model server takes a request for speech
SERVER_REFUSAL_PREFIX = "NarrationUnavailable: "              # how a model server words its refusal of a voice it cannot speak
# the sound the owner chose for a new technical term: about three semitones deeper (the pitch lowered by playing at
# 0.84 of the rate, the tempo then restored), a double echo, and louder; `{rate}` is the term's own sample rate
TERM_EFFECT = ("asetrate={rate}*0.84,aresample={rate},atempo=1.19,"
               "aecho=0.8:0.6:120|260:0.45|0.25,volume=1.6")
# the words leading to a new term slow down at their end, as a speaker does before a reveal: the owner heard the term
# come in "fast", with no build-up ("you start fast, then slow, then pause, then the terminology")
LEAD_IN_SLOW_S = 1.2                                          # the lead-in's last seconds that slow down
LEAD_IN_SLOW_SHARE = 0.5                                      # never more than this share of the lead-in
LEAD_IN_TEMPO = 0.8                                           # their pace, the pitch kept
CHATTERBOX_REFERENCE_TEXT = ("The river turns twice before it reaches the old bridge. Every morning the bakery on "
                             "the corner opens its doors, and the smell of fresh bread fills the whole street.")


class NarrationUnavailable(RuntimeError):
    """The language has no engine, or the engine's model files are missing; the message names the fix."""


@lru_cache(maxsize=1)
def _load_kokoro():
    for path in (KOKORO_MODEL, KOKORO_VOICES):
        if not path.is_file():
            raise NarrationUnavailable(f"{path.name} is missing in {path.parent}: run `mvs fetch-assets`")
    _set_phonemizer_to_errors_only()
    # imported here: a model package, which only the model server's computer has
    kokoro_onnx = importlib.import_module("kokoro_onnx")

    return kokoro_onnx.Kokoro(str(KOKORO_MODEL), str(KOKORO_VOICES))


def _set_phonemizer_to_errors_only() -> None:
    """Silence the phonemizer's warnings: Kokoro's text-to-sounds step printed "initializing backend espeak-1.52.0" and
    "words count mismatch on 100.0% of the lines (1/1)" on the run's console (its loggers pass up to the run's console
    handler), which say nothing to its reader; each phonemizer logger is raised to ERROR. Measured on eight animations of a
    real script: 6 such lines before, 0 after."""

    for name in [PHONEMIZER_LOGGER, *logging.root.manager.loggerDict]:
        if name == PHONEMIZER_LOGGER or name.startswith(PHONEMIZER_LOGGER + "."):
            logging.getLogger(name).setLevel(logging.ERROR)


def _speak_kokoro(text: str,
                  voice: str,
                  speed: float,
                  language: str,
                  mood: str) -> tuple[np.ndarray, int]:
    # Kokoro has no mood control: `mood` is taken only so every engine is called the same way
    samples, sample_rate = _load_kokoro().create(text, voice=voice, speed=speed, lang=KOKORO_LANGUAGES[language])

    return np.asarray(samples, dtype=np.float32), int(sample_rate)


@lru_cache(maxsize=4)
def _load_piper(voice: str):
    model = PIPER_DIR / f"{voice}.onnx"
    if not model.is_file() or not model.with_suffix(".onnx.json").is_file():
        raise NarrationUnavailable(f"Piper voice {voice} is missing in {PIPER_DIR}: run `mvs fetch-assets`")

    piper = importlib.import_module("piper")        # a model package: only the model server's computer has it

    return piper.PiperVoice.load(str(model))


def _find_short_line_stretch(text: str) -> float:
    """Give me how much slower Piper says a short line than its own pace: a word said alone is said slowly and
    clearly, as a teacher or a native says it to a learner."""

    word_count = len(text.split())
    for most_words, stretch in PIPER_SHORT_LINE_STRETCH:
        if word_count <= most_words:
            return stretch

    return 1.0


def _speak_piper(text: str,
                 voice: str,
                 speed: float,
                 language: str,
                 mood: str) -> tuple[np.ndarray, int]:
    # Piper has no mood control: `mood` is taken only so every engine is called the same way
    piper = importlib.import_module("piper")        # a model package: only the model server's computer has it
    piper_voice = _load_piper(voice)
    # Piper stretches time rather than setting a speed: a length scale of 1/0.9 speaks at 90% of the voice's pace
    length_scale = _find_short_line_stretch(text) / speed
    chunks = list(piper_voice.synthesize(text, syn_config=piper.SynthesisConfig(length_scale=length_scale)))
    samples = np.concatenate([chunk.audio_float_array for chunk in chunks]).astype(np.float32)

    return samples, int(chunks[0].sample_rate)


def is_kokoro_loaded() -> bool:
    """Is Kokoro in memory?"""

    return _load_kokoro.cache_info().currsize > 0


def load_kokoro() -> None:
    """Load Kokoro into memory now, so its next line starts at once; NarrationUnavailable when its files are missing."""

    _load_kokoro()


def release_kokoro() -> None:
    """Free the memory Kokoro holds."""

    _load_kokoro.cache_clear()
    memory_release_service.release_unused_memory()


def is_piper_loaded() -> bool:
    """Is any Piper voice in memory?"""

    return _load_piper.cache_info().currsize > 0


def release_piper() -> None:
    """Free the memory every Piper voice holds. A voice is loaded when it first speaks, never ahead."""

    _load_piper.cache_clear()
    memory_release_service.release_unused_memory()


def split_chatterbox_voice(voice: str) -> tuple[str, float]:
    """Give me a Chatterbox voice without its speed and the speed it is spoken at: `chatterbox-copy@1.15` is the owner's
    copied voice at 1.15 times the pace; `chatterbox-copy` alone speaks at the settings' `cloneSpeed`, as the owner heard
    and chose it; any other voice speaks at 1.0."""

    base, separator, text = voice.partition("@")
    if not separator:
        return voice, (config.settings.narration.pocket_english.clone_speed if base == CHATTERBOX_COPY_VOICE else 1.0)
    try:
        factor = float(text)
    except ValueError:
        factor = 0.0
    if factor <= 0:
        raise NarrationUnavailable(f"the speed after @ in {voice!r} must be a number above 0, such as {base}@1.15")

    return base, factor


def find_final_engine(voice: str,
                      language: str) -> str:
    """Give me the engine that speaks the narrator's `voice` in the full video: the owner's cloned voices have their own
    engine whatever the language has (as `_build_speech_request` sends them), every other voice is spoken by the language's."""

    named_engine, voice = split_engine_voice(voice)
    if named_engine:
        return named_engine
    if nano_speech_service.is_nano_voice(voice):
        return nano_speech_service.NANO_ENGINE
    if pocket_english_speech_service.is_pocket_english_voice(voice):
        return pocket_english_speech_service.POCKET_ENGLISH_ENGINE
    if voice.partition("@")[0] == CHATTERBOX_COPY_VOICE:
        return "chatterbox"

    return find_voice(language)[0]


def find_voice_speed(voice: str,
                     engine: str) -> float:
    """Give me the speed the full video speaks the narrator's `voice` at under `engine`, before the language's pace: the
    speed after its `@`, else the voice's own default (1.25 for the owner's copied voices, 1.0 for every other)."""

    if engine == "chatterbox":
        return split_chatterbox_voice(voice)[1]
    if engine == pocket_english_speech_service.POCKET_ENGLISH_ENGINE:
        return pocket_english_speech_service.split_voice_speed(voice)[1]

    return 1.0


def find_draft_voice(final_voice: str,
                     language: str) -> tuple[str, float]:
    """Give me the voice a draft speaks the narrator's final voice in, and how many times as long the final voice speaks the
    same words as that draft voice at speed 1.0 (its pace). A final voice with a measured entry in the file of draft paces
    (`draft_voice_file_service`) is drafted in the entry's Kokoro stand-in; any other voice is drafted as it is, at pace 1.0.
    A project that sets the final voice's own speed (`chatterbox-copy@1.15`) rescales the pace: speaking 1.15 instead of the
    measured 1.25 lasts 1.25 / 1.15 times as long."""

    engine = find_final_engine(voice=final_voice, language=language)
    entry = draft_voice_file_service.find_entry(voice=final_voice.partition("@")[0], engine=engine)
    if entry is None:
        return final_voice, 1.0

    return entry.kokoro_voice, entry.pace * entry.measured_speed / find_voice_speed(voice=final_voice, engine=engine)


def _make_reference_clip(voice: str) -> Path | None:
    """Give me the clip Chatterbox copies a voice from: for `chatterbox-copy` the owner's own recording (the one the
    Pocket TTS copy uses too); else the Kokoro voice `voice` reading one fixed English text, made once; None for an empty
    voice or the voice `default`, which keep Chatterbox's own (male-sounding) voice."""

    if not voice or voice == CHATTERBOX_OWN_VOICE:
        return None
    if saved_voice_service.is_clone_voice(voice):
        try:
            return saved_voice_service.find_saved_voice_path(voice=voice)
        except saved_voice_service.SavedVoiceError as missing:
            raise NarrationUnavailable(str(missing)) from missing
    if voice == CHATTERBOX_COPY_VOICE:
        try:
            return Path(pocket_english_speech_service.find_voice_source(pocket_english_speech_service.COPY_VOICE))
        except pocket_english_speech_service.PocketEnglishUnavailable as unavailable:
            raise NarrationUnavailable(str(unavailable)) from unavailable
    target = CACHE_DIR / f"chatterbox-reference-{voice}.wav"
    if not target.is_file():
        samples, sample_rate = _speak_kokoro(text=CHATTERBOX_REFERENCE_TEXT, voice=voice, speed=1.0, language="en",
                                             mood="calm")
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        soundfile.write(target, samples, sample_rate, subtype="PCM_16")

    return target


def _should_use_english_model(base_voice: str,
                              language: str) -> bool:
    """Tell me whether Chatterbox speaks this with its English model: the owner's copied voice and a saved sound's copy in
    English, as the sample he heard and chose was made; every other voice and language takes the Multilingual model."""

    return (base_voice == CHATTERBOX_COPY_VOICE or saved_voice_service.is_clone_voice(base_voice)) and language == "en"


def _find_chatterbox_delivery(mood: str,
                              personality: str = "") -> chatterbox_speech_service.DeliverySettings:
    """Give me how Chatterbox speaks an animation in `mood`: that mood's own exaggeration and cfg_weight from the settings, or
    from the voice personality `personality` for the moods it sets."""

    mood_settings = voice_personality_service.find_chatterbox_moods(personality=personality).get(mood)
    if mood_settings is None:
        raise NarrationUnavailable(f"Chatterbox has no delivery for the mood {mood!r}: set "
                                   f"`narration.chatterboxMoods.{mood}` in playbook.default.json")

    return chatterbox_speech_service.DeliverySettings(exaggeration=mood_settings.exaggeration,
                                                      cfg_weight=mood_settings.cfg_weight)


def _speak_chatterbox(text: str,
                      voice: str,
                      speed: float,
                      language: str,
                      mood: str) -> tuple[np.ndarray, int]:
    # the voice's own pace (`chatterbox-copy@1.15`) and the language's pace multiply
    base_voice, voice_speed = split_chatterbox_voice(voice)
    reference_clip = _make_reference_clip(base_voice)

    return chatterbox_speech_service.speak_chatterbox(text=text,
                                                      reference_clip=reference_clip,
                                                      speed=speed * voice_speed,
                                                      language=language,
                                                      delivery=_find_chatterbox_delivery(mood),
                                                      is_english_model=_should_use_english_model(base_voice=base_voice,
                                                                                                 language=language))


def _speak_ming(text: str,
                voice: str,
                speed: float,
                language: str,
                mood: str) -> tuple[np.ndarray, int]:
    # Ming's designed voice speaks English only, and its moods are not used: `mood` is taken only so every engine is
    # called the same way
    if language != "en":
        raise NarrationUnavailable(f"the ming voice speaks only English, not {language!r}: set another engine for it")
    ming_settings = config.settings.narration.ming
    unavailable_reason = ming_speech_service.find_unavailable_reason(ming_settings=ming_settings)
    if unavailable_reason is not None:
        raise NarrationUnavailable(unavailable_reason)
    if voice not in ming_settings.voices:
        raise NarrationUnavailable(f"Ming has no voice {voice!r}: describe it in `narration.ming.voices.{voice}`; "
                                   f"described: {sorted(ming_settings.voices)}")
    samples, sample_rate = ming_speech_service.speak_ming(ming_settings=ming_settings, text=text,
                                                          voice_description=ming_settings.voices[voice])
    if speed != 1.0:
        samples = chatterbox_speech_service.apply_speech_speed(samples=samples, sample_rate=sample_rate, speed=speed)

    return samples, sample_rate


def _speak_pocket(text: str,
                  voice: str,
                  speed: float,
                  language: str,
                  mood: str) -> tuple[np.ndarray, int]:
    # Pocket TTS speaks Turkish only and at its own pace: its sample, at that pace, is what the owner heard
    if language != "tr":
        raise NarrationUnavailable(f"the pocket voice speaks only Turkish, not {language!r}: set another engine for it")
    try:
        samples, sample_rate = pocket_speech_service.speak_pocket(text=text, voice=voice, mood=mood)
    except pocket_speech_service.PocketUnavailable as unavailable:
        raise NarrationUnavailable(str(unavailable)) from unavailable
    if speed != 1.0:
        samples = chatterbox_speech_service.apply_speech_speed(samples=samples, sample_rate=sample_rate, speed=speed)

    return samples, sample_rate


def _speak_pocket_english(text: str,
                          voice: str,
                          speed: float,
                          language: str,
                          mood: str) -> tuple[np.ndarray, int]:
    # English Pocket TTS has no mood control: `mood` is taken only so every engine is called the same way. It speaks at its
    # own pace, so a speed other than 1.0 is applied afterwards
    if language != "en":
        raise NarrationUnavailable(f"English Pocket TTS speaks only English, not {language!r}: set another engine for it")
    try:
        # the voice's own pace (`pocket-copy@1.15`) and the language's pace multiply
        base_voice, voice_speed = pocket_english_speech_service.split_voice_speed(voice)
        samples, sample_rate = pocket_english_speech_service.speak_pocket_english(text=text, voice=base_voice)
    except pocket_english_speech_service.PocketEnglishUnavailable as unavailable:
        raise NarrationUnavailable(str(unavailable)) from unavailable
    speed = speed * voice_speed
    if speed != 1.0:
        samples = chatterbox_speech_service.apply_speech_speed(samples=samples, sample_rate=sample_rate, speed=speed)

    return samples, sample_rate


def _speak_tiny_voca(text: str,
                     voice: str,
                     speed: float,
                     language: str,
                     mood: str) -> tuple[np.ndarray, int]:
    # tiny-voca has no mood control: `mood` is taken only so every engine is called the same way
    if language != "en":
        raise NarrationUnavailable(f"tiny-voca speaks only English, not {language!r}: set another engine for it")
    if voice not in tiny_voca_speech_service.VOICES:
        raise NarrationUnavailable(f"tiny-voca has only the voices {', '.join(tiny_voca_speech_service.VOICES)}, not "
                                   f"{voice!r}: set `narration.voices.en`, `narration.termVoices.en` and "
                                   f"`narration.characterVoices.en` to them, as `--profile tiny-voca` does")

    return tiny_voca_speech_service.speak_tiny_voca(text=text, voice=voice, speed=speed)


def _speak_nano(text: str,
                voice: str,
                speed: float,
                language: str,
                mood: str) -> tuple[np.ndarray, int]:
    # Nano copies the owner's voice from a clip and has no mood control: `mood` is taken only so every engine is called the
    # same way; the line goes to the Nano voice server (`mvs-sp serve-nano`), which holds the model
    try:
        return nano_speech_service.speak_nano(text=text, voice=voice, speed=speed)
    except nano_speech_service.NanoUnavailable as unavailable:
        raise NarrationUnavailable(str(unavailable)) from unavailable


def _speak_higgs(text: str,
                 voice: str,
                 speed: float,
                 language: str,
                 mood: str) -> tuple[np.ndarray, int]:
    # Higgs copies a reference recording's voice and has no mood control: `mood` is taken only so every engine is called the
    # same way; the line goes to the Higgs voice server (`mvs-sp serve-higgs`), which holds the model
    try:
        return higgs_speech_service.speak_higgs(text=text, voice=voice, speed=speed)
    except higgs_speech_service.HiggsUnavailable as unavailable:
        raise NarrationUnavailable(str(unavailable)) from unavailable


def _speak_zonos3(text: str,
                  voice: str,
                  speed: float,
                  language: str,
                  mood: str,
                  personality: str = "",
                  controls: dict[str, float] | None = None,
                  seed: int | None = None,
                  control_spans: list[dict] | None = None,
                  steer: Zonos3SteerSettings | None = None) -> tuple[np.ndarray, int]:
    # ZONOS3-Mini speaks its 27 stock voices or a saved sound's copy, in the emotion numbers of `narration.zonos3.moods` (or
    # of the voice personality's own, or the line's own `controls`, `seed` and `control_spans`), released over the line as
    # `steer` says
    try:
        request = SpeechRequest(engine=zonos3_speech_service.ZONOS3_ENGINE, voice=voice, text=text, speed=speed,
                                language=language, mood=mood, personality=personality, controls=controls, seed=seed,
                                control_spans=control_spans, steer=steer)

        return zonos3_speech_service.speak_zonos3(request=request)
    except zonos3_speech_service.Zonos3Unavailable as unavailable:
        raise NarrationUnavailable(str(unavailable)) from unavailable


def _speak_velvet(text: str,
                  voice: str,
                  speed: float,
                  language: str,
                  mood: str,
                  seed: int | None = None) -> tuple[np.ndarray, int]:
    # VelvetVoice has no mood control: `mood` is taken only so every engine is called the same way. It speaks at its own
    # pace, so a speed other than 1.0 is applied afterwards. `seed` is the line's voice take
    try:
        samples, sample_rate = velvet_speech_service.speak_velvet(text=text, voice=voice, language=language, seed=seed)
    except velvet_speech_service.VelvetUnavailable as unavailable:
        raise NarrationUnavailable(str(unavailable)) from unavailable
    if speed != 1.0:
        samples = chatterbox_speech_service.apply_speech_speed(samples=samples, sample_rate=sample_rate, speed=speed)

    return samples, sample_rate


ENGINES = {"kokoro": _speak_kokoro, "piper": _speak_piper,    # engine name -> the function that speaks with it
           "chatterbox": _speak_chatterbox, "pocket": _speak_pocket,
           "tiny-voca": _speak_tiny_voca, "ming": _speak_ming, "nano": _speak_nano,
           higgs_speech_service.HIGGS_ENGINE: _speak_higgs,
           pocket_english_speech_service.POCKET_ENGLISH_ENGINE: _speak_pocket_english,
           zonos3_speech_service.ZONOS3_ENGINE: _speak_zonos3,
           velvet_speech_service.VELVET_ENGINE: _speak_velvet}
# the engines whose sound changes with an animation's mood
MOOD_ENGINES = {"chatterbox", "pocket", zonos3_speech_service.ZONOS3_ENGINE}
# the engines that copy a saved sound's voice
CLONE_ENGINES = frozenset({"chatterbox", zonos3_speech_service.ZONOS3_ENGINE, velvet_speech_service.VELVET_ENGINE})
# the engines that speak a line in its own take (the request's seed)
TAKE_ENGINES = frozenset({zonos3_speech_service.ZONOS3_ENGINE, velvet_speech_service.VELVET_ENGINE})
# the engines a voice personality sets the moods of, besides Chatterbox (whose request carries the personality's numbers itself)
PERSONALITY_ENGINES = frozenset({zonos3_speech_service.ZONOS3_ENGINE})
# an engine taken out of the program, and why: a setting or a project's voice an earlier run saved under its name is refused
# with this sentence, never read as a voice of another engine
RETIRED_ENGINE_REASON_DICT = {"qwen3-tts": "Qwen3-TTS is not recommended and is never used"}


def build_unknown_engine_message(engine: str) -> str:
    """Give me the sentence that refuses the narration engine `engine`, and names the engines there are."""

    if engine in RETIRED_ENGINE_REASON_DICT:
        return (f"the narration engine {engine!r} was removed: {RETIRED_ENGINE_REASON_DICT[engine]}; "
                f"set another engine, one of {sorted(ENGINES)}")

    return f"unknown narration engine {engine!r}; known: {sorted(ENGINES)}"


def split_engine_voice(voice: str) -> tuple[str, str]:
    """Give me the engine a project's voice names and the voice without it: `zonos3:default_34370fd91e3484ef` is the engine
    `zonos3` and its voice; a voice with no engine in front of it (`bf_emma`, `clone:mum`, `pocket-jean@1.2`) gives an
    empty engine, and the language's engine speaks it. A voice of a removed engine (`qwen3-tts:Ryan`) is refused by name."""

    engine, separator, rest = voice.partition(":")
    if separator and engine in RETIRED_ENGINE_REASON_DICT:
        raise NarrationUnavailable(build_unknown_engine_message(engine=engine))
    if separator and engine in ENGINES:
        return engine, rest

    return "", voice


def _trim_silence(samples: np.ndarray,
                  sample_rate: int) -> np.ndarray:
    loud = np.flatnonzero(np.abs(samples) > SILENCE_LEVEL)
    if loud.size == 0:
        return samples
    pad = int(EDGE_PAD_S * sample_rate)

    return samples[max(0, loud[0] - pad): min(len(samples), loud[-1] + pad + 1)]


def _fade_out_end(samples: np.ndarray,
                  sample_rate: int) -> np.ndarray:
    """Give me the line with its last `LINE_FADE_OUT_S` fading to silence, then the quiet room (`EDGE_PAD_S`) a line whose
    sound ran to its last sample lacks: a voice model stops a take at its end mark with no fade, which is heard as the sound
    being cut off, and the next line would start on that tail."""

    loud = np.flatnonzero(np.abs(samples) > SILENCE_LEVEL)
    if loud.size == 0:
        return samples
    fade_length = min(len(samples), int(LINE_FADE_OUT_S * sample_rate))
    fade_curve = 0.5 * (1.0 + np.cos(np.pi * np.arange(1, fade_length + 1) / fade_length))   # 1 falling to 0 at the last sample
    faded = samples.copy()
    faded[-fade_length:] = faded[-fade_length:] * fade_curve
    missing_room = loud[-1] + int(EDGE_PAD_S * sample_rate) + 1 - len(samples)

    return np.concatenate([faded, np.zeros(max(0, missing_room), dtype=samples.dtype)])


def _level_line(samples: np.ndarray,
                sample_rate: int) -> np.ndarray:
    """Give me the line brought to `LINE_TARGET_DB` over its voiced part (the pieces above `LINE_VOICED_SHARE` of the loudest
    piece), so neighbouring lines of one voice sound equally loud; the gain stops where the line's peak reaches
    `LINE_PEAK_LIMIT`, and a line with no sound is left as it is."""

    peak = float(np.max(np.abs(samples))) if len(samples) else 0.0
    if peak <= SILENCE_LEVEL:
        return samples
    piece_length = max(1, int(LINE_PIECE_S * sample_rate))
    piece_count = max(1, len(samples) // piece_length)
    piece_array = samples[:piece_count * piece_length].reshape(piece_count, -1).astype(np.float64)
    piece_rms_array = np.sqrt((piece_array ** 2).mean(axis=1))
    voiced_rms_array = piece_rms_array[piece_rms_array > LINE_VOICED_SHARE * piece_rms_array.max()]
    voiced_rms = float(np.sqrt((voiced_rms_array ** 2).mean()))        # the voiced part's RMS
    target_rms = 10 ** (LINE_TARGET_DB / 20)
    target_gain = target_rms / voiced_rms
    peak_gain = LINE_PEAK_LIMIT / peak
    gain = min(target_gain, peak_gain)

    return (samples * gain).astype(samples.dtype)


def find_voice(language: str) -> tuple[str, str]:
    """Give me the (engine, voice) configured for a language, or say which setting is missing."""

    narration = config.settings.narration
    if language not in narration.engines or language not in narration.voices:
        raise NarrationUnavailable(f"no narration engine and voice for language {language!r}: set "
                                   f"`narration.engines.{language}` and `narration.voices.{language}`")
    engine = narration.engines[language]
    if engine not in ENGINES:
        raise NarrationUnavailable(build_unknown_engine_message(engine=engine))

    return engine, narration.voices[language]


def find_speaker_languages(characters: list[dict],
                           language: str) -> dict[str, str]:
    """Give me the language each speaker talks in: the video's for the narrator, a character's own `language` when it
    has one (a native who says the words a lesson teaches), else the video's."""

    languages = {"narrator": language}
    for character in characters:
        languages[character["id"]] = character.get("language") or language

    return languages


def find_narrator_voice(language: str,
                        face_voice: str = "") -> str:
    """Give me the voice the narrator speaks in: the presenter face's own Kokoro voice (`face_voice`) when the narration
    is English and its engine takes a Kokoro voice, else the language's narrator voice."""

    engine, language_voice = find_voice(language)
    if split_engine_voice(face_voice)[0]:
        return face_voice                                     # a voice the page chose with its own engine, in any language
    if nano_speech_service.is_nano_voice(face_voice) and language == FACE_VOICE_LANGUAGE:
        return face_voice                                     # the owner's cloned voice, whichever engine the language has
    if pocket_english_speech_service.is_pocket_english_voice(face_voice) and language == FACE_VOICE_LANGUAGE:
        return face_voice                                     # a Pocket TTS voice the page offers, whichever engine the language has
    if face_voice.partition("@")[0] == CHATTERBOX_COPY_VOICE and language == FACE_VOICE_LANGUAGE:
        return face_voice                                     # the owner's voice copied by Chatterbox, whichever engine the language has
    if face_voice and language == FACE_VOICE_LANGUAGE and engine in KOKORO_VOICE_ENGINES:
        return face_voice

    return language_voice


def find_speaker_voices(characters: list[dict],
                        language: str,
                        face_voice: str = "",
                        face_looks: dict[str, dict[str, str]] | None = None) -> dict[str, str]:
    """Give me each speaker's voice: the narrator's (the presenter face's own when `face_voice` applies), and for each
    character in order the next unused voice of its kind in the language it talks in; a character whose kind has no
    voice left speaks in that language's narrator voice, said on the console. A character shown by a face of
    `face_looks` (its `sex` and Kokoro `voice_id`) speaks in that face's own voice when it talks the video's English
    and the engine takes one, and in the kind of voice the face's sex says in any other case."""

    narrator_voice = find_narrator_voice(language=language, face_voice=face_voice)
    used = {narrator_voice}
    voices = {"narrator": narrator_voice}
    speaker_languages = find_speaker_languages(characters=characters, language=language)
    for character in characters:
        character_language = speaker_languages[character["id"]]
        character_engine, fallback_voice = find_voice(character_language)
        face_look = (face_looks or {}).get(character.get("face") or "", {})
        face_character_voice = face_look.get("voice_id", "")
        if (face_character_voice and character_language == FACE_VOICE_LANGUAGE
                and character_engine in KOKORO_VOICE_ENGINES and face_character_voice not in used):
            voices[character["id"]] = face_character_voice
            used.add(face_character_voice)
            continue
        voice_kind = face_look.get("sex") or character["voice"]
        pools = config.settings.narration.character_voices.get(character_language, {})
        free = [voice for voice in pools.get(voice_kind, []) if voice not in used]
        if not free:
            print(f"note: {character['name']} speaks in the {character_language!r} narrator's voice: no other "
                  f"{voice_kind} voice is set for {character_language!r} (`narration.character_voices`)")
        voices[character["id"]] = free[0] if free else fallback_voice
        used.add(voices[character["id"]])

    return voices


def _find_single_word_recording(text: str,
                                language: str,
                                speaker: str) -> Path | None:
    """Give me the WAV of a one-word line from `speaker`'s real recording, at the loudness the voices speak at (its
    peak at WORD_RECORDING_PEAK); None when the line is more than one word or the speaker never recorded it."""

    word = word_recording_service.find_single_word(text)
    if word is None:
        return None
    recording = word_recording_service.find_word_recording(language=language, speaker=speaker, word=word)
    if recording is None:
        return None
    target = CACHE_DIR / f"word-{language}-{speaker}-{recording.stem}.wav"
    if target.is_file():
        return target
    samples, sample_rate = soundfile.read(recording, dtype="float32")
    peak = float(np.max(np.abs(samples))) or 1.0
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    partial = target.with_suffix(".partial.wav")
    soundfile.write(partial, samples * (WORD_RECORDING_PEAK / peak), sample_rate, subtype="PCM_16")
    partial.replace(target)

    return target


def _write_trimmed_animation(target: Path,
                        samples: np.ndarray,
                        sample_rate: int) -> None:
    """Write `samples` to `target` at the loudness every line has, without the silence at its ends, and with its end faded out;
    the file appears only once it is whole. The line is brought to its loudness before its ends are cut, so a quiet take
    keeps the soft last sound of its last word, which lies under `SILENCE_LEVEL` as the take comes back."""

    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    partial = target.with_suffix(".partial.wav")
    trimmed = _trim_silence(_level_line(samples, sample_rate), sample_rate)
    soundfile.write(partial, _fade_out_end(trimmed, sample_rate), sample_rate, subtype="PCM_16")
    partial.replace(target)


def _build_speech_request(engine: str,
                          voice: str,
                          speed: float,
                          language: str,
                          mood: str,
                          text: str,
                          personality: str = "",
                          seed: int | None = None) -> SpeechRequest:
    """Give me the animation as a server is asked for it: the mood only for an engine that acts it, and Chatterbox's delivery
    from the settings of that mood (the voice personality's own when `personality` names one), so a server far from this
    machine's settings speaks it the same way; ZONOS3-Mini is sent the personality's name. ZONOS3-Mini and VelvetVoice
    are also sent the line's own `seed` (its voice take) when there is one; every other engine is sent none. A Nano voice
    (`owner-nano`) is spoken by the Nano engine, and a Pocket TTS voice (`pocket-jean`) by English Pocket TTS, whatever engine
    the language has. A voice that names its engine (`zonos3:...`) is spoken by that engine, sent without the name."""

    named_engine, voice = split_engine_voice(voice)
    if named_engine:
        engine = named_engine
    elif nano_speech_service.is_nano_voice(voice):
        engine = nano_speech_service.NANO_ENGINE
    elif pocket_english_speech_service.is_pocket_english_voice(voice):
        engine = pocket_english_speech_service.POCKET_ENGLISH_ENGINE
    elif voice.partition("@")[0] == CHATTERBOX_COPY_VOICE:
        engine = "chatterbox"
    if engine == pocket_english_speech_service.POCKET_ENGLISH_ENGINE:
        # it says digits wrong, so it is given number words; a changed line is a new request, so no old sound is reused
        text = pocket_english_speech_service.build_spoken_text(text=text)
    if engine == "chatterbox":
        delivery = _find_chatterbox_delivery(mood, personality=personality)

        return SpeechRequest(engine=engine, voice=voice, text=text, speed=speed, language=language, mood=mood,
                             exaggeration=delivery.exaggeration, cfg_weight=delivery.cfg_weight)

    steer = None
    if engine == zonos3_speech_service.ZONOS3_ENGINE:
        # the steer is sent with the request, so a changed steer is a new request and the sound cached for the old one is not reused
        steer = voice_personality_service.find_zonos3_steer(personality=personality)
        if seed is None:
            # sent with the request too, so a changed seed is a new sound in the cache
            seed = config.settings.narration.zonos3.voice_seeds.get(voice)
        if mood == "neutral":
            mood = config.settings.narration.zonos3.voice_moods.get(voice, mood)

    return SpeechRequest(engine=engine, voice=voice, text=text, speed=speed, language=language,
                         mood=mood if engine in MOOD_ENGINES else "",
                         personality=personality if engine in PERSONALITY_ENGINES else "", steer=steer,
                         seed=seed if engine in TAKE_ENGINES else None)


def _speak_animation_through_server(endpoint: ModelEndpointSpec,
                               request: SpeechRequest) -> Path:
    """Give me the WAV of the animation a model server speaks, cached under `LINE_FORMAT`, the server's URL and the whole
    request body: a new format, a new URL, or a changed request, is a new sound."""

    body = speech_wire_service.build_speech_request_body(request=request, model=request.engine)
    key = hashlib.sha256(f"{LINE_FORMAT}|{endpoint.base_url}|{json.dumps(body, sort_keys=True)}".encode("utf-8")).hexdigest()[:24]
    target = CACHE_DIR / f"{key}.wav"
    if target.is_file():
        return target
    try:
        wav = model_endpoint_client.send_json_for_bytes(endpoint=endpoint, path=SPEECH_PATH, body=body)
    except ModelEndpointError as refused:
        # a voice the server cannot speak says why in a plain sentence (a locked model, a missing recording): that
        # sentence is what the caller shows, not the URL and the status around it
        if refused.status == 500 and refused.detail.startswith(SERVER_REFUSAL_PREFIX):
            raise NarrationUnavailable(refused.detail.removeprefix(SERVER_REFUSAL_PREFIX)) from refused
        raise
    try:
        samples, sample_rate = soundfile.read(file=io.BytesIO(wav), dtype="float32")
    except soundfile.LibsndfileError as not_audio:
        raise ModelEndpointError(url=f"{endpoint.base_url}/{SPEECH_PATH}", status=200,
                                 detail=f"the answer is not a WAV file: {not_audio}") from not_audio
    if samples.ndim > 1:
        samples = samples.mean(axis=1)
    _write_trimmed_animation(target=target, samples=samples, sample_rate=int(sample_rate))

    return target


def synthesize_speech(request: SpeechRequest) -> tuple[np.ndarray, int]:
    """Give me the samples and the sample rate `request.engine` speaks the request with, on this machine; Chatterbox
    follows the request's own delivery when it has one, else its mood's setting."""

    if request.engine not in ENGINES:
        raise NarrationUnavailable(build_unknown_engine_message(engine=request.engine))
    if request.engine == "chatterbox" and request.exaggeration is not None and request.cfg_weight is not None:
        delivery = chatterbox_speech_service.DeliverySettings(exaggeration=request.exaggeration,
                                                              cfg_weight=request.cfg_weight)
        base_voice, voice_speed = split_chatterbox_voice(request.voice)

        return chatterbox_speech_service.speak_chatterbox(text=request.text,
                                                          reference_clip=_make_reference_clip(base_voice),
                                                          speed=request.speed * voice_speed,
                                                          language=request.language,
                                                          delivery=delivery,
                                                          is_english_model=_should_use_english_model(
                                                              base_voice=base_voice, language=request.language))

    has_zonos3_numbers = request.controls is not None or request.control_spans is not None or request.steer is not None
    if request.engine == velvet_speech_service.VELVET_ENGINE and request.seed is not None and not has_zonos3_numbers:
        # a VelvetVoice line takes a take (its seed) and nothing else of a line's own voice numbers
        return _speak_velvet(text=request.text, voice=request.voice, speed=request.speed, language=request.language,
                             mood=request.mood, seed=request.seed)

    is_line_numbered = has_zonos3_numbers or request.seed is not None
    if is_line_numbered:
        if request.engine != zonos3_speech_service.ZONOS3_ENGINE:
            raise NarrationUnavailable(f"only ZONOS3-Mini takes a line's own voice numbers, seed, word spans and steer, not "
                                       f"{request.engine!r}: set the voice to a ZONOS3-Mini voice")

        return _speak_zonos3(text=request.text, voice=request.voice, speed=request.speed, language=request.language,
                             mood=request.mood or "calm", personality=request.personality, controls=request.controls,
                             seed=request.seed, control_spans=request.control_spans, steer=request.steer)

    if request.engine in PERSONALITY_ENGINES and request.personality:
        return ENGINES[request.engine](text=request.text, voice=request.voice, speed=request.speed,
                                       language=request.language, mood=request.mood or "calm",
                                       personality=request.personality)

    return ENGINES[request.engine](text=request.text, voice=request.voice, speed=request.speed,
                                   language=request.language, mood=request.mood or "calm")


def _find_voice_pace(voice: str,
                     language: str) -> float:
    """Give me the pace `voice` is spoken at: its own from `narration.zonos3.voiceSpeeds`, else the profile's for `language`."""

    narration = config.settings.narration
    _, bare_voice = split_engine_voice(voice)
    profile_speed = narration.language_speeds.get(language, narration.speed)

    return narration.zonos3.voice_speeds.get(bare_voice, profile_speed)


def speak_animation(text: str,
               language: str,
               mood: str = "calm",
               voice: str | None = None,
               speed_factor: float = 1.0,
               personality: str = "",
               seed: int | None = None) -> Path:
    """Give me the WAV of one animation spoken in `language` and `mood`, in `voice` (the narrator's when None), trimmed of
    edge silence; made once per distinct input. `seed` is the line's own voice take: a ZONOS3-Mini voice speaks the line with
    it, another take is another sound, and any other engine ignores it. The model server of `providers.speech.url` speaks it; NarrationUnavailable
    naming that setting when none is set. `speed_factor` times the language's pace makes a line that was misspoken sound
    again, since a voice that answers the same request with the same sound would give the same mistake. With a voice
    personality, each mood is spoken with its settings and its speed times the voice's pace."""

    engine, narrator_voice = find_voice(language)
    voice = voice or narrator_voice
    narration = config.settings.narration
    word_speaker = narration.word_speakers.get(voice)
    if word_speaker:
        recording = _find_single_word_recording(text=text, language=language, speaker=word_speaker)
        if recording is not None:
            return recording
    speed = (_find_voice_pace(voice=voice, language=language) * speed_factor
             * voice_personality_service.find_speed(personality=personality))
    # the voice is given the pronunciation list's respelling of each word it misreads ("eigenvector" said "eyegunvector");
    # the caller keeps `text` as written for the subtitles, and the animation is cached under what the voice was given
    spoken_text = pronunciation_service.build_voice_text(text=text, language=language)
    return _speak_through_speech_server(engine=engine, voice=voice, speed=speed, language=language, mood=mood,
                                        text=spoken_text, personality=personality, seed=seed)


def speak_controlled_line(text: str,
                          voice: str,
                          language: str,
                          numbers: ControlledLineSpec) -> Path:
    """Give me the WAV of one line ZONOS3-Mini speaks with its own voice numbers, seed and word spans (`numbers`), as one request to the
    speech server (a line is never cut into sentences, since its spans are by character place), cached under the server's URL
    and the whole request. `voice` is a ZONOS3-Mini voice, with or without the `zonos3:` in front of it."""

    speech_endpoint_list = model_endpoint_client.find_endpoints(kind="speech")
    if not speech_endpoint_list:
        raise NarrationUnavailable(model_endpoint_client.describe_missing_url(kind="speech"))
    named_engine, voice = split_engine_voice(voice)
    if named_engine and named_engine != zonos3_speech_service.ZONOS3_ENGINE:
        raise NarrationUnavailable(f"only ZONOS3-Mini takes a line's own voice numbers, seed and word spans, not "
                                   f"{named_engine!r}: set the style's voice to a ZONOS3-Mini voice")
    steer = numbers.steer
    if steer is None:
        steer = voice_personality_service.find_zonos3_steer(personality="")
    request = SpeechRequest(engine=zonos3_speech_service.ZONOS3_ENGINE, voice=voice, text=text, speed=1.0,
                            language=language, mood="", controls=numbers.controls, seed=numbers.seed, control_spans=numbers.control_spans,
                            steer=steer)

    return _speak_animation_through_server(endpoint=speech_endpoint_list[0], request=request)


def _speak_through_speech_server(engine: str,
                                 voice: str,
                                 speed: float,
                                 language: str,
                                 mood: str,
                                 text: str,
                                 personality: str = "",
                                 seed: int | None = None) -> Path:
    speech_endpoint_list = model_endpoint_client.find_endpoints(kind="speech")
    if not speech_endpoint_list:
        raise NarrationUnavailable(model_endpoint_client.describe_missing_url(kind="speech"))
    sentence_list = split_sentences(text)
    path_list = [_speak_animation_through_server(endpoint=speech_endpoint_list[0], request=_build_speech_request(
        engine=engine, voice=voice, speed=speed, language=language, mood=mood, text=sentence,
        personality=personality, seed=seed)) for sentence in sentence_list]

    return path_list[0] if len(path_list) == 1 else _join_sentences(path_list=path_list)


SENTENCE_END = re.compile(r"(?<=[.!?])" + srt_utils.NOT_IN_GERMAN_DATE   # a stop, a space, then a capital or a number,
                          + r"\s+(?=[A-Z0-9ÄÖÜÇŞİĞ\"“(])")             # never between "12." and "Dezember"


def split_sentences(text: str) -> list[str]:
    """Give me `text` cut into its sentences: at a full stop, a question or an exclamation mark followed by a space and a
    capital or a number ("3.5" and "e.g. this" stay whole); a text of one sentence comes back alone."""

    return [sentence for sentence in SENTENCE_END.split(text.strip()) if sentence] or [text]


def _join_sentences(path_list: list[Path]) -> Path:
    """Give me one WAV of the sentences' WAVs in order with `narration.sentence_gap_s` of silence between two: a voice that
    reads them as one text leaves a pause a listener does not hear; made once per distinct list and gap."""

    gap_s = config.settings.narration.sentence_gap_s
    key = hashlib.sha256(f"{gap_s}|{'|'.join(path.name for path in path_list)}".encode("utf-8")).hexdigest()[:24]
    target = CACHE_DIR / f"joined-{key}.wav"
    if target.is_file():
        return target
    piece_list, rate = [], None
    for path in path_list:
        samples, piece_rate = soundfile.read(path, dtype="float32")
        if rate is not None and piece_rate != rate:
            raise NarrationUnavailable(f"the sentences came back at {rate} and {piece_rate} Hz; one voice gives one rate")
        rate = piece_rate
        if piece_list:
            piece_list.append(np.zeros(int(round(gap_s * rate)), dtype=np.float32))
        piece_list.append(samples if samples.ndim == 1 else samples.mean(axis=1))
    partial = target.with_suffix(".partial.wav")
    soundfile.write(partial, np.concatenate(piece_list), rate)
    partial.replace(target)

    return target


def speak_with_engine(engine: str,
                      voice: str,
                      text: str,
                      language: str,
                      mood: str = "calm",
                      speed_factor: float = 1.0,
                      personality: str = "") -> Path:
    """Give me the WAV of `text` spoken by the named engine in `voice` at the language's speed times `speed_factor` (and the
    voice personality's speed), through the model server of `providers.speech.url`: for a caller that picks the engine itself
    (the studio's fast voice, Kokoro). NarrationUnavailable naming the setting when no server is named."""

    # the same respellings the video's own narration uses, so the studio's voice says "Ti" and the rest as the list says
    spoken_text = pronunciation_service.build_voice_text(text=text, language=language)
    speed = (_find_voice_pace(voice=voice, language=language) * speed_factor
             * voice_personality_service.find_speed(personality=personality))

    return _speak_through_speech_server(engine=engine, voice=voice, speed=speed, language=language, mood=mood,
                                        text=spoken_text, personality=personality)


def find_term_voice(language: str,
                    voice: str | None) -> str | None:
    """Give me the voice a new term is said in: the language's term voice, unless the animation's speaker already speaks in
    it (then the narrator's), or none is set (then the speaker's own)."""

    term_voice = config.settings.narration.term_voices.get(language)
    if term_voice is None:
        return voice
    if term_voice == voice:
        return find_voice(language)[1]

    return term_voice


def speak_lead_in(text: str,
                  language: str,
                  mood: str = "calm",
                  voice: str | None = None,
                  speed_factor: float = 1.0,
                  personality: str = "",
                  seed: int | None = None) -> Path:
    """Give me the WAV of the words leading to a new term, their last second or so slowed down with the pitch kept;
    made once per distinct input. `seed` is the line's voice take, as `speak_animation` takes it."""

    spoken = speak_animation(text=text, language=language, mood=mood, voice=voice, speed_factor=speed_factor,
                             personality=personality, seed=seed)
    info = soundfile.info(spoken)
    cut = max(0.0, info.duration - min(LEAD_IN_SLOW_S, info.duration * LEAD_IN_SLOW_SHARE))
    graph = (f"[0]atrim=0:{cut:.3f},asetpts=N/SR/TB[a];[0]atrim={cut:.3f},asetpts=N/SR/TB,atempo={LEAD_IN_TEMPO}[b];"
             "[a][b]concat=n=2:v=0:a=1")
    key = hashlib.sha256(f"{spoken.name}|{graph}".encode("utf-8")).hexdigest()[:24]
    target = CACHE_DIR / f"lead-in-{key}.wav"
    if target.is_file():
        return target
    partial = target.with_suffix(".partial.wav")
    command = ["ffmpeg", "-y", "-loglevel", "error", "-i", str(spoken), "-filter_complex", graph,
               "-ar", str(info.samplerate), "-ac", "1", "-c:a", "pcm_s16le", str(partial)]
    subprocess.run(args=command, check=True, capture_output=True)
    partial.replace(target)

    return target


def speak_term(text: str,
               language: str,
               mood: str = "calm",
               voice: str | None = None,
               speed_factor: float = 1.0,
               personality: str = "") -> Path:
    """Give me the WAV of a new technical term spoken like an animation, then said deeper, louder and with an echo, at the
    voice's own sample rate; made once per distinct input."""

    spoken_term = speak_animation(text=text, language=language, mood=mood, voice=voice, speed_factor=speed_factor,
                                  personality=personality)
    sample_rate = soundfile.info(spoken_term).samplerate
    effect = TERM_EFFECT.format(rate=sample_rate)
    # the spoken term's file name already stands for everything that made its sound
    key = hashlib.sha256(f"{spoken_term.name}|{effect}".encode("utf-8")).hexdigest()[:24]
    target = CACHE_DIR / f"term-{key}.wav"
    if target.is_file():
        return target
    partial = target.with_suffix(".partial.wav")
    command = ["ffmpeg", "-y", "-loglevel", "error", "-i", str(spoken_term), "-af", effect, "-ar", str(sample_rate),
               "-ac", "1", "-c:a", "pcm_s16le", str(partial)]
    subprocess.run(args=command, check=True, capture_output=True)
    partial.replace(target)

    return target
