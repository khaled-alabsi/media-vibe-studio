"""Makes the sounds of a baby's sleep music: noise that never changes suddenly, alone or under a quiet song.

Usage, from the program folder:
  .venv/bin/python scripts/song-making/make_sleep_sounds.py noise <white|rain|waves|womb|fan|heartbeat> <out.wav> [--seconds 180]
      Makes one noise. Its end flows into its beginning, so it can be played in a loop with no seam.
  .venv/bin/python scripts/song-making/make_sleep_sounds.py layer <noise> <noise> <out.wav> [--second-below 4] [--seconds 180]
      Lays two noises over each other, the second so many decibels quieter. The result loops with no seam too.
  .venv/bin/python scripts/song-making/make_sleep_sounds.py join <piece.wav> <piece.wav> ... <out.wav> [--over 8]
      Joins pieces into one long sound: each flows into the next one within so many seconds, and the last one into the first.
  .venv/bin/python scripts/song-making/make_sleep_sounds.py calm <song.wav> <out.wav> [--speed 1]
      Calms a song for sleep: takes the sharp heights off, holds back every loud moment, and fades it in and out. A speed of 0.8 makes it slower and deeper.
  .venv/bin/python scripts/song-making/make_sleep_sounds.py mix <song.wav> <noise> <out.wav> [--noise-below 6]
      Lays a noise under a calmed song, so many decibels quieter than the song.
`noise`, `layer` and `mix` take --seed <number>: another number makes another noise, for a video that must not sound like an earlier one.
Every output has the same low loudness, and the last line says it with the largest rise of a second above the loudest of the ten
seconds before it: a rise of more than 6 decibels wakes a child, and such a piece is made again.
"""

import argparse
import subprocess
from pathlib import Path

import numpy as np
import soundfile
from scipy import signal

RATE = 48000
TARGET_LOUDNESS = -24.0                                  # LUFS: about half as loud as a song on YouTube
FADE_SECONDS = 6.0
LARGEST_RISE = 6.0                                       # decibels above the loudest of the seconds just before
KNOWN_SECONDS = 10                                       # how long the ear stays used to a loudness
QUIETEST_END = 15.0                                      # decibels under a song's usual loudness: an end quieter than that is cut off
LONGEST_REST = 1.5                                       # seconds of almost nothing in the last part of a song, before which the song ends
LAST_PART = 0.2                                          # share of the song that counts as its last part
HEART_BEATS_PER_MINUTE = 60


def shape_noise(seconds: float,
                find_strength,
                generator: np.random.Generator) -> np.ndarray:
    """Give me stereo noise whose strength at each pitch is `find_strength(pitch in Hz)`, and whose end flows into its beginning."""

    count = int(seconds * RATE)
    pitch_array = np.fft.rfftfreq(n=count, d=1 / RATE)
    strength_array = find_strength(np.maximum(pitch_array, 1.0))
    strength_array[pitch_array < 25] = 0                 # no speaker plays it, and it only takes room
    channel_list = []
    shared = np.exp(2j * np.pi * generator.random(len(pitch_array)))
    for _ in range(2):
        own = np.exp(2j * np.pi * generator.random(len(pitch_array)))
        channel_list.append(np.fft.irfft(strength_array * (0.7 * shared + 0.7 * own), n=count))
    noise = np.stack(channel_list, axis=1)

    return noise / np.sqrt(np.mean(noise ** 2))


def fall_above(pitch: np.ndarray,
               corner: float,
               steepness: float) -> np.ndarray:
    return 1 / (1 + (pitch / corner) ** steepness)


def rise_above(pitch: np.ndarray,
               corner: float,
               steepness: float) -> np.ndarray:
    return 1 - fall_above(pitch=pitch, corner=corner, steepness=steepness)


def add_round(sound: np.ndarray,
              start: int,
              piece: np.ndarray) -> None:
    """Add a short sound at a place; what runs over the end goes on at the beginning."""

    place_array = (start + np.arange(len(piece))) % len(sound)
    np.add.at(sound, place_array, piece)


def make_white(seconds: float,
               generator: np.random.Generator) -> np.ndarray:
    """Even, warm noise: every pitch, with the sharp ones held back."""

    return shape_noise(seconds=seconds,
                       find_strength=lambda pitch: pitch ** -0.35 * fall_above(pitch=pitch, corner=5200, steepness=2.2),
                       generator=generator)


