"""Make the library's ten retro arcade sound effects: square-wave bleeps (select, cursor, open, hop, charge-up, power-up,
blast, bit-drop, sparkle, level-up). Every sound is calculated here from plain waves and noise, so the set is the
project's own (CC0) and can be made again.

The recipes (the bleeps' notes, durations and duty cycles, the bit-crushed blast, the falling bit-drop, the random
sparkle) are adapted from the procedural sound code of Lemo-Opuscar, https://github.com/lemomo-ai/lemo-opuscar
(styles/pixel-rpg/demo/mix.py and core/audio/sfx.py), whose code is under the MIT licence:

    Copyright (c) 2026 SecondFirst Pty Ltd, trading as LemoLab (Lemo-Opuscar by Lemomo)
    Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated
    documentation files (the "Software"), to deal in the Software without restriction, including without limitation
    the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software ...
    (full text: https://github.com/lemomo-ai/lemo-opuscar/blob/main/LICENSES/MIT.txt)

Usage: .venv/bin/python scripts/make_arcade_effects.py   (writes assets/sound/effects/arcade-*.wav, mono 48 kHz, 16 bit;
needs only numpy, scipy and soundfile; a first run downloads nothing; the ten files together are about 0.5 MB)"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import scipy.signal
import soundfile

RATE = 48000
PEAK = 10 ** (-3 / 20)                                        # every effect's loudest sample, -3 dBFS
OUTPUT_DIR = Path(__file__).resolve().parent.parent / "assets" / "sound" / "effects"
FILE_PREFIX = "arcade-"
MAX_SECONDS = 1.5                                             # no effect is longer: it lands under one animation


def _times(seconds: float) -> np.ndarray:
    """The time of every sample of a sound that lasts `seconds`."""

    return np.arange(int(round(seconds * RATE))) / RATE


def _square(frequency: float | np.ndarray,
            seconds: float,
            duty: float = 0.5) -> np.ndarray:
    """A square wave. `frequency` is one pitch in Hz, or one pitch per sample for a glide; a small `duty` is thinner."""

    length = len(_times(seconds))
    pitch = np.broadcast_to(frequency, (length,))
    phase = np.cumsum(pitch) / RATE

    return ((phase % 1) < duty).astype(np.float64) * 2 - 1


def _triangle(frequency: float,
              seconds: float) -> np.ndarray:
    """A triangle wave in the 16 steps of a console's 4-bit wave channel."""

    wave = 2 * np.abs(2 * ((_times(seconds) * frequency) % 1) - 1) - 1

    return np.round(wave * 7) / 7


def _sine(frequency: float,
          seconds: float) -> np.ndarray:
    return np.sin(2 * np.pi * frequency * _times(seconds))


def _decay(seconds: float,
           time_constant: float) -> np.ndarray:
    """A loudness that starts at 1 and falls to 1/e every `time_constant` seconds."""

    return np.exp(-_times(seconds) / time_constant)


def _gate(seconds: float,
          attack: float = 0.004,
          release: float = 0.05) -> np.ndarray:
    """A loudness that rises in `attack` seconds, stays, and falls to zero over the last `release` seconds."""

    time = _times(seconds)
    rise = np.minimum(1, time / max(attack, 1e-4))
    fall = np.minimum(1, (seconds - time) / max(release, 1e-4))

    return np.clip(rise * fall, 0, 1)


def _bit_crush(samples: np.ndarray,
               bits: float,
               sample_rate: int) -> np.ndarray:
    """The coarse sound of an old chip: the wave held at `sample_rate` samples a second and rounded to `bits` bits."""

    held = samples
    if sample_rate < RATE:
        step = int(RATE / sample_rate)
        held = np.repeat(samples[::step], step)[:len(samples)]
    levels = 2 ** (bits - 1)

    return np.round(held * levels) / levels


def _add_echo(samples: np.ndarray,
              tap_list: tuple[tuple[float, float], ...]) -> np.ndarray:
    """The sound with a quieter copy after each (delay in seconds, gain) tap; the result is longer by the last delay."""

    longest = max(delay for delay, _ in tap_list)
    echoed = np.concatenate([samples, np.zeros(int((longest + 0.05) * RATE))])
    for delay, gain in tap_list:
        first = int(delay * RATE)
        echoed[first:first + len(samples)] += samples * gain

    return echoed


