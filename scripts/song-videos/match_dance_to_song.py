"""Finds the place in a song where a dance looks natural: its strong points fall on the beats, and it is lively where the music is.

Usage: .venv/bin/python scripts/song-videos/match_dance_to_song.py <folder> <clip id> <song.json> --zero <second of the scene's beat 0> [--window 14.5 --least 12]
       [--from 0] [--to 13.6] [--best 6] [--step 4] [--beats 32]
With `--beats` it lays the dance on so many beats and changes its pace a little from one strong point to the next, so that each lies on a beat: it prints the share
that does and the list `onBeat` for the scene's move. A long dance needs this, for few dancers keep one beat for 15 seconds without music.
For the long solo give `--window` and `--least`: it then looks for the best 14.5 seconds of a longer clip that still last 12 seconds at the speed it finds.
It reads <folder>/<id>.mp4 with the masks cut_out_dancer.sh made, and the song's measurements from analyze_song.py. Use it on the guide before the filming, to
choose the dance and its place, and on the filmed clip after it, to read the last numbers. It prints:
  strong   the seconds of the clip in which a quick movement comes to its end, the strongest ones: there a viewer expects the kick
  speed    how fast the clip is played, between 0.7 and 1.4 times its own speed, with the beat it starts on moved by `late` beats
  on beat  the share of the strong points, weighed by their strength, that then lie on a beat, one in the middle between two beats counted half; `by chance` is what
           points strewn at random reach with the same choice of speeds. A dance that is not clearly above it has no beat the song could meet
  place    the beats of the scene the dance would fill, best first: `kicks` is the share of its strong points that meet a drum the song really has there,
           `lively` says how well its lively and calm moments follow the loud and quiet ones (1 the same, 0 nothing in common, below 0 against each other)
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import NamedTuple

import find_dance_loops
import numpy as np

SPEED_ARRAY = np.arange(0.70, 1.401, 0.01)   # a clip may be played so much slower or faster; the style dancing-music.md, "Loops"
LATE_ARRAY = np.arange(0.0, 1.0, 0.05)       # beats
NEAR_SECONDS = 0.05                          # of the song: a strong point this close to a beat looks as if it lies on it, a frame and a half of the video
BETWEEN_WORTH = 0.5                          # a strong point in the middle between two beats is half as good as one on a beat
LEAST_APART = 0.17                           # seconds of the clip between two strong points
SMOOTH_FRAMES = 3
LEAST_DROP = 0.25                            # of the clip's usual movement: a smaller calming down is no strong point
LEAST_DRUM = 0.5                             # of the song's strongest hit: a softer one is not heard as the beat
CHANCE_ROUNDS = 30
SLOWEST_PATH, FASTEST_PATH = 0.80, 1.25      # the pace between two strong points of a long dance: within it nobody sees that it changes
PACE_COST = 0.5                              # how much a pace beside the clip's own one counts against the share on the beat
LEAST_POINTS = 4                             # a dance with fewer has no beat to match
WINDOW_STEP = 0.5                            # seconds between two starts tried in a long clip


class StrongPointRecord(NamedTuple):
    """One moment in which a quick movement comes to its end."""

    second: float
    strength: float


class TempoRecord(NamedTuple):
    """How the clip has to be played for its strong points to meet the beat."""

    speed: float
    late: float
    share: float


class PlaceRecord(NamedTuple):
    """One place of the song the dance could fill."""

    first_beat: int
    last_beat: int
    second: float
    kick_share: float
    liveliness: float


class PathRecord(NamedTuple):
    """A long dance whose pace changes a little from strong point to strong point, so that they lie on the beats."""

    stop_list: list[tuple[float, float]]
    start: float
    end: float
    share: float
    slowest: float
    fastest: float


def list_beats(song: dict, zero: float) -> np.ndarray:
    """Give me the second of every beat from the scene's beat 0 on, as they were measured: the tempo a song was asked for is not quite the one it has."""

    measured_array = np.array(song.get("steadyBeats") or song["beats"])
    gap = float(np.median(np.diff(measured_array)))
    before_count = max(0, int(round((measured_array[0] - zero) / gap)))
    before_array = measured_array[0] - gap * np.arange(before_count, 0, -1)
    beat_array = np.concatenate([before_array, measured_array])

    return beat_array[int(np.abs(beat_array - zero).argmin()):]


