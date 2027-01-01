"""The sounds a scene names for itself: one file of the project's media laid at one moment of one animation, quiet under the
voice, where the picture shows what makes the sound (cards on a table, a judge's hammer). A project lists them on a scene:
`sounds: [{"file": "resource:cards.wav", "animation": 4, "at": 0.3, "level": -18, "shows": "the cards on the table"}]`. They
play also in a video whose playbook turns the automatic effects off, since each one is chosen by hand."""

from __future__ import annotations

import subprocess
from pathlib import Path

import numpy as np

RESOURCE_PREFIX = "resource:"                                 # how a project names a file of its own media
LOUDEST_LEVEL_DB = -6.0                                       # nearer to the voice than this, a sound covers its words
QUIETEST_LEVEL_DB = -40.0                                     # below this nobody hears it on a phone
FADE_IN_S = 0.01                                              # no click at its start, and a knock stays a knock
FADE_OUT_S = 0.15                                             # no hard end (constitution rule 36)
DECODE_TIMEOUT_S = 60


def _is_number_between(value: object,
                       low: float,
                       high: float) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and low <= value <= high


def _list_sound_faults(sound: dict,
                       animation_count: int) -> list[str]:
    """Give me what is wrong with one sound of a scene that has `animation_count` animations."""

    fault_list = []
    if not str(sound.get("file") or "").startswith(RESOURCE_PREFIX):
        fault_list.append("its `file` is no file of the project: write it as `resource:<file>`")
    if not _is_number_between(value=sound.get("animation"), low=1, high=animation_count):
        fault_list.append(f"the scene has no animation {sound.get('animation')}: it has {animation_count}")
    if not _is_number_between(value=sound.get("at"), low=0, high=0.99):
        fault_list.append("its `at` is the share of the animation it starts at, from 0 to 0.99")
    if not _is_number_between(value=sound.get("level"), low=QUIETEST_LEVEL_DB, high=LOUDEST_LEVEL_DB):
        fault_list.append(f"its `level` is its loudness against the voice, from {QUIETEST_LEVEL_DB:.0f} to {LOUDEST_LEVEL_DB:.0f} dB")
    if not str(sound.get("shows") or "").strip():
        fault_list.append("its `shows` is empty: write what on the picture makes it, or leave the sound out")

    return fault_list


def _load_sound(sound_file: Path,
                rate: int) -> np.ndarray:
    """Give me the file's sound on one channel, `rate` samples a second."""

    completed = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", str(sound_file), "-ac", "1", "-ar", str(rate),
                                "-f", "f32le", "-"], capture_output=True, check=True, timeout=DECODE_TIMEOUT_S)

    return np.frombuffer(completed.stdout, dtype=np.float32)


def _fade_ends(sound: np.ndarray,
               rate: int) -> np.ndarray:
    """Give me the sound with a soft start and a soft end."""

    fade_in_count = min(len(sound), int(FADE_IN_S * rate))
    fade_out_count = min(len(sound), int(FADE_OUT_S * rate))
    faded = sound.astype(np.float32).copy()
    faded[:fade_in_count] *= np.linspace(start=0, stop=1, num=fade_in_count, dtype=np.float32)
    faded[len(faded) - fade_out_count:] *= np.linspace(start=1, stop=0, num=fade_out_count, dtype=np.float32)

    return faded


def list_refusals(project: dict) -> list[str]:
    """Give me what is wrong with the sounds the project's scenes name, one sentence each."""

    refusal_list = []
    for position, scene in enumerate(project["scenes"], start=1):
        for number, sound in enumerate(scene.get("sounds") or [], start=1):
            fault_list = _list_sound_faults(sound=sound, animation_count=len(scene.get("animations") or []))
            refusal_list += [f"scene {position} ({scene.get('title', '')}), sound {number}: {fault}" for fault in fault_list]

    return refusal_list


def build_sound_plan(placed: list[dict],
                     timing_by_slug: dict,
                     direction: dict) -> list[tuple[float, str, float]]:
    """Give me (second in the video, file name, dB against the voice) for every sound the direction's scenes name."""

    sounds_by_slug = {scene["id"]: scene.get("sounds") or [] for scene in direction.get("scenes", [])}
    planned = []
    for scene in placed:
        if "agendaReturn" in scene:                           # the agenda shown again has no words and no sounds
            continue
        for sound in sounds_by_slug.get(scene["slug"], []):
            animation = timing_by_slug[scene["slug"]]["animations"][sound["animation"] - 1]
            second = scene["start"] + animation["start"] + sound["at"] * (animation["end"] - animation["start"])
            planned.append((second, sound["file"].removeprefix(RESOURCE_PREFIX), float(sound["level"])))

    return planned


def lay_sounds(narration: np.ndarray,
               rate: int,
               sound_list: list[tuple[float, np.ndarray, float]]) -> np.ndarray:
    """Give me the narration with each sound added at its second, its loudest moment as many dB from the voice's as it says."""

    mixed = narration.astype(np.float32).copy()
    voice_peak = float(np.max(np.abs(narration))) or 1.0
    for second, sound, level_db in sound_list:
        first = int(round(second * rate))
        fitting = sound[:max(0, len(mixed) - first)]
        if not len(fitting):
            continue
        sound_peak = float(np.max(np.abs(fitting))) or 1.0
        gain = voice_peak * 10 ** (level_db / 20) / sound_peak
        mixed[first:first + len(fitting)] += _fade_ends(sound=fitting, rate=rate) * gain

    return mixed


def add_placed_sounds(narration: np.ndarray,
                      rate: int,
                      planned: list[tuple[float, str, float]],
                      media_dir: Path) -> np.ndarray:
    """Give me the narration with every planned sound of `media_dir` laid into it."""

    sound_list = [(second, _load_sound(sound_file=media_dir / file_name, rate=rate), level_db)
                  for second, file_name, level_db in planned]

    return lay_sounds(narration=narration, rate=rate, sound_list=sound_list)
