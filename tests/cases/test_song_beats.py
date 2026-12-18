"""A song's beats, loudness and drops, read so every move and cut of a music video lands on the music. The song is made here:
a click track of 120 a minute whose second half is five times louder, so its one drop is at 8 seconds."""

from __future__ import annotations

import tempfile
from pathlib import Path

import numpy as np
import soundfile

from support import harness

from services import song_beats_service

RATE = 22050
CLICK_SECONDS = 0.05
SONG_SECONDS = 16.0
DROP_SECOND = 8.0


def _build_click_track() -> Path:
    """Write a 16 s click track at 120 a minute, quiet for 8 s and then five times louder, and give me its path."""

    samples = np.zeros(int(RATE * SONG_SECONDS), dtype=np.float32)
    click = np.sin(2 * np.pi * 1000 * np.arange(int(RATE * CLICK_SECONDS)) / RATE).astype(np.float32)
    for beat in range(int(SONG_SECONDS * 2)):
        start = int(beat * 0.5 * RATE)
        level = 0.2 if beat * 0.5 < DROP_SECOND else 1.0
        samples[start:start + len(click)] += level * click
    path = Path(tempfile.mkdtemp()) / "clicks.wav"
    soundfile.write(path, samples, RATE)

    return path


def _build_song_dict() -> dict:
    """Give me what `read_song` gives for a song whose beats are every half second, with the drop's loudness jump."""

    step = song_beats_service.LOUDNESS_STEP_SECONDS
    loudness_list = [0.2 if index * step < DROP_SECOND else 1.0 for index in range(int(SONG_SECONDS / step))]
    beat_list = [round(beat * 0.5, 3) for beat in range(int(SONG_SECONDS * 2))]

    return {"seconds": SONG_SECONDS, "beats": beat_list, "strong_beats": beat_list[::4], "loudness_step_seconds": step,
            "loudness": loudness_list}


def test_a_click_track_gives_its_tempo_its_beats_its_strong_beats_and_its_loudness():
    if not harness.has_model_packages("librosa"):
        return
    song_dict = song_beats_service.read_song(song_path=_build_click_track())
    harness.check("the song's seconds are read", abs(song_dict["seconds"] - SONG_SECONDS) < 0.01, str(song_dict["seconds"]))
    harness.check("the tempo is 120 a minute, or its half or double, as a beat tracker may count",
                  any(abs(song_dict["tempo"] - tempo) < 8 for tempo in (60, 120, 240)), str(song_dict["tempo"]))
    harness.check("beats are found, in time order inside the song",
                  len(song_dict["beats"]) >= 8 and song_dict["beats"] == sorted(song_dict["beats"])
                  and song_dict["beats"][-1] <= SONG_SECONDS, str(song_dict["beats"][:5]))
    harness.check("a strong beat is every fourth beat, starting with the first",
                  song_dict["strong_beats"] == song_dict["beats"][::4], str(song_dict["strong_beats"]))
    harness.check("the loudness is one value a tenth of a second, from 0 to 1, and the loud half is louder",
                  song_dict["loudness_step_seconds"] == 0.1 and max(song_dict["loudness"]) == 1.0
                  and np.mean(song_dict["loudness"][100:]) > 2 * np.mean(song_dict["loudness"][:60]),
                  f"{max(song_dict['loudness'])} {len(song_dict['loudness'])}")


def test_the_drop_is_where_the_next_two_seconds_are_much_louder_than_the_last_two_and_lands_on_a_beat():
    song_dict = _build_song_dict()
    drop_list = song_beats_service.find_drops(song_dict=song_dict, count=3)
    harness.check("the one jump is found, on the beat at 8 s", drop_list == [DROP_SECOND], str(drop_list))


def test_two_drops_are_at_least_eight_seconds_apart_and_a_flat_song_has_none():
    step = song_beats_service.LOUDNESS_STEP_SECONDS
    # loud from 8 s, quiet again from 20 s, loud again from 32 s: three jumps, the second a fall that is no drop
    loudness_list = [1.0 if 8 <= index * step < 20 or index * step >= 32 else 0.2 for index in range(int(48 / step))]
    song_dict = {"seconds": 48.0, "beats": [round(beat * 0.5, 3) for beat in range(96)], "strong_beats": [],
                 "loudness_step_seconds": step, "loudness": loudness_list}
    harness.check("both rises are drops, 24 s apart", song_beats_service.find_drops(song_dict=song_dict, count=5) == [8.0, 32.0],
                  str(song_beats_service.find_drops(song_dict=song_dict, count=5)))
    flat_dict = {**song_dict, "loudness": [0.5] * len(loudness_list)}
    harness.check("a song of one loudness has no drop", song_beats_service.find_drops(song_dict=flat_dict, count=5) == [],
                  str(song_beats_service.find_drops(song_dict=flat_dict, count=5)))


def test_each_drop_gets_an_effect_and_the_glass_and_the_fire_come_once():
    drop_list = song_beats_service.build_drop_effects(drop_second_list=[10.0, 30.0, 50.0, 70.0, 90.0])
    harness.check("the effects are lightning, glass, fire, then lightning again",
                  [drop["effect"] for drop in drop_list] == ["lightning", "crack", "fire", "lightning", "lightning"],
                  str(drop_list))
    harness.check("the fire burns 15 seconds and only the fire has a length",
                  [drop.get("seconds") for drop in drop_list] == [None, None, 15.0, None, None], str(drop_list))
    harness.check("the seconds are kept", [drop["at"] for drop in drop_list] == [10.0, 30.0, 50.0, 70.0, 90.0], str(drop_list))
