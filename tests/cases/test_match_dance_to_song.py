"""A dance finds the speed at which its strong points meet the beat, and the place of the song that is as lively as it is."""

import sys
from pathlib import Path

import numpy as np

from support import harness

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts" / "song-videos"))

import match_dance_to_song

FPS = 24
GAP = 0.5           # seconds between two beats at 120 beats a minute
SONG_SECONDS = 40


def _build_song(loud_from: float, loud_to: float) -> dict:
    """Give me a song that is loud and has drums only between two seconds."""

    second_array = np.arange(0, SONG_SECONDS, 1 / 30)
    loud_array = np.where((second_array >= loud_from) & (second_array < loud_to), 0.8, 0.1)
    drum_list = [{"t": float(t), "s": 1.0} for t in np.arange(loud_from, loud_to, GAP)]

    return {"tempo": 60 / GAP, "fps": 30, "seconds": SONG_SECONDS, "loudness": loud_array.tolist(), "bands": np.tile(loud_array[:, None], (1, 24)).tolist(), "kicks": drum_list, "snares": []}


def _draw_steps(step_seconds: float, seconds: float) -> np.ndarray:
    """Give me the movement of a dancer who hurries and stands still once in every step."""

    second_array = np.arange(0, seconds, 1 / FPS)

    return 1 + np.cos(2 * np.pi * second_array / step_seconds + np.pi)


def test_each_step_ends_in_one_strong_point():
    point_list = match_dance_to_song.find_strong_points(movement_array=_draw_steps(step_seconds=1.0, seconds=6), fps=FPS)
    second_list = [point.second for point in point_list]
    harness.check("the dancer comes to rest once a second", second_list == [1.0, 2.0, 3.0, 4.0, 5.0], str(second_list))


def test_a_dance_slower_than_the_song_is_played_faster():
    second_array = np.arange(1, 12) * 0.6     # a step each 0.6 seconds, and the song has a beat each 0.5
    tempo = match_dance_to_song.find_tempo(second_array=second_array, strength_array=np.ones(11), gap=GAP)
    harness.check("1.2 times as fast", abs(tempo.speed - 1.2) < 0.03, str(tempo))
    harness.check("every step lies on a beat", tempo.share == 1.0, str(tempo))


def test_a_dance_is_not_played_faster_than_it_may_be():
    second_array = np.arange(1, 12) * 0.6
    tempo = match_dance_to_song.find_tempo(second_array=second_array, strength_array=np.ones(11), gap=GAP, fastest=1.1)
    harness.check("1.1 at most, though 1.2 fits better", tempo.speed <= 1.1 + 1e-6, str(tempo))


def test_the_part_of_a_long_clip_that_meets_the_beat_is_found():
    random = np.random.default_rng(seed=3)
    noise_array = np.repeat(random.uniform(low=0.2, high=2.0, size=50), 6)[:240]                  # ten seconds of jerks beside every beat
    movement_array = np.concatenate([noise_array, _draw_steps(step_seconds=GAP, seconds=10)])     # then ten seconds on the beat
    first = match_dance_to_song.find_window(movement_array=movement_array, fps=FPS, gap=GAP, window=8, fastest=1.0)
    harness.check("it begins when the steps do", 9.5 <= first <= 12, str(first))


def test_a_dance_with_no_steady_step_is_laid_on_the_beats_by_small_changes_of_pace_defect():
    # Defect: a dance whose steps are not all equally long met the beat no better than chance at any single speed, and every guide for a long solo was refused.
    # Now the pace changes a little from one strong point to the next, never more than a viewer can miss, and each lies on a beat.
    second_list = [0.55, 1.0, 1.58, 2.05, 2.52, 3.1, 3.55]
    point_list = [match_dance_to_song.StrongPointRecord(second=second, strength=1.0) for second in second_list]
    path = match_dance_to_song.find_beat_path(point_list=point_list, gap=GAP, beats=8, seconds=5)
    beat_list = [beat for beat, _ in path.stop_list]
    harness.check("each step has its own beat", beat_list == [1, 2, 3, 4, 5, 6, 7], str(path))
    harness.check("the pace stays where nobody sees it change",
                  match_dance_to_song.SLOWEST_PATH <= path.slowest and path.fastest <= match_dance_to_song.FASTEST_PATH, str(path))


