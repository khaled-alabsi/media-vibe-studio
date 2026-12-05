"""Turn the beats found in a music track into its tempo and bar lines, write them into the sound library's index, and
find from them where a track repeats on a bar line.

The listening itself (finding the beats) is `scripts/tag_music_tempo.py`, which needs librosa; this module needs only
numpy, so the program that makes videos reads the tags without librosa."""

from __future__ import annotations

import json

import numpy as np

from models.bar_grid_result import BarGridResult
from models.bar_loop_spec import BarLoopSpec

BAR_LOOP_CROSSFADE_S = 0.08                                   # one repeat of a track blends into the next over this long
BAR_LOOP_MIN_SHARE = 0.5                                      # a bar grid that covers less of the track than this is not trusted
THREE_BEAT_ADVANTAGE = 1.1                                    # a 3-beat bar wins only when its first beats stand out this much more
MIN_BEATS = 8                                                 # fewer beats than two bars of 4 give no grid to cut on
TAG_FIELDS = ("tempo_bpm", "beats_per_bar", "bar_seconds")    # the fields this module owns in an index entry
INDEX_ENTRY_PREFIX = '    {"id": '                            # how every entry line of assets/sound/index.json opens


class TooFewBeatsError(ValueError):
    """The track gave fewer beats than a bar grid needs."""


def _calculate_accent(beat_accent_array: np.ndarray,
                      beats_per_bar: int) -> tuple[int, float]:
    """Give me which beat of the bar is the first one, and how much more it marks a bar start than the beats do on
    average: the first beat is the one of `beats_per_bar` whose every-bar beats mark it most."""

    mean_accent = float(beat_accent_array.mean())
    if mean_accent <= 0:
        accent_by_phase = [1.0] * beats_per_bar        # a silent or flat track marks no bar start: every beat counts the same
    else:
        accent_by_phase = [float(beat_accent_array[phase::beats_per_bar].mean()) / mean_accent
                           for phase in range(beats_per_bar)]
    first_beat = int(np.argmax(accent_by_phase))

    return first_beat, accent_by_phase[first_beat]


def _calculate_tempo_bpm(beat_array: np.ndarray) -> float:
    """Give me the beats a minute: the beats from the first to the last, counted by whole gaps (a gap twice the usual is
    two beats), over the seconds between them."""

    gap_array = np.diff(beat_array)
    if np.median(gap_array) <= 0 or beat_array[-1] <= beat_array[0]:
        raise TooFewBeatsError("the beats stand on the same second, so there is no tempo to measure")
    beats_in_gap_array = np.maximum(np.round(gap_array / np.median(gap_array)), 1)

    return 60.0 * float(beats_in_gap_array.sum()) / float(beat_array[-1] - beat_array[0])


def calculate_bar_grid(beat_seconds: list[float],
                       beat_accent_list: list[float]) -> BarGridResult:
    """Give me the tempo and the bar lines of a track from the second of each beat the beat tracker found and how much
    each beat marks the start of a bar (a hard hit, a change of chord). The bar length is the one (4 beats, or 3) whose
    first beats mark the start most, and the first beat of the bar is the one of the bar's beats that marks it most."""

    if len(beat_seconds) < MIN_BEATS or len(beat_seconds) != len(beat_accent_list):
        raise TooFewBeatsError(f"{len(beat_seconds)} beats with {len(beat_accent_list)} accents; "
                               f"a bar grid needs at least {MIN_BEATS} beats")
    beat_array = np.asarray(beat_seconds, dtype=float)
    accent_array = np.asarray(beat_accent_list, dtype=float)
    tempo_bpm = _calculate_tempo_bpm(beat_array=beat_array)
    four_first_beat, four_accent = _calculate_accent(beat_accent_array=accent_array, beats_per_bar=4)
    three_first_beat, three_accent = _calculate_accent(beat_accent_array=accent_array, beats_per_bar=3)
    is_three_beat_bar = three_accent > four_accent * THREE_BEAT_ADVANTAGE
    beats_per_bar = 3 if is_three_beat_bar else 4
    first_beat = three_first_beat if is_three_beat_bar else four_first_beat
    bar_seconds = [round(float(second), 3) for second in beat_array[first_beat::beats_per_bar]]

    return BarGridResult(tempo_bpm=round(tempo_bpm, 1), beats_per_bar=beats_per_bar, bar_seconds=bar_seconds)


def calculate_bar_loop(bar_seconds: list[float],
                       track_seconds: float) -> BarLoopSpec | None:
    """Give me where a track of `track_seconds` repeats on a bar line, from the seconds its bars start: from its first
    bar line to its last bar line that leaves BAR_LOOP_CROSSFADE_S of the track after it (the crossfade plays over that
    stretch). None when the bar lines are too few, or cover less than BAR_LOOP_MIN_SHARE of the track."""

    room_end_second = track_seconds - BAR_LOOP_CROSSFADE_S
    fitting_bar_list = [second for second in bar_seconds if second <= room_end_second]
    if len(fitting_bar_list) < 2:
        return None
    start_second, end_second = bar_seconds[0], fitting_bar_list[-1]
    if end_second - start_second < BAR_LOOP_MIN_SHARE * track_seconds:
        return None

    return BarLoopSpec(start_seconds=start_second, end_seconds=end_second, crossfade_seconds=BAR_LOOP_CROSSFADE_S)


def add_tags_to_index_text(index_text: str,
                           grid_by_id: dict[str, BarGridResult]) -> str:
    """Give me the text of the sound library's index with each track of `grid_by_id` carrying its tempo and bar lines
    right after its `seconds`. The file keeps its shape: one entry to a line, the same order, every other line as it
    was; a track that has the fields already gets them replaced."""

    line_list = index_text.split("\n")
    for number, line in enumerate(line_list):
        if not line.startswith(INDEX_ENTRY_PREFIX):
            continue
        has_comma = line.rstrip().endswith(",")
        entry = json.loads(line.strip().removesuffix(","))
        if entry["id"] not in grid_by_id:
            continue
        grid = grid_by_id[entry["id"]]
        tagged = {}
        for key, value in entry.items():
            if key in TAG_FIELDS:
                continue
            tagged[key] = value
            if key == "seconds":
                tagged.update({"tempo_bpm": grid.tempo_bpm, "beats_per_bar": grid.beats_per_bar,
                               "bar_seconds": grid.bar_seconds})
        line_list[number] = "    " + json.dumps(tagged, ensure_ascii=False) + ("," if has_comma else "")

    return "\n".join(line_list)
