"""The voice engines the program asks its model server for, by name, and what each one takes with a line."""

from __future__ import annotations

KOKORO_ENGINE = "kokoro"
PIPER_ENGINE = "piper"
CHATTERBOX_ENGINE = "chatterbox"
POCKET_TURKISH_ENGINE = "pocket"
EMA_ENGINE = "ema"                                            # its one voice is named with the engine: `ema:lightning`
POCKET_ENGLISH_ENGINE = "pocket_en"
TINY_VOCA_ENGINE = "tiny-voca"
MING_ENGINE = "ming"
NANO_ENGINE = "nano"
HIGGS_ENGINE = "higgs"                                        # its voices are named with the engine: `higgs:arabic-thaddeus`
ZONOS3_ENGINE = "zonos3"
VELVET_ENGINE = "velvet"                                      # its voices are named with the engine: `velvet:alba`
ENGINE_NAMES = frozenset({KOKORO_ENGINE, PIPER_ENGINE, CHATTERBOX_ENGINE, POCKET_TURKISH_ENGINE, EMA_ENGINE,
                          POCKET_ENGLISH_ENGINE, TINY_VOCA_ENGINE, MING_ENGINE, NANO_ENGINE, HIGGS_ENGINE, ZONOS3_ENGINE, VELVET_ENGINE})

# the engines whose sound changes with an animation's mood
MOOD_ENGINES = frozenset({CHATTERBOX_ENGINE, POCKET_TURKISH_ENGINE, ZONOS3_ENGINE})
# the engines that speak a line in its own take (the request's seed)
TAKE_ENGINES = frozenset({ZONOS3_ENGINE, VELVET_ENGINE})
# the engines a voice personality sets the moods of, besides Chatterbox (whose request carries the personality's numbers itself)
PERSONALITY_ENGINES = frozenset({ZONOS3_ENGINE})
# a presenter face's own voice is a Kokoro voice id, spoken by Kokoro itself or copied by Chatterbox
KOKORO_VOICE_ENGINES = frozenset({KOKORO_ENGINE, CHATTERBOX_ENGINE})
# an engine taken out of the program, and why: a setting or a project's voice an earlier run saved under its name is refused
# with this sentence, never read as a voice of another engine
RETIRED_ENGINE_REASON_DICT = {"qwen3-tts": "Qwen3-TTS is not recommended and is never used"}

NANO_VOICES = frozenset({"owner-nano"})                       # the voices only the Nano engine speaks (the owner's voice)