def make_rain(seconds: float,
              generator: np.random.Generator) -> np.ndarray:
    """Rain on a roof: a soft even bed, and many small drops at places of their own."""

    bed = shape_noise(seconds=seconds,
                      find_strength=lambda pitch: pitch ** -0.45 * rise_above(pitch=pitch, corner=180, steepness=2) * fall_above(pitch=pitch, corner=4200, steepness=2.4),
                      generator=generator)
    drops = np.zeros_like(bed)
    for _ in range(int(seconds * 34)):
        pitch = generator.uniform(320, 1900)
        length = int(generator.uniform(0.012, 0.045) * RATE)
        time_array = np.arange(length) / RATE
        swell = np.minimum(time_array / 0.002, 1) * np.exp(-time_array * generator.uniform(90, 240))
        drop = np.sin(2 * np.pi * pitch * time_array * (1 - 1.6 * time_array)) * swell * generator.uniform(0.15, 1.0) ** 2
        side = generator.uniform(0.2, 0.8)
        add_round(sound=drops, start=int(generator.integers(len(bed))), piece=np.stack([drop * (1 - side), drop * side], axis=1))

    return bed + 12.0 * drops                             # the bed's own peaks lie near 4: only the largest drops stand out


def make_heartbeat(seconds: float,
                   generator: np.random.Generator) -> np.ndarray:
    """A calm heart heard through a body: two soft low thumps for each beat, with enough upper sound for a phone's speaker."""

    count = int(seconds * RATE)
    heart = np.zeros((count, 2))
    beat_count = round(seconds * HEART_BEATS_PER_MINUTE / 60)
    for beat in range(beat_count):
        strength = generator.uniform(0.92, 1.0)
        for late, pitch, loud in [(0.0, 58, 1.0), (0.31, 74, 0.62)]:
            time_array = np.arange(int(0.34 * RATE)) / RATE
            swell = np.sin(np.minimum(time_array / 0.045, 1) * np.pi / 2) ** 2 * np.exp(-time_array * 15)
            thump = sum(part * np.sin(2 * np.pi * pitch * times * time_array) for times, part in [(1, 1.0), (2, 0.42), (3, 0.16)]) * swell
            add_round(sound=heart, start=int((beat / beat_count * seconds + late) * RATE), piece=np.stack([thump, thump], axis=1) * loud * strength)

    return heart / np.max(np.abs(heart))


def make_womb(seconds: float,
              generator: np.random.Generator) -> np.ndarray:
    """What a child hears before its birth: a deep rush that swells after each beat of a heart."""

    rush = shape_noise(seconds=seconds,
                       find_strength=lambda pitch: pitch ** -0.55 * fall_above(pitch=pitch, corner=620, steepness=2.6),  # a phone plays nothing below about 200 Hz
                       generator=generator)
    phase_array = (np.arange(len(rush)) / RATE * HEART_BEATS_PER_MINUTE / 60) % 1
    swell_array = 0.72 + 0.28 * np.cos(2 * np.pi * (phase_array - 0.30))

    return rush * swell_array[:, None] + 1.7 * make_heartbeat(seconds=seconds, generator=generator)


def make_fan(seconds: float,
             generator: np.random.Generator) -> np.ndarray:
    """A small fan in the corner: soft air and a low hum of its motor."""

    air = shape_noise(seconds=seconds,
                      find_strength=lambda pitch: pitch ** -0.7 * fall_above(pitch=pitch, corner=2600, steepness=2.4),
                      generator=generator)
    time_array = np.arange(len(air)) / RATE
    hum = sum(part * np.sin(2 * np.pi * pitch * time_array) for pitch, part in [(100, 0.10), (150, 0.05), (200, 0.045)])
    turning = 1 + 0.05 * np.sin(2 * np.pi * 7 * time_array)

    return air * turning[:, None] + hum[:, None]


def make_waves(seconds: float,
               generator: np.random.Generator) -> np.ndarray:
    """A calm sea on a flat beach: long waves that come and run back, one about every nine seconds, over a rush that never stops."""

    bed = shape_noise(seconds=seconds,
                      find_strength=lambda pitch: pitch ** -0.65 * fall_above(pitch=pitch, corner=1500, steepness=2.2),
                      generator=generator)
    foam = shape_noise(seconds=seconds,
                       find_strength=lambda pitch: pitch ** -0.40 * rise_above(pitch=pitch, corner=220, steepness=2) * fall_above(pitch=pitch, corner=3600, steepness=2.2),
                       generator=generator)
    swell_array = np.zeros((len(bed), 1))
    wave_count = round(seconds / 9.0)
    for wave in range(wave_count):
        rising, falling = generator.uniform(3.4, 4.6), generator.uniform(5.5, 7.5)
        up = np.sin(np.linspace(0, np.pi / 2, int(rising * RATE))) ** 2
        down = np.cos(np.linspace(0, np.pi / 2, int(falling * RATE))) ** 2
        start = int((wave + generator.uniform(-0.12, 0.12)) / wave_count * len(bed))
        add_round(sound=swell_array, start=start, piece=np.concatenate([up, down])[:, None] * generator.uniform(0.65, 1.0))

    return 0.62 * bed + 0.95 * foam * swell_array


