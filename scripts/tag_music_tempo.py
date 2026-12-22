"""Listen to the library's music tracks once and write each one's tempo and bar lines into assets/sound/index.json
(`tempo_bpm`, `beats_per_bar`, `bar_seconds`), so a track that is shorter than its video loops on a bar line.

Usage: .venv/bin/python scripts/tag_music_tempo.py [track-id ...]   (every music track when none is named)

It needs librosa, which the program that makes videos does not (it is in requirements-host.txt): install it once with
`.venv/bin/pip install librosa==1.0.0`. The numbers it writes are read by services/music_bed_service.py."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import numpy as np

try:
    import librosa
except ImportError:
    sys.exit("tag_music_tempo.py needs librosa: run `.venv/bin/pip install librosa==1.0.0` and start it again")

SOURCE_ROOT = Path(__file__).resolve().parent.parent / "src"
sys.path.insert(0, str(SOURCE_ROOT))
from models.bar_grid_result import BarGridResult  # noqa: E402
from services import music_bed_service  # noqa: E402
from services import music_tempo_service  # noqa: E402

ANALYSIS_RATE = 22050                                         # librosa's own default: beats do not need more
FINE_HOP_SAMPLES = 64                                         # the loudness is read every 3 ms to find where a beat's note starts
FINE_FRAME_SAMPLES = 256
SEARCH_BEFORE_S = 0.08                                        # the tracker names a beat up to this long after its note starts
SEARCH_AFTER_S = 0.02


def _move_beats_to_note_starts(samples: np.ndarray,
                               rate: int,
                               beat_seconds: np.ndarray) -> np.ndarray:
    """Give me each beat moved to where the loudness rises fastest just around it: the tracker names the beat 20 to 50
    ms after the note starts, and a loop cut there would lose the note's attack."""

    loudness_array = librosa.feature.rms(y=samples, frame_length=FINE_FRAME_SAMPLES, hop_length=FINE_HOP_SAMPLES)[0]
    rise_array = np.maximum(np.diff(loudness_array, prepend=loudness_array[0]), 0)
    seconds_per_step = FINE_HOP_SAMPLES / rate
    moved_list = []
    for beat_second in beat_seconds:
        first_step = max(0, int((beat_second - SEARCH_BEFORE_S) / seconds_per_step))
        last_step = min(len(rise_array), int((beat_second + SEARCH_AFTER_S) / seconds_per_step) + 1)
        moved_list.append((first_step + int(np.argmax(rise_array[first_step:last_step]))) * seconds_per_step)

    return np.array(moved_list)


def _calculate_chord_change_accent(samples: np.ndarray,
                                   rate: int,
                                   beat_seconds: np.ndarray) -> np.ndarray:
    """Give me, for each beat, how much the notes sounding change at it: the chord changes on the first beat of a bar."""

    chroma_array = librosa.feature.chroma_stft(y=samples, sr=rate)
    beat_frame_array = librosa.time_to_frames(beat_seconds, sr=rate)
    between_beats_array = librosa.util.sync(chroma_array, beat_frame_array, aggregate=np.mean)
    between_beats_array = between_beats_array / (np.linalg.norm(between_beats_array, axis=0, keepdims=True) + 1e-9)
    similarity_array = (between_beats_array[:, 1:] * between_beats_array[:, :-1]).sum(axis=0)
    change_array = 1 - similarity_array
    if beat_frame_array[0] == 0:              # nothing sounds before a beat at the track's very start: no chord changes there
        change_array = np.concatenate([[0.0], change_array])

    return change_array[:len(beat_seconds)]


def listen_to_track(track_file: Path) -> BarGridResult:
    """Give me the tempo and the bar lines of the track in `track_file`."""

    samples, rate = librosa.load(track_file, sr=ANALYSIS_RATE, mono=True)
    onset_strength_array = librosa.onset.onset_strength(y=samples, sr=rate)
    _, beat_frame_array = librosa.beat.beat_track(onset_envelope=onset_strength_array, sr=rate)
    beat_seconds = _move_beats_to_note_starts(samples=samples, rate=rate,
                                              beat_seconds=librosa.frames_to_time(beat_frame_array, sr=rate))
    # a bar starts on a beat that is hit harder and where the chord changes; each is read against its own average
    hit_array = onset_strength_array[beat_frame_array]
    change_array = _calculate_chord_change_accent(samples=samples, rate=rate, beat_seconds=beat_seconds)
    accent_array = hit_array / hit_array.mean() + change_array / max(change_array.mean(), 1e-9)

    return music_tempo_service.calculate_bar_grid(beat_seconds=[float(second) for second in beat_seconds],
                                                  beat_accent_list=[float(accent) for accent in accent_array])


def main() -> int:
    index_file = music_bed_service.INDEX_FILE
    index_text = index_file.read_text(encoding="utf-8")
    music_list = [sound for sound in json.loads(index_text)["sounds"] if sound["kind"] == "music"]
    wanted_id_list = sys.argv[1:]
    unknown_id_list = [track_id for track_id in wanted_id_list if track_id not in {sound["id"] for sound in music_list}]
    if unknown_id_list:
        print(f"no music track {', '.join(unknown_id_list)} in the library", file=sys.stderr)
        return 1
    grid_by_id = {}
    for sound in music_list:
        if wanted_id_list and sound["id"] not in wanted_id_list:
            continue
        try:
            grid_by_id[sound["id"]] = listen_to_track(music_bed_service.SOUND_DIR / sound["file"])
        except music_tempo_service.TooFewBeatsError as too_few:    # a track with no beat is left as it is, and loops as before
            print(f"{sound['id']}: left untagged ({too_few})")
            continue
        except (OSError, ValueError, RuntimeError) as unreadable:  # a missing or damaged file leaves only its own track untagged
            print(f"{sound['id']}: left untagged, its file could not be read ({unreadable})")
            continue
        grid = grid_by_id[sound["id"]]
        print(f"{sound['id']}: {grid.tempo_bpm} bpm, {grid.beats_per_bar} beats a bar, {len(grid.bar_seconds)} bars, "
              f"first bar at {grid.bar_seconds[0]} s of {sound['seconds']} s")
    half_written = index_file.with_name(index_file.name + ".part")
    half_written.write_text(music_tempo_service.add_tags_to_index_text(index_text=index_text, grid_by_id=grid_by_id),
                            encoding="utf-8")
    os.replace(half_written, index_file)        # the sound index is read by every video: it is never left half written

    return 0


if __name__ == "__main__":
    sys.exit(main())
