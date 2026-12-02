"""Make the library's 8-bit music loop: a square-wave tune, a triangle bass and noise drums, 16 bars of 150 bpm that
loop without a seam. The tune is made here from plain notes, so the track is the project's own (CC0).

Usage: .venv/Scripts/python scripts/make_chiptune_loop.py   (writes assets/sound/music/arcade-8-bit-loop.mp3)"""

from __future__ import annotations

import subprocess
from pathlib import Path

import numpy as np
import soundfile

RATE = 32000
BPM = 150
BEAT_S = 60 / BPM
OUTPUT_FILE = Path(__file__).resolve().parent.parent / "assets" / "sound" / "music" / "arcade-8-bit-loop.mp3"

# four chords, one bar each: bass note, then the lead's arpeggio notes (semitones from A2 = 0)
CHORDS = [(0, [12, 15, 19, 24]),    # A minor
          (-4, [8, 12, 15, 20]),    # F major
          (3, [15, 19, 22, 27]),    # C major
          (-2, [10, 14, 17, 22])]   # G major
LEAD_RUN = [0, 1, 2, 3, 2, 1, 2, 3]  # which arpeggio note each eighth note plays


def _frequency(semitones: int) -> float:
    return 110.0 * 2 ** (semitones / 12)


def _square(frequency: float, seconds: float, duty: float) -> np.ndarray:
    time = np.arange(int(seconds * RATE)) / RATE
    return np.where((time * frequency) % 1.0 < duty, 1.0, -1.0).astype(np.float32)


def _triangle(frequency: float, seconds: float) -> np.ndarray:
    time = np.arange(int(seconds * RATE)) / RATE
    return (2 * np.abs(2 * ((time * frequency) % 1.0) - 1) - 1).astype(np.float32)


def _decay(length: int, speed: float) -> np.ndarray:
    return np.exp(-np.arange(length) / RATE * speed).astype(np.float32)


def _place(track: np.ndarray, note: np.ndarray, start_s: float) -> None:
    start = int(start_s * RATE)
    end = min(len(track), start + len(note))
    track[start:end] += note[:end - start]


def make_loop() -> np.ndarray:
    bars = 16
    track = np.zeros(int(bars * 4 * BEAT_S * RATE), dtype=np.float32)
    noise = np.random.default_rng(8).uniform(-1, 1, RATE).astype(np.float32)
    for bar in range(bars):
        bass, arpeggio = CHORDS[bar % 4]
        bar_start = bar * 4 * BEAT_S
        lead_octave = 12 if bar % 8 >= 4 else 0                    # the second half of each 8 bars goes up an octave
        for step in range(8):                                      # the lead: eighth notes, a square wave at 25%
            note = _square(_frequency(arpeggio[LEAD_RUN[step]] + lead_octave), BEAT_S / 2 * 0.9, 0.25)
            _place(track, note * _decay(len(note), 5) * 0.16, bar_start + step * BEAT_S / 2)
        for step in range(8):                                      # the bass: triangle wave, root and fifth
            semitones = bass - 12 + (7 if step % 4 == 2 else 0)
            note = _triangle(_frequency(semitones), BEAT_S / 2 * 0.95)
            _place(track, note * 0.34, bar_start + step * BEAT_S / 2)
        for step in range(8):                                      # drums: a kick on 1 and 3, a snare on 2 and 4, hats between
            when = bar_start + step * BEAT_S / 2
            if step % 4 == 0:
                kick = _triangle(90, 0.12) * _decay(int(0.12 * RATE), 30)
                _place(track, kick * 0.5, when)
            elif step % 4 == 2:
                snare = noise[:int(0.12 * RATE)] * _decay(int(0.12 * RATE), 28)
                _place(track, snare * 0.3, when)
            else:
                hat = noise[:int(0.04 * RATE)] * _decay(int(0.04 * RATE), 80)
                _place(track, hat * 0.12, when)

    return np.clip(track, -1, 1) * 0.8


def main() -> None:
    wav_file = OUTPUT_FILE.with_suffix(".wav")
    soundfile.write(wav_file, make_loop(), RATE, subtype="PCM_16")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(wav_file), "-codec:a", "libmp3lame", "-b:a", "128k",
                    str(OUTPUT_FILE)], check=True)
    wav_file.unlink()
    print(f"wrote {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