NOISE_DICT = {"white": make_white, "rain": make_rain, "waves": make_waves, "womb": make_womb, "fan": make_fan, "heartbeat": make_heartbeat}


def lay_together(first: np.ndarray,
                 second: np.ndarray,
                 second_below: float) -> np.ndarray:
    """Give me both sounds at once, the second so many decibels quieter than the first."""

    level = np.sqrt(np.mean(first ** 2)) / np.sqrt(np.mean(second ** 2)) * 10 ** (-second_below / 20)

    return first + second[:len(first)] * level


def join_pieces(piece_list: list[np.ndarray],
                over_seconds: float) -> np.ndarray:
    """Give me the pieces one after the other, each flowing into the next one, and the last one into the first."""

    count = int(over_seconds * RATE)
    if any(len(piece) < 3 * count for piece in piece_list):
        raise SystemExit(f"STOPPED: a piece is shorter than three times the {over_seconds:.0f} seconds in which it flows into the next one")
    ramp = np.sin(np.linspace(0, np.pi / 2, count))[:, None]
    joined = np.zeros((sum(len(piece) - count for piece in piece_list), 2))
    start = 0
    for piece in piece_list:
        soft = piece.copy()
        soft[:count] *= ramp
        soft[-count:] *= ramp[::-1]
        add_round(sound=joined, start=start, piece=soft)
        start += len(piece) - count

    return joined


def calm_song(song: np.ndarray) -> np.ndarray:
    """Give me the song with its sharp heights off and its loud moments held back, faded in and out."""

    # 1. Nothing sharp, nothing that only shakes the speaker
    soft = signal.sosfiltfilt(signal.butter(N=1, Wn=5200, btype="lowpass", fs=RATE, output="sos"), song, axis=0)
    soft = signal.sosfiltfilt(signal.butter(N=2, Wn=45, btype="highpass", fs=RATE, output="sos"), soft, axis=0)

    # 2. What is louder than the song's usual loudness comes down to a third of the way, slowly
    window = signal.windows.hann(int(0.8 * RATE))
    loud_array = np.sqrt(np.maximum(signal.fftconvolve(np.mean(soft ** 2, axis=1), window / window.sum(), mode="same"), 1e-12))
    usual = np.percentile(loud_array, 55)
    gain_array = np.where(loud_array > usual, (usual / loud_array) ** 0.67, 1.0)
    soft = soft * gain_array[:, None]

    # 3. Many songs end on a long rest of almost nothing, which would be a hole between two pieces of a long video
    heard_array = np.flatnonzero(loud_array > usual * 10 ** (-QUIETEST_END / 20))
    rest_place_array = np.flatnonzero(np.diff(heard_array) > LONGEST_REST * RATE)
    late_rest_list = [place for place in rest_place_array if heard_array[place] > len(soft) * (1 - LAST_PART)]
    last_heard = heard_array[late_rest_list[0]] if late_rest_list else heard_array[-1]    # a last note after a long rest goes too
    soft = soft[:last_heard + 1]

    # 4. Silence, sound, silence
    return fade_ends(sound=soft)


def fade_ends(sound: np.ndarray) -> np.ndarray:
    count = int(FADE_SECONDS * RATE)
    ramp = np.sin(np.linspace(0, np.pi / 2, count)) ** 2
    faded = sound.copy()
    faded[:count] *= ramp[:, None]
    faded[-count:] *= ramp[::-1, None]

    return faded


def measure_loudness(sound_path: Path) -> float:
    answer = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-i", str(sound_path), "-af", "ebur128", "-f", "null", "-"],
                            capture_output=True,
                            text=True,
                            check=True)
    line_list = [line for line in answer.stderr.splitlines() if line.strip().startswith("I:")]

    return float(line_list[-1].split()[1])


def find_largest_rise(sound: np.ndarray) -> float:
    """How many decibels a second lies above the loudest of the seconds just before it, at most, leaving out the fades."""

    first, last = int(FADE_SECONDS + 1), int(len(sound) / RATE - FADE_SECONDS - 1)
    loud_list = [10 * np.log10(np.mean(sound[second * RATE:(second + 1) * RATE] ** 2) + 1e-7) for second in range(first, last)]
    # A note after a short pause wakes nobody: the ear still knows the notes before the pause
    rise_list = [loud - max(loud_list[max(0, number - KNOWN_SECONDS):number]) for number, loud in enumerate(loud_list) if number]

    return float(max(rise_list))


