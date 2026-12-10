"""Speak an animation with Kyutai's English Pocket TTS (the `pocket-tts` package, CC-BY-4.0 weights): a small voice that runs
on the CPU and speaks in one of its built-in voices, or copies a voice from a recording.

This is not the Turkish voice (`pocket_speech_service`): another package, another model, English only."""

from __future__ import annotations

import importlib
import os
import re
from functools import lru_cache
from pathlib import Path

import numpy as np

import config
from services import memory_release_service

POCKET_ENGLISH_ENGINE = "pocket_en"                           # the engine name this voice is spoken under
VOICE_PREFIX = "pocket-"                                      # a voice the studio's page offers: `pocket-jean`, `pocket-copy`
COPY_VOICE = "pocket-copy"                                    # the voice that copies the recording named in the settings
CLONE_RECORDING_ENV = "MVS_POCKET_CLONE_WAV"                  # names the recording `pocket-copy` copies, on the server's computer
SEED = 7                                                      # the same line comes out the same, so the cache holds
CLONE_LOCKED_SENTENCE = ("This voice copies a recording; its model is locked on Hugging Face until your token may read "
                         "gated models (accept the terms at huggingface.co/kyutai/pocket-tts, then log in there)")
# a number standing on its own: "202", "1,280", "29.5", "48%", "1M"; never one inside a name ("Q3_K_XL", "v2.1")
SPOKEN_NUMBER = re.compile(r"(?<![\w.,])(\d{1,3}(?:,\d{3})+|\d+)(?:\.(\d+))?(?!\d|,\d|\.\d)(%?)")
ONE_WORD_LIST = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve",
                 "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen"]
