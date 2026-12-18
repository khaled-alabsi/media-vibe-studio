"""Read a song's beats, its loudness and its drops, so every move and every cut of a music video lands on the music.

`read_song` listens to the song with librosa (a model-server package, found only when a song is read, so the program starts
without it) and gives its tempo, every beat's second, the strong beats (the first of each group of four) and the loudness
every tenth of a second, from 0 (quiet) to 1 (the loudest moment). `find_drops` and `build_drop_effects` read that loudness
without librosa: a drop is a place where the next 2 seconds are much louder than the last 2, and each drop gets an effect
drawn over the scene (lightning, a full-screen breaking glass, fire)."""

from __future__ import annotations

import importlib
from pathlib import Path

import numpy as np

__all__ = ["BEATS_PER_BAR", "LOUDNESS_STEP_SECONDS", "find_drops", "build_drop_effects", "read_song"]

LOUDNESS_STEP_SECONDS = 0.1                                   # one loudness value every tenth of a second
BEATS_PER_BAR = 4                                             # a bar is four beats; the first is the strong one
DROP_WINDOW_SECONDS = 2.0                                     # a drop is the next 2 seconds against the last 2
DROP_GAP_SECONDS = 8.0                                        # two drops are at least this far apart
MIN_DROP_JUMP = 0.08                                          # a jump in loudness under this share of the loudest is no drop
FIRE_SECONDS = 15.0                                           # the owner: "makes it last longer" (the fire on a guitar solo)
LIGHTNING = "lightning"
CRACK = "crack"                                               # the screen breaks into glass that falls; once a song, since it
                                                              # takes the singer away for the rest of its scene
FIRE = "fire"


def read_song(song_path: Path) -> dict:
    """Give me the tempo, the beat seconds, the strong beats and the loudness curve of the song at `song_path`:
    `{"song", "seconds", "tempo", "beats", "strong_beats", "loudness_step_seconds", "loudness"}`."""

    # a model-server package: the program that makes videos starts without it
    librosa = importlib.import_module("librosa")
    samples, rate = librosa.load(song_path, sr=None, mono=True)
    tempo, beat_array = librosa.beat.beat_track(y=samples, sr=rate, units="time")
    hop = int(rate * LOUDNESS_STEP_SECONDS)
    energy_array = librosa.feature.rms(y=samples, frame_length=hop * 2, hop_length=hop)[0]
    loudness_array = energy_array / max(float(energy_array.max()), 1e-9)

    return {"song": str(song_path), "seconds": round(len(samples) / rate, 3),
            "tempo": round(float(np.atleast_1d(tempo)[0]), 2),
            "beats": [round(float(value), 3) for value in beat_array],
            "strong_beats": [round(float(value), 3) for value in beat_array[::BEATS_PER_BAR]],
            "loudness_step_seconds": LOUDNESS_STEP_SECONDS,
            "loudness": [round(float(value), 3) for value in loudness_array]}


def find_drops(song_dict: dict,
               count: int) -> list[float]:
    """Give me the seconds of the `count` biggest jumps in the song's loudness (the next 2 seconds against the last 2), in
    time order, each moved to the nearest beat and at least 8 seconds from the one before; fewer when the song has fewer
    jumps that count. `song_dict` is what `read_song` gives."""

    step = song_dict["loudness_step_seconds"]
    loudness_array = np.asarray(song_dict["loudness"], dtype=float)
    window = int(round(DROP_WINDOW_SECONDS / step))
    jump_list = []
    for index in range(window, len(loudness_array) - window):
        jump = loudness_array[index:index + window].mean() - loudness_array[index - window:index].mean()  # next 2 s - last 2 s
        jump_list.append((float(jump), index * step))
    chosen_list: list[float] = []
    for jump, second in sorted(jump_list, reverse=True):
        if len(chosen_list) == count or jump < MIN_DROP_JUMP:
            break
        if all(abs(second - other) >= DROP_GAP_SECONDS for other in chosen_list):
            chosen_list.append(second)
    beat_array = np.asarray(song_dict["beats"], dtype=float)
    snapped_list = [float(beat_array[np.argmin(np.abs(beat_array - second))]) if len(beat_array) else second
                    for second in chosen_list]

    return sorted(round(second, 3) for second in snapped_list)


def build_drop_effects(drop_second_list: list[float]) -> list[dict]:
    """Give me an effect for each drop: the first is lightning, the next a full-screen breaking glass, the next fire that
    burns 15 seconds, then lightning again. Glass and fire come once, since a broken screen takes the singer away for the
    rest of its scene and a second fire would burn over the first."""

    effect_cycle = [LIGHTNING, CRACK, FIRE]
    drop_list = []
    for number, second in enumerate(drop_second_list):
        effect = effect_cycle[number] if number < len(effect_cycle) else LIGHTNING
        drop = {"at": second, "effect": effect}
        if effect == FIRE:
            drop["seconds"] = FIRE_SECONDS
        drop_list.append(drop)

    return drop_list