def measure_movement(dancer_array: np.ndarray) -> np.ndarray:
    """Give me how much the dancer moves in every frame, measured against the usual movement of the clip."""

    step_array = np.abs(np.diff(dancer_array, axis=0)).mean(axis=(1, 2, 3))
    step_array = np.concatenate([step_array[:1], step_array])
    smooth_array = np.convolve(np.pad(step_array, SMOOTH_FRAMES // 2, mode="edge"), np.ones(SMOOTH_FRAMES) / SMOOTH_FRAMES, mode="valid")

    return smooth_array / (float(np.median(smooth_array)) or 1.0)


def find_strong_points(movement_array: np.ndarray, fps: float) -> list[StrongPointRecord]:
    """Give me the moments in which a quick movement comes to its end, each as strong as the movement before it falls."""

    reach = max(1, round(LEAST_APART * fps))
    point_list = []
    for frame in range(1, len(movement_array) - 1):
        around_array = movement_array[max(0, frame - reach // 2):frame + reach // 2 + 1]
        is_calmest = movement_array[frame] == around_array.min() and movement_array[frame] < movement_array[frame - 1]
        drop = float(movement_array[max(0, frame - 2 * reach):frame].max() - movement_array[frame])
        if is_calmest and drop >= LEAST_DROP:
            point_list.append(StrongPointRecord(second=frame / fps, strength=drop))

    return point_list


def measure_beat_share(second_array: np.ndarray,
                       strength_array: np.ndarray,
                       gap: float,
                       speed: float,
                       late: float) -> float:
    """Give me the share of the strong points that lie on a beat when the clip is played so; one in the middle between two beats counts half."""

    beat_array = second_array / speed / gap + late
    is_on_beat_array = np.abs(beat_array - np.round(beat_array)) * gap <= NEAR_SECONDS
    is_between_array = np.abs(beat_array - np.floor(beat_array) - 0.5) * gap <= NEAR_SECONDS
    worth_array = is_on_beat_array + BETWEEN_WORTH * is_between_array

    return float((strength_array * worth_array).sum() / strength_array.sum())


def find_tempo(second_array: np.ndarray,
               strength_array: np.ndarray,
               gap: float,
               fastest: float = 1.4) -> TempoRecord:
    """Give me the speed, `fastest` at most, and the start for which most strong points meet the beat."""

    tempo_list = [TempoRecord(speed=float(speed),
                              late=float(late),
                              share=measure_beat_share(second_array=second_array, strength_array=strength_array, gap=gap, speed=speed, late=late))
                  for speed in SPEED_ARRAY[SPEED_ARRAY <= fastest + 1e-6] for late in LATE_ARRAY]

    # of equal ones the one nearest to the clip's own speed
    return max(tempo_list, key=lambda tempo: (round(tempo.share, 3), -abs(tempo.speed - 1)))


def measure_chance(second_array: np.ndarray,
                   strength_array: np.ndarray,
                   gap: float,
                   fastest: float = 1.4) -> float:
    """Give me the share that strong points strewn at random reach with the same choice of speeds."""

    random = np.random.default_rng(seed=7)
    share_list = [find_tempo(second_array=np.sort(random.uniform(low=second_array.min(), high=second_array.max(), size=len(second_array))),
                             strength_array=strength_array,
                             gap=gap,
                             fastest=fastest).share
                  for _ in range(CHANCE_ROUNDS)]

    return float(np.mean(share_list))


def find_places(point_list: list[StrongPointRecord],
                movement_array: np.ndarray,
                fps: float,
                tempo: TempoRecord,
                song: dict,
                song_beat_array: np.ndarray,
                step: int) -> list[PlaceRecord]:
    """Give me every place of the song that is long enough for the dance, the most natural one first."""

    gap = float(np.diff(song_beat_array).mean())
    seconds = len(movement_array) / fps / tempo.speed
    beats = int(np.ceil(seconds / gap + tempo.late))
    drum_array = np.array(sorted(hit["t"] for hit in song["kicks"] + song["snares"] if hit["s"] >= LEAST_DRUM))
    loud_array = (np.array(song["loudness"]) + np.array(song["bands"])[:, :12].mean(axis=1)) / 2
    strength_array = np.array([point.strength for point in point_list])

    # how lively the dance is in each of its beats
    beat_edge_array = np.clip(((np.arange(beats + 1) - tempo.late) * gap * tempo.speed * fps).round().astype(int), 0, len(movement_array))
    lively_array = np.array([movement_array[first:last].mean() if last > first else np.nan for first, last in zip(beat_edge_array[:-1], beat_edge_array[1:])])
    is_danced_array = ~np.isnan(lively_array)

    place_list = []
    for first_beat in range(0, len(song_beat_array) - beats, step):
        start = float(song_beat_array[first_beat])
        hit_array = np.array([start + tempo.late * gap + point.second / tempo.speed for point in point_list])
        is_met_array = np.array([np.abs(drum_array - hit).min() <= NEAR_SECONDS for hit in hit_array])
        frame_array = (song_beat_array[first_beat:first_beat + beats + 1] * song["fps"]).round().astype(int)
        beat_loud_array = np.array([loud_array[first:last].mean() for first, last in zip(frame_array[:-1], frame_array[1:])])
        is_flat = beat_loud_array[is_danced_array].std() < 1e-6 or lively_array[is_danced_array].std() < 1e-6
        liveliness = 0.0 if is_flat else float(np.corrcoef(beat_loud_array[is_danced_array], lively_array[is_danced_array])[0, 1])
        place_list.append(PlaceRecord(first_beat=first_beat,
                                      last_beat=first_beat + beats,
                                      second=start,
                                      kick_share=float(strength_array[is_met_array].sum() / strength_array.sum()),
                                      liveliness=liveliness))

    return sorted(place_list, key=lambda place: place.kick_share + place.liveliness / 2, reverse=True)


def find_beat_path(point_list: list[StrongPointRecord],
                   gap: float,
                   beats: int,
                   seconds: float) -> PathRecord | None:
    """Give me which strong point goes on which beat so that the clip fills `beats` beats and its pace never changes more than a viewer can miss."""

    half = gap / 2      # seconds between two places a strong point may go to: a beat, or the middle between two
    last_place = beats * 2
    total = sum(point.strength for point in point_list)
    # best_dict[(number of the point, place)] = (score, the pair before it, the start of the clip)
    best_dict: dict[tuple[int, int], tuple[float, tuple[int, int] | None, float]] = {}
    for number, point in enumerate(point_list):
        for place in range(1, last_place):
            worth = point.strength / total * (1.0 if place % 2 == 0 else BETWEEN_WORTH)
            # 1. it is the first one that is held on a beat: the clip begins so that it runs at its own speed until there
            choice_list = [(worth, None, point.second - place * half)] if point.second >= place * half else []
            # 2. or it follows another one, at a pace nobody sees
            for earlier in range(number):
                span = point.second - point_list[earlier].second
                for earlier_place in range(max(1, place - int(span / half / SLOWEST_PATH) - 1), place):
                    pace = span / ((place - earlier_place) * half)
                    if SLOWEST_PATH <= pace <= FASTEST_PATH and (earlier, earlier_place) in best_dict:
                        before = best_dict[(earlier, earlier_place)]
                        choice_list.append((before[0] + worth - PACE_COST * abs(np.log(pace)) * span / seconds, (earlier, earlier_place), before[2]))
            if choice_list:
                best_dict[(number, place)] = max(choice_list, key=lambda choice: choice[0])

    # 3. the clip must hold enough seconds after the last one to fill the beats that are left
    end_dict = {pair: entry for pair, entry in best_dict.items() if point_list[pair[0]].second + (last_place - pair[1]) * half <= seconds}
    if not end_dict:
        return None
    pair = max(end_dict, key=lambda key: end_dict[key][0])
    last_second = point_list[pair[0]].second + (last_place - pair[1]) * half
    stop_list, start = [], end_dict[pair][2]
    while pair:
        stop_list.append((pair[1] / 2, point_list[pair[0]].second))
        pair = best_dict[pair][1]
    stop_list.reverse()
    held_dict = {second: beat for beat, second in stop_list}
    danced_strength = sum(point.strength for point in point_list if start <= point.second <= last_second)
    share = sum(point.strength * (1.0 if held_dict[point.second] % 1 == 0 else BETWEEN_WORTH) for point in point_list if point.second in held_dict) / danced_strength
    edge_list = [(0.0, start), *stop_list, (float(beats), last_second)]
    pace_list = [(second - first) / ((beat - first_beat) * gap) for (first_beat, first), (beat, second) in zip(edge_list[:-1], edge_list[1:])]

    return PathRecord(stop_list=stop_list, start=start, end=last_second, share=share, slowest=min(pace_list), fastest=max(pace_list))


def find_window(movement_array: np.ndarray,
                fps: float,
                gap: float,
                window: float,
                fastest: float) -> float:
    """Give me the second of a long clip from which `window` seconds of dance meet the beat best."""

    share_dict = {}
    for first in np.arange(0, len(movement_array) / fps - window + 1e-6, WINDOW_STEP):
        point_list = find_strong_points(movement_array=movement_array[round(first * fps):round((first + window) * fps)], fps=fps)
        if len(point_list) >= LEAST_POINTS:
            share_dict[float(first)] = find_tempo(second_array=np.array([point.second for point in point_list]),
                                                  strength_array=np.array([point.strength for point in point_list]),
                                                  gap=gap,
                                                  fastest=fastest).share
    if not share_dict:
        raise SystemExit(f"STOPPED: the clip has no {window} seconds with {LEAST_POINTS} strong points")

    return max(share_dict, key=share_dict.get)


def main() -> None:
    """Tell me where in the song the clip belongs, and how fast to play it."""

    parser = argparse.ArgumentParser(description="Find the place in a song where a dance looks natural")
    parser.add_argument("folder", type=Path)
    parser.add_argument("clip_id")
    parser.add_argument("song", type=Path)
    parser.add_argument("--zero", type=float, required=True, help="the second of the song on which the scene's beat 0 lies")
    parser.add_argument("--from", dest="first_second", type=float, default=0.0)
    parser.add_argument("--to", dest="last_second", type=float, default=None)
    parser.add_argument("--best", type=int, default=6)
    parser.add_argument("--step", type=int, default=4, help="beats between two starts that are tried: 4 is a bar")
    parser.add_argument("--window", type=float, default=None, help="find the best part of so many seconds inside a longer clip")
    parser.add_argument("--least", type=float, default=0.0, help="seconds the dance lasts in the video at least: 12 for the long solo")
    parser.add_argument("--beats", type=int, default=None, help="for the long solo: fill so many beats, and print the `onBeat` of its move")
    given = parser.parse_args()

    # 1. the dance, and the part of it that meets the beat best
    song = json.loads(given.song.read_text(encoding="utf-8"))
    song_beat_array = list_beats(song=song, zero=given.zero)
    gap = float(np.diff(song_beat_array).mean())
    dancer_array, _, fps = find_dance_loops.read_dancer(folder=given.folder, clip_id=given.clip_id)
    last_frame = len(dancer_array) if given.last_second is None else round(given.last_second * fps)
    first_second = given.first_second
    movement_array = measure_movement(dancer_array=dancer_array[round(first_second * fps):last_frame])
    if given.beats:
        path = find_beat_path(point_list=find_strong_points(movement_array=movement_array, fps=fps), gap=gap, beats=given.beats, seconds=len(movement_array) / fps)
        if path is None:
            raise SystemExit(f"STOPPED: {given.clip_id} is too short for {given.beats} beats, {given.beats * gap:.1f} seconds")
        stop_text = ", ".join(f"[{beat:g}, {first_second + second:.2f}]" for beat, second in path.stop_list)
        print(f"{given.clip_id}: {first_second + path.start:.2f} to {first_second + path.end:.2f} fills {given.beats} beats, {path.share:.0%} on beat, "
              f"pace {path.slowest:.2f} to {path.fastest:.2f}\n  onBeat: [{stop_text}]")
        return
    seconds = given.window or len(movement_array) / fps
    fastest = seconds / given.least if given.least else float(SPEED_ARRAY[-1])
    if given.window:
        window_start = find_window(movement_array=movement_array, fps=fps, gap=gap, window=given.window, fastest=fastest)
        first_second += window_start
        movement_array = movement_array[round(window_start * fps):round((window_start + given.window) * fps)]
    point_list = find_strong_points(movement_array=movement_array, fps=fps)
    if len(point_list) < LEAST_POINTS:
        raise SystemExit(f"STOPPED: only {len(point_list)} strong points in {given.clip_id}: the dance has no beat to match")

    # 2. its speed
    second_array, strength_array = np.array([point.second for point in point_list]), np.array([point.strength for point in point_list])
    tempo = find_tempo(second_array=second_array, strength_array=strength_array, gap=gap, fastest=fastest)
    chance = measure_chance(second_array=second_array, strength_array=strength_array, gap=gap, fastest=fastest)

    # 3. its place
    strongest = np.percentile(strength_array, 60)
    strong_text = ", ".join(f"{first_second + point.second:.2f}" for point in point_list if point.strength >= strongest)
    print(f"{given.clip_id}: {first_second:.1f} to {first_second + len(movement_array) / fps:.1f} s, {len(point_list)} strong points\n  strong   {strong_text}")
    print(f"  speed    {tempo.speed:.2f}, {tempo.late:.2f} beats late: {tempo.share:.0%} on beat, by chance {chance:.0%}")
    place_list = find_places(point_list=point_list,
                             movement_array=movement_array,
                             fps=fps,
                             tempo=tempo,
                             song=song,
                             song_beat_array=song_beat_array,
                             step=given.step)
    for place in place_list[:given.best]:
        print(f"  place    beat {place.first_beat} to {place.last_beat} (from {place.second:.1f} s): kicks {place.kick_share:.0%}, lively {place.liveliness:.2f}")


if __name__ == "__main__":
    main()