def save_sound(sound: np.ndarray,
               out_path: Path) -> None:
    """Write the sound at the loudness all pieces have, and say how loud and how even it is."""

    out_path.parent.mkdir(parents=True, exist_ok=True)
    sound = sound / np.max(np.abs(sound)) * 0.5
    soundfile.write(file=out_path, data=sound, samplerate=RATE, subtype="PCM_24")
    sound = sound * 10 ** ((TARGET_LOUDNESS - measure_loudness(sound_path=out_path)) / 20)
    peak = float(np.max(np.abs(sound)))
    if peak > 0.9:
        raise SystemExit(f"STOPPED: {out_path.name} has single moments far louder than the rest (peak {peak:.2f})")
    soundfile.write(file=out_path, data=sound, samplerate=RATE, subtype="PCM_24")
    rise = find_largest_rise(sound=sound)
    state = "EVEN" if rise <= LARGEST_RISE else "NOT EVEN, make it again"
    print(f"{state}: {out_path.name}, {len(sound) / RATE:.0f} s, {measure_loudness(sound_path=out_path):.1f} LUFS, peak {peak:.2f}, largest rise {rise:.1f} dB")


def read_song(song_path: Path,
              speed: float = 1.0) -> np.ndarray:
    """Give me the song at a speed, as a tape that runs slower: longer and deeper."""

    song, rate = soundfile.read(file=song_path, always_2d=True)
    played_rate = round(rate * speed / 100) * 100
    if played_rate != RATE:
        song = signal.resample_poly(song, up=RATE // 100, down=played_rate // 100, axis=0)

    return song if song.shape[1] == 2 else np.repeat(song[:, :1], repeats=2, axis=1)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    command_parsers = parser.add_subparsers(dest="command", required=True)
    noise_parser = command_parsers.add_parser("noise")
    noise_parser.add_argument("noise", choices=list(NOISE_DICT))
    noise_parser.add_argument("out", type=Path)
    noise_parser.add_argument("--seconds", type=float, default=180)
    calm_parser = command_parsers.add_parser("calm")
    calm_parser.add_argument("song", type=Path)
    calm_parser.add_argument("out", type=Path)
    mix_parser = command_parsers.add_parser("mix")
    mix_parser.add_argument("song", type=Path)
    mix_parser.add_argument("noise", choices=list(NOISE_DICT))
    mix_parser.add_argument("out", type=Path)
    mix_parser.add_argument("--noise-below", type=float, default=6)
    for song_parser in (calm_parser, mix_parser):
        song_parser.add_argument("--speed", type=float, default=1.0, help="0.8 plays the song slower and deeper, as a slow tape does")
    layer_parser = command_parsers.add_parser("layer")
    layer_parser.add_argument("first", choices=list(NOISE_DICT))
    layer_parser.add_argument("second", choices=list(NOISE_DICT))
    layer_parser.add_argument("out", type=Path)
    layer_parser.add_argument("--second-below", type=float, default=4)
    layer_parser.add_argument("--seconds", type=float, default=180)
    join_parser = command_parsers.add_parser("join")
    join_parser.add_argument("pieces", type=Path, nargs="+")
    join_parser.add_argument("out", type=Path)
    join_parser.add_argument("--over", type=float, default=8)
    for noisy_parser in (noise_parser, mix_parser, layer_parser):
        noisy_parser.add_argument("--seed", type=int, default=7, help="another number makes another noise of the same kind")
    options = parser.parse_args()
    generator = np.random.default_rng(seed=getattr(options, "seed", 7))      # the same number gives the same noise every time

    if options.command == "noise":
        save_sound(sound=NOISE_DICT[options.noise](seconds=options.seconds, generator=generator), out_path=options.out)
        return
    if options.command == "layer":
        first, second = [NOISE_DICT[noise](seconds=options.seconds, generator=generator) for noise in (options.first, options.second)]
        save_sound(sound=lay_together(first=first, second=second, second_below=options.second_below), out_path=options.out)
        return
    if options.command == "join":
        piece_list = [read_song(song_path=piece_path) for piece_path in options.pieces]
        save_sound(sound=join_pieces(piece_list=piece_list, over_seconds=options.over), out_path=options.out)
        return
    song = calm_song(song=read_song(song_path=options.song, speed=options.speed))
    if options.command == "mix":
        noise = NOISE_DICT[options.noise](seconds=len(song) / RATE, generator=generator)[:len(song)]
        level = np.sqrt(np.mean(song ** 2)) / np.sqrt(np.mean(noise ** 2)) * 10 ** (-options.noise_below / 20)
        song = song + fade_ends(sound=noise * level)
    save_sound(sound=song, out_path=options.out)


if __name__ == "__main__":
    main()