def _place(track: np.ndarray,
           note: np.ndarray,
           start: float,
           gain: float = 1.0) -> None:
    """Add `note` to `track` where it starts `start` seconds in."""

    first = int(start * RATE)
    last = min(len(track), first + len(note))
    track[first:last] += note[:last - first] * gain


def _normalise(samples: np.ndarray) -> np.ndarray:
    """The sound scaled so its loudest sample is PEAK."""

    return (samples * (PEAK / np.abs(samples).max())).astype(np.float32)


def _make_select() -> np.ndarray:
    """Two quick rising bleeps: a menu item chosen."""

    first = _square(frequency=1320, seconds=0.035) * _gate(seconds=0.035)
    second = _square(frequency=1760, seconds=0.07) * _gate(seconds=0.07, attack=0.002)

    return np.concatenate([first, second])


def _make_cursor() -> np.ndarray:
    """One very short high tick: a cursor moving by one place."""

    return _square(frequency=1046, seconds=0.035) * _gate(seconds=0.035, attack=0.001, release=0.02)


def _make_open() -> np.ndarray:
    """Two thin bleeps, a fifth apart and rising: a window or a card opening."""

    first = _square(frequency=880, seconds=0.04, duty=0.25) * _gate(seconds=0.04)
    second = _square(frequency=1320, seconds=0.06, duty=0.25) * _gate(seconds=0.06)

    return np.concatenate([first, second])


def _make_hop() -> np.ndarray:
    """A short glide up from 400 to 900 Hz: a character jumping."""

    seconds = 0.12
    glide = np.linspace(400, 900, len(_times(seconds)))

    return _square(frequency=glide, seconds=seconds) * _gate(seconds=seconds)


def _make_charge_up() -> np.ndarray:
    """A square wave climbing from 120 to 700 Hz, pulsing faster as it climbs, with a rising rush of noise: power
    building before a shot."""

    seconds = 1.2
    time = _times(seconds)
    swell = np.linspace(0.1, 1, len(time)) ** 2
    pulse_speed = np.linspace(6, 22, len(time))
    pulse = 0.5 + 0.5 * np.sin(2 * np.pi * pulse_speed * time)
    tone = _square(frequency=np.linspace(120, 700, len(time)), seconds=seconds) * pulse * swell * 0.1
    rush_source = np.random.default_rng(3).standard_normal(len(time))
    band = scipy.signal.butter(2, 900, "low", fs=RATE, output="sos")
    rush = scipy.signal.sosfilt(band, rush_source) * np.linspace(0, 1, len(time)) ** 2 * 0.22
    tail = np.minimum(1, (seconds - time) / 0.03)                  # a short fall-off so it ends without a click

    return (tone + rush) * tail


def _make_power_up() -> np.ndarray:
    """Four thin square notes running up a major chord (C6 E6 G6 C7), with a short echo: a bonus collected."""

    run = np.zeros(int(0.5 * RATE))
    note_list = ((1047, 0.00), (1319, 0.05), (1568, 0.10), (2093, 0.15))
    for index, (frequency, start) in enumerate(note_list):
        note = _square(frequency=frequency, seconds=0.12, duty=0.125) * _gate(seconds=0.12, attack=0.002, release=0.08)
        _place(track=run, note=note, start=start, gain=1 - index * 0.15)

    return _add_echo(samples=run * 0.25, tap_list=((0.12, 0.3), (0.21, 0.18)))


