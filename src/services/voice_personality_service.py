"""Voice personalities: the files of `assets/voice-personalities/` that say who a speaker is, which mood each kind of line gets,
and how each voice engine speaks every mood. A project or a run names one by its file's name (`iri`); the voice then speaks each
mood with that personality's numbers and sentences instead of the default table of `playbook.default.json`, and a worker
gives the lines their moods by the personality's rules. `custom` is no personality: the person writes the mood tags in the words
themselves, and the default table speaks them."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

import config
from models.voice_personality import LINE_KINDS, VoicePersonalitySpec
from models.voice_personality_errors import VoicePersonalityUnknown
from models.zonos3_steer_settings import Zonos3SteerSettings

PERSONALITY_DIR = config.PLAYBOOK_ROOT / "assets" / "voice-personalities"
CUSTOM_PERSONALITY = "custom"                                 # the menu's choice for "I write the mood tags myself"
KIND_WORDS = {"greeting": "a greeting", "number": "a number", "question": "a question", "goodResult": "a good result",
              "badResult": "a bad result", "goodbye": "a goodbye", "fact": "a plain fact"}   # a kind of line as the workers' text says it

__all__ = ["CUSTOM_PERSONALITY", "VoicePersonalityUnknown", "list_personality_ids", "load_personality", "list_personalities",
           "find_chatterbox_moods", "find_qwen3_moods", "find_zonos3_moods", "find_zonos3_steer", "find_speed", "find_mood_for_kind",
           "build_worker_text", "is_personality"]


@lru_cache(maxsize=None)
def _read_personality_file(path: Path) -> VoicePersonalitySpec:
    return VoicePersonalitySpec.model_validate(json.loads(path.read_text(encoding="utf-8")))


def _find_personality_files() -> list[Path]:
    return sorted(PERSONALITY_DIR.glob("*.json"))


def list_personalities() -> list[VoicePersonalitySpec]:
    """Give me every personality in the folder, in the order its menu shows them."""

    personality_list = [_read_personality_file(path) for path in _find_personality_files()]

    return sorted(personality_list, key=lambda personality: personality.place)


def list_personality_ids() -> list[str]:
    """Give me the names of the personalities, in the order its menu shows them."""

    return [personality.id for personality in list_personalities()]


def is_personality(name: str) -> bool:
    """Is `name` a personality of the folder (not empty, and not `custom`)?"""

    return bool(name) and name != CUSTOM_PERSONALITY and (PERSONALITY_DIR / f"{name}.json").is_file()


def load_personality(name: str) -> VoicePersonalitySpec:
    """Give me the personality named `name`; one that is not in the folder is refused by name, with the ones there are."""

    path = PERSONALITY_DIR / f"{name}.json"
    if not path.is_file():
        raise VoicePersonalityUnknown(f"there is no voice personality {name!r}: the ones there are are "
                                      f"{', '.join(list_personality_ids())}")

    return _read_personality_file(path)


def _find_active_personality(name: str) -> VoicePersonalitySpec | None:
    """Give me the personality `name` names, or None for no personality or for `custom`."""

    if not name or name == CUSTOM_PERSONALITY:
        return None

    return load_personality(name=name)


def find_chatterbox_moods(personality: str) -> dict[str, config.ChatterboxDeliverySettings]:
    """Give me how Chatterbox speaks each mood: the default table, with the moods the personality sets spoken its way."""

    moods = dict(config.settings.narration.chatterbox_moods)
    active = _find_active_personality(name=personality)
    if active is not None:
        moods.update({mood: config.ChatterboxDeliverySettings(exaggeration=delivery.exaggeration, cfg_weight=delivery.cfg_weight)
                      for mood, delivery in active.chatterbox.items()})

    return moods


def find_qwen3_moods(personality: str) -> dict[str, str]:
    """Give me the sentence Qwen3-TTS is told for each mood: the default table, with the moods the personality sets worded its way."""

    moods = dict(config.settings.narration.qwen3_tts.moods)
    active = _find_active_personality(name=personality)
    if active is not None:
        moods.update(active.qwen3_tts)

    return moods


def find_zonos3_moods(personality: str) -> dict[str, dict[str, float]]:
    """Give me the emotion numbers ZONOS3-Mini is given for each mood: the default table, with the moods the personality sets
    given its own numbers."""

    moods = dict(config.settings.narration.zonos3.moods)
    active = _find_active_personality(name=personality)
    if active is not None:
        moods.update(active.zonos3)

    return moods


def find_zonos3_steer(personality: str) -> Zonos3SteerSettings | None:
    """Give me how ZONOS3-Mini's emotion numbers are released over a line: the personality's own `zonos3Steer`, else
    `narration.zonos3.steer`, else None (no release: the numbers keep full strength all through the line)."""

    active = _find_active_personality(name=personality)
    if active is not None and active.zonos3_steer is not None:
        return active.zonos3_steer

    return config.settings.narration.zonos3.steer


def find_speed(personality: str) -> float:
    """Give me how many times the voice's own pace the personality speaks at (1.0 for no personality)."""

    active = _find_active_personality(name=personality)

    return active.speed if active is not None else 1.0


def find_mood_for_kind(personality: str,
                       kind: str) -> str:
    """Give me the mood the personality gives a line of this kind (`greeting`, `number`, `question`, `goodResult`, `badResult`,
    `goodbye` or `fact`); a kind that is not one of these is refused by name."""

    if kind not in LINE_KINDS:
        raise ValueError(f"{kind!r} is not a kind of line: the kinds are {', '.join(LINE_KINDS)}")
    active = load_personality(name=personality)

    return active.mood_by_kind.model_dump(by_alias=True)[kind]


def build_worker_text(personality: str) -> str:
    """Give me what a worker who gives the lines their moods reads about the personality: who she is, the mood of each kind of
    line, her rules, and some example lines with their moods."""

    active = load_personality(name=personality)
    by_kind = active.mood_by_kind.model_dump(by_alias=True)
    kind_lines = "\n".join(f"- {KIND_WORDS[kind]}: {by_kind[kind]}" for kind in LINE_KINDS)
    rule_lines = "\n".join(f"- {rule}" for rule in active.rules)
    example_lines = "\n".join(f"- ({example.mood}) {example.text}" for example in active.examples)

    return (f"The voice personality is {active.title}. {active.who}\n\nThe mood of each kind of line:\n{kind_lines}\n\n"
            f"Her rules:\n{rule_lines}\n\nExample lines, with the mood each is said in:\n{example_lines}")