TENS_WORD_LIST = ["", "", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"]
SCALE_WORD_LIST = [(1_000_000_000, "billion"), (1_000_000, "million"), (1_000, "thousand")]


class PocketEnglishUnavailable(RuntimeError):
    """The voice cannot speak this line: the message says why in plain words."""


@lru_cache(maxsize=1)
def _load_model():
    # imported here: a model package, which only the model server's computer has
    pocket_tts = importlib.import_module("pocket_tts")

    return pocket_tts.TTSModel.load_model()


@lru_cache(maxsize=8)
def _load_voice_state(voice_source: str):
    """Give me the model's state for a built-in voice name, or for the recording at the path `voice_source` (made once)."""

    model = _load_model()
    path = Path(voice_source)
    if path.is_file():
        if not model.has_voice_cloning:
            raise PocketEnglishUnavailable(CLONE_LOCKED_SENTENCE)

        return model.get_state_for_audio_prompt(path, truncate=True)

    return model.get_state_for_audio_prompt(voice_source)


def is_pocket_english_loaded() -> bool:
    """Is the English Pocket voice in memory?"""

    return _load_model.cache_info().currsize > 0


def load_pocket_english() -> None:
    """Load the English Pocket voice into memory now, so its next line starts at once."""

    _load_model()


def release_pocket_english() -> None:
    """Free the memory the English Pocket voice and the voices it prepared hold."""

    _load_voice_state.cache_clear()
    _load_model.cache_clear()
    memory_release_service.release_unused_memory()


def find_builtin_names() -> list[str]:
    """Give me the names of the voices Pocket TTS ships (`jean`, `alba`), in alphabetical order."""

    utils = importlib.import_module("pocket_tts.utils.utils")

    return sorted(utils._ORIGINS_OF_PREDEFINED_VOICES)


def _say_below_thousand(value: int) -> str:
    hundreds, rest = divmod(value, 100)
    tens, ones = divmod(rest, 10)
    rest_words = ONE_WORD_LIST[rest] if rest < 20 else TENS_WORD_LIST[tens] + (f"-{ONE_WORD_LIST[ones]}" if ones else "")
    if not hundreds:
        return rest_words
    hundred_words = f"{ONE_WORD_LIST[hundreds]} hundred"

    return f"{hundred_words} and {rest_words}" if rest else hundred_words


def _say_whole_number(value: int) -> str:
    if value == 0:
        return ONE_WORD_LIST[0]
    word_list = []
    for scale, scale_word in SCALE_WORD_LIST:
        if value >= scale:
            count, value = divmod(value, scale)
            word_list.append(f"{_say_whole_number(value=count)} {scale_word}")
    if value:
        word_list.append(_say_below_thousand(value=value))

    return " ".join(word_list)


def _say_number_match(match: re.Match) -> str:
    whole_text, decimal_text, percent_sign = match.groups()
    words = _say_whole_number(value=int(whole_text.replace(",", "")))
    if decimal_text:
        words += " point " + " ".join(ONE_WORD_LIST[int(digit)] for digit in decimal_text)
    if percent_sign:
        words += " percent"
    # "1M" is said "one M": the letters after a number stay a word of their own
    if match.string[match.end():match.end() + 1].isalpha():
        words += " "

    return words


def build_spoken_text(text: str) -> str:
    """Give me `text` with every number written as words ("202" as "two hundred and two"): Pocket TTS says digits wrong
    ("202" came out "two", "29.5" "two nine"), and says number words right."""

    return SPOKEN_NUMBER.sub(repl=_say_number_match, string=text)


def is_pocket_english_voice(voice: str) -> bool:
    """Is `voice` one the studio's page offers for this engine (`pocket-jean`, `pocket-copy`)?"""

    return voice.startswith(VOICE_PREFIX)


def split_voice_speed(voice: str) -> tuple[str, float]:
    """Give me the voice without its speed and the speed factor it is spoken at: `pocket-copy@1.3` is the voice `pocket-copy`
    at 1.3 times the pace; a voice with no `@` speaks at 1.0, and `pocket-copy` at the settings' `cloneSpeed` (the owner asked
    for his own voice a bit faster)."""

    base, separator, text = voice.partition("@")
    if not separator:
        return voice, (config.settings.narration.pocket_english.clone_speed if base == COPY_VOICE else 1.0)
    try:
        factor = float(text)
    except ValueError:
        factor = 0.0
    if factor <= 0:
        raise PocketEnglishUnavailable(f"the speed after @ in {voice!r} must be a number above 0, such as {base}@1.15")

    return base, factor


def find_voice_source(voice: str) -> str:
    """Give me what Pocket TTS is given for `voice`: a built-in voice's name, or the path of the recording to copy. `voice` is a
    built-in name (`jean`), the same with the page's prefix (`pocket-jean`), `pocket-copy` (the recording the settings
    name), or the path of a WAV file."""

    if voice == COPY_VOICE:
        recording = os.environ.get(CLONE_RECORDING_ENV) or config.settings.narration.pocket_english.clone_recording
        if not recording:
            raise PocketEnglishUnavailable(f"no recording is set for the voice that copies one: set "
                                           f"`narration.pocketEnglish.cloneRecording` in playbook.local.json, or {CLONE_RECORDING_ENV}")
        if not Path(recording).is_file():
            raise PocketEnglishUnavailable(f"the recording to copy is not at {recording}")

        return recording
    if Path(voice).is_file():
        return voice
    name = voice.removeprefix(VOICE_PREFIX)
    builtin_names = find_builtin_names()
    if name not in builtin_names:
        raise PocketEnglishUnavailable(f"Pocket TTS has no voice {voice!r}: its voices are {', '.join(builtin_names)}, or the "
                                       f"path of a WAV recording to copy")

    return name


def speak_pocket_english(text: str,
                         voice: str) -> tuple[np.ndarray, int]:
    """Give me `text` spoken in `voice` (without its `@speed`) as mono samples and their rate (24 kHz); Pocket TTS has no mood
    and no speed, the caller applies a speed."""

    voice_source = find_voice_source(voice)
    voice_state = _load_voice_state(voice_source)
    model = _load_model()
    torch = importlib.import_module("torch")
    torch.manual_seed(SEED)
    audio = model.generate_audio(voice_state, text, copy_state=True)

    return np.asarray(audio.detach().cpu().numpy(), dtype=np.float32).reshape(-1), int(model.sample_rate)
