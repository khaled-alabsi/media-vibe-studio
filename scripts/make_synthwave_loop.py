"""Make the library's cyberpunk music loop: a pulsing detuned saw bass, a slow saw pad, a square-wave arpeggio, a kick and a
snare, 8 bars of 104 bpm in A minor, with a dotted echo that wraps round so the loop has no seam. Made here from plain
notes, so the track is the project's own (CC0).

Usage: .venv/Scripts/python scripts/make_synthwave_loop.py   (writes assets/sound/music/cyberpunk-synthwave-loop.mp3)"""

from __future__ import annotations

import subprocess
from pathlib import Path

import numpy as np
import soundfile

RATE = 32000
BPM = 104
BEAT_S = 60 / BPM
BARS = 8
OUTPUT_FILE = Path(__file__).resolve().parent.parent / "assets" / "sound" / "music" / "cyberpunk-synthwave-loop.mp3"

# four chords, one bar each: bass root, then the arpeggio's notes (semitones from A1 = 0): A minor, F, C, G
CHORDS = [(0, [12, 15, 19, 24]), (-4, [8, 12, 15, 20]), (3, [15, 19, 22, 27]), (-2, [10, 14, 17, 22])]
ARP_RUN = [0, 1, 2, 3, 2, 1, 2, 3]
ECHO_DELAY_BEATS = 0.75
ECHO_LEVEL = 0.35


def _frequency(semitones: float) -> float:
    return 55.0 * 2 ** (semitones / 12)


def _saw(frequency: float, seconds: float, detune: float = 0.0) -> np.ndarray:
    time = np.arange(int(seconds * RATE)) / RATE
    return (2 * ((time * frequency * (1 + detune)) % 1.0) - 1).astype(np.float32)


def _square(frequency: float, seconds: float, duty: float) -> np.ndarray:
    time = np.arange(int(seconds * RATE)) / RATE
    return np.where((time * frequency) % 1.0 < duty, 1.0, -1.0).astype(np.float32)


def _decay(length: int, speed: float) -> np.ndarray:
    return np.exp(-np.arange(length) / RATE * speed).astype(np.float32)


def _place(track: np.ndarray, note: np.ndarray, start_s: float) -> None:
    start = int(start_s * RATE)
    end = min(len(track), start + len(note))
    track[start:end] += note[:end - start]


def make_loop() -> np.ndarray:
    track = np.zeros(int(BARS * 4 * BEAT_S * RATE), dtype=np.float32)
    noise = np.random.default_rng(3).uniform(-1, 1, RATE).astype(np.float32)
    for bar in range(BARS):
        root, arpeggio = CHORDS[bar % 4]
        bar_start = bar * 4 * BEAT_S
        for step in range(16):                                     # the bass: sixteenth notes, two saws a little apart
            note = _saw(_frequency(root), BEAT_S / 4 * 0.9) + _saw(_frequency(root), BEAT_S / 4 * 0.9, 0.006)
            _place(track, note * _decay(len(note), 9) * 0.22, bar_start + step * BEAT_S / 4)
        pad = (_saw(_frequency(root + 24), 4 * BEAT_S, 0.004) + _saw(_frequency(root + 31), 4 * BEAT_S, -0.004)) * 0.05
        pad *= np.minimum(1, np.arange(len(pad)) / (RATE * 0.5)).astype(np.float32)
        _place(track, pad, bar_start)
        for step in range(8):                                      # the arpeggio: eighth notes, a square wave at 30%
            note = _square(_frequency(arpeggio[ARP_RUN[step]] + 12), BEAT_S / 2 * 0.8, 0.3)
            _place(track, note * _decay(len(note), 6) * 0.10, bar_start + step * BEAT_S / 2)
        for beat in range(4):
            kick_time = np.arange(int(0.18 * RATE)) / RATE
            kick = np.sin(2 * np.pi * (45 + 90 * np.exp(-kick_time * 30)) * kick_time) * np.exp(-kick_time * 14) * 0.5
            _place(track, kick.astype(np.float32), bar_start + beat * BEAT_S)
            if beat in (1, 3):
                snare = noise[:int(0.15 * RATE)] * _decay(int(0.15 * RATE), 22) * 0.18
                _place(track, snare, bar_start + beat * BEAT_S)
    delay = int(BEAT_S * ECHO_DELAY_BEATS * RATE)
    track = track + np.roll(track, delay) * ECHO_LEVEL            # rolled, so the echo of the last bar wraps into the first

    return (track / np.max(np.abs(track)) * 0.8).astype(np.float32)


def main() -> None:
    wav_file = OUTPUT_FILE.with_suffix(".wav")
    soundfile.write(wav_file, make_loop(), RATE, subtype="PCM_16")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(wav_file), "-codec:a", "libmp3lame", "-b:a", "128k",
                    str(OUTPUT_FILE)], check=True)
    wav_file.unlink()
    print(f"wrote {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
