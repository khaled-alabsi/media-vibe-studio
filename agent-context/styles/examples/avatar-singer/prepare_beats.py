"""Read a song's beats and loudness, so every move and cut of a clip can land on the music.

Usage, with media-vibe-studio's environment (it holds librosa):
  ~/projects/media-vibe-studio/.venv/bin/python prepare_beats.py --song <file.mp3> --output input/<name>-beats.json

Writes the song's tempo, every beat's time, which beats are strong (the first of each group of four), and the loudness
every tenth of a second from 0 (quiet) to 1 (the loudest moment), with the seconds it took.
"""

import argparse
import json
import time
from pathlib import Path

import librosa
import numpy as np

LOUDNESS_STEP_SECONDS = 0.1                      # one loudness value every tenth of a second
BEATS_PER_BAR = 4                                # a techno or rock bar is four beats; the first is the strong one


def read_arguments() -> argparse.Namespace:
    """Give me the song to read and the file to write."""

    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--song", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)

    return parser.parse_args()


def read_song(song_path: Path) -> dict:
    """Give me the tempo, the beat times, the strong beats and the loudness curve of the song at `song_path`."""

    samples, rate = librosa.load(song_path, sr=None, mono=True)
    tempo, beat_time_array = librosa.beat.beat_track(y=samples, sr=rate, units="time")
    hop = int(rate * LOUDNESS_STEP_SECONDS)
    energy_array = librosa.feature.rms(y=samples, frame_length=hop * 2, hop_length=hop)[0]
    loudness_array = energy_array / max(float(energy_array.max()), 1e-9)

    return {"song": str(song_path), "seconds": round(len(samples) / rate, 3),
            "tempo": round(float(np.atleast_1d(tempo)[0]), 2),
            "beats": [round(float(value), 3) for value in beat_time_array],
            "strong_beats": [round(float(value), 3) for value in beat_time_array[::BEATS_PER_BAR]],
            "loudness_step_seconds": LOUDNESS_STEP_SECONDS,
            "loudness": [round(float(value), 3) for value in loudness_array]}


def main() -> None:
    arguments = read_arguments()
    started = time.perf_counter()
    result = read_song(song_path=arguments.song)
    result["read_seconds"] = round(time.perf_counter() - started, 2)
    arguments.output.parent.mkdir(parents=True, exist_ok=True)
    arguments.output.write_text(json.dumps(result, indent=1), encoding="utf-8")
    print(f"{len(result['beats'])} beats at {result['tempo']} a minute over {result['seconds']} s, "
          f"read in {result['read_seconds']} s -> {arguments.output}")


if __name__ == "__main__":
    main()