def _make_blast() -> np.ndarray:
    """A burst of crushed noise whose brightness falls fast, over a 48 Hz thump: an explosion."""

    seconds = 0.9
    time = _times(seconds)
    source = np.random.default_rng(11).standard_normal(len(time))
    block = 960
    burst = np.zeros(len(time))
    for first in range(0, len(time), block):
        cutoff = 6000 * np.exp(-first / RATE * 5) + 200
        band = scipy.signal.butter(2, cutoff, "low", fs=RATE, output="sos")
        context = scipy.signal.sosfilt(band, source[max(0, first - 3000):first + block])
        piece = context[-len(source[first:first + block]):]
        burst[first:first + len(piece)] = piece
    burst = burst / np.abs(burst).max()
    crushed = _bit_crush(samples=burst * _decay(seconds, 0.22), bits=6, sample_rate=22050)
    thump = _sine(frequency=48, seconds=seconds) * _decay(seconds, 0.25) * 0.9
    blast = crushed + thump
    fade_start = int(0.62 * RATE)
    blast[fade_start:] *= np.linspace(1, 0, len(blast) - fade_start)

    return blast


def _make_bit_drop() -> np.ndarray:
    """A square wave falling from 700 to 120 Hz, crushed to 7 bits: something dropping or failing."""

    seconds = 0.42
    glide = np.linspace(700, 120, len(_times(seconds)))
    fall = _square(frequency=glide, seconds=seconds) * _decay(seconds, 0.16)

    return _bit_crush(samples=fall, bits=7, sample_rate=24000) * _gate(seconds=seconds, attack=0.001, release=0.03)


def _make_sparkle() -> np.ndarray:
    """Five quiet high pings at random steps of a scale: something shining."""

    sparkle = np.zeros(int(0.9 * RATE))
    steps = np.random.default_rng(7)
    for index in range(5):
        frequency = 2637 * 2 ** (steps.integers(0, 5) / 12)
        ping = _sine(frequency=frequency, seconds=0.2) * _decay(0.2, 0.05) * _gate(seconds=0.2, attack=0.001, release=0.02)
        _place(track=sparkle, note=ping, start=index * 0.12 + 0.05)

    return sparkle


def _make_level_up() -> np.ndarray:
    """A rising run of six square notes ending on a long bright one, with a short echo: a level reached."""

    jingle = np.zeros(int(0.95 * RATE))
    run_list = ((784, 0.00), (988, 0.09), (1175, 0.18), (1568, 0.27), (1976, 0.36))
    for frequency, start in run_list:
        note = _square(frequency=frequency, seconds=0.08) * _gate(seconds=0.08, attack=0.002, release=0.02)
        _place(track=jingle, note=note, start=start)
    last = _square(frequency=2349, seconds=0.5, duty=0.25) * _decay(0.5, 0.2) * _gate(seconds=0.5, release=0.08)
    _place(track=jingle, note=last, start=0.45)

    return _add_echo(samples=jingle * 0.3, tap_list=((0.12, 0.3), (0.21, 0.18)))


def make_effects() -> dict[str, np.ndarray]:
    """Give me the ten effects as {id: samples}, each mono at RATE, loudest sample PEAK, every one the same on each run.
    The ids are the file names without `.wav`."""

    recipe_list = {"select": _make_select, "cursor": _make_cursor, "open": _make_open, "hop": _make_hop,
                   "charge-up": _make_charge_up, "power-up": _make_power_up, "blast": _make_blast,
                   "bit-drop": _make_bit_drop, "sparkle": _make_sparkle, "level-up": _make_level_up}

    return {f"{FILE_PREFIX}{name}": _normalise(recipe()) for name, recipe in recipe_list.items()}


def write_effects(output_dir: Path = OUTPUT_DIR) -> list[Path]:
    """Write the ten effects as 16-bit WAV files into `output_dir` and give me their paths."""

    output_dir.mkdir(parents=True, exist_ok=True)
    written = []
    for effect_id, samples in make_effects().items():
        wav_file = output_dir / f"{effect_id}.wav"
        soundfile.write(wav_file, samples, RATE, subtype="PCM_16")
        written.append(wav_file)

    return written


def main() -> None:
    for wav_file in write_effects():
        info = soundfile.info(wav_file)
        samples, _ = soundfile.read(wav_file, dtype="float32")
        peak_db = 20 * np.log10(np.abs(samples).max())
        print(f"{wav_file.name}: {info.duration:.3f} s, peak {peak_db:.2f} dBFS")


if __name__ == "__main__":
    main()