def test_a_clip_too_short_for_the_beats_gets_no_path():
    point_list = [match_dance_to_song.StrongPointRecord(second=second, strength=1.0) for second in (0.5, 1.0, 1.5)]
    path = match_dance_to_song.find_beat_path(point_list=point_list, gap=GAP, beats=16, seconds=2)
    harness.check("two seconds cannot fill eight", path is None, str(path))


def test_strong_points_at_random_are_told_from_a_dance_on_the_beat():
    chance = match_dance_to_song.measure_chance(second_array=np.arange(1, 25) * GAP, strength_array=np.ones(24), gap=GAP)
    harness.check("chance stays clearly below the whole", chance < 0.65, str(chance))


def test_the_dance_goes_to_the_loud_part_with_drums_and_not_to_the_quiet_one():
    movement_array = _draw_steps(step_seconds=GAP, seconds=8)
    point_list = match_dance_to_song.find_strong_points(movement_array=movement_array, fps=FPS)
    place_list = match_dance_to_song.find_places(point_list=point_list,
                                                 movement_array=movement_array,
                                                 fps=FPS,
                                                 tempo=match_dance_to_song.TempoRecord(speed=1.0, late=0.0, share=1.0),
                                                 song=_build_song(loud_from=20, loud_to=30),
                                                 song_beat_array=np.arange(0, SONG_SECONDS, GAP),
                                                 step=4)
    best, quiet = place_list[0], next(place for place in place_list if place.first_beat == 0)
    harness.check("it lies inside the loud part", 20 <= best.second <= 22, str(best))
    harness.check("every strong point meets a drum there", best.kick_share == 1.0, str(best))
    harness.check("none does in the quiet part", quiet.kick_share == 0.0, str(quiet))


def test_the_beats_are_the_measured_ones_and_not_those_of_the_tempo_defect():
    # Defect: the places were counted by the tempo the song was asked for, 136, while the song has 134.4: a place near its end lay two seconds beside the beat.
    # Now the measured beats are read, and those before the first measured one go on backwards in the same step.
    song = {"tempo": 136.0, "steadyBeats": (3.13 + np.arange(380) * 0.4464).tolist()}
    beat_array = match_dance_to_song.list_beats(song=song, zero=0.45)
    harness.check("beat 0 lies where the scene has it", abs(beat_array[0] - 0.4516) < 1e-3, str(beat_array[0]))
    harness.check("beat 384 lies at its measured second", abs(beat_array[384] - (0.4516 + 384 * 0.4464)) < 1e-3, str(beat_array[384]))


def test_a_dance_that_grows_goes_where_the_song_grows():
    second_array = np.arange(0, 8, 1 / FPS)
    movement_array = _draw_steps(step_seconds=GAP, seconds=8) * np.where(second_array < 4, 0.6, 2.0)
    song = _build_song(loud_from=20, loud_to=36)
    song["kicks"] = [{"t": float(t), "s": 1.0} for t in np.arange(0, SONG_SECONDS, GAP)]      # the drums play everywhere: only the loudness tells the places apart
    place_list = match_dance_to_song.find_places(point_list=match_dance_to_song.find_strong_points(movement_array=movement_array, fps=FPS),
                                                 movement_array=movement_array,
                                                 fps=FPS,
                                                 tempo=match_dance_to_song.TempoRecord(speed=1.0, late=0.0, share=1.0),
                                                 song=song,
                                                 song_beat_array=np.arange(0, SONG_SECONDS, GAP),
                                                 step=4)
    harness.check("the song gets loud in the middle of the dance", place_list[0].second == 16.0, str(place_list[0]))
