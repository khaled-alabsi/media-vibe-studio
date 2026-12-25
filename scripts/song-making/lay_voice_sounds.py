"""Lay clean short voice sounds on the beat of a song that has none.

The music model sings and plays in one go, and its very short voice sounds come out broken. So the voice is split off the song with Demucs, short
breaths are taken from the split voices of other songs, and at most three of them are laid on offbeats of the song, now left, now right.

    python lay_voice_sounds.py --music ao/no_vocals.wav --beats ao.json --voice breath-machine/vocals.wav --voice velvet-breath/vocals.wav \
        --at 24 90 150 --output ao-clean.wav --sounds ao-sounds.wav

`--beats` is what `song_visualizer/analyze_song.py` of mvs-sp wrote for the song. `--sounds` gets all chosen sounds one after the other, to be checked."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import soundfile

FRAME_S = 0.01                    # one step of the loudness curve
SHORTEST_S = 0.12
LONGEST_S = 0.6
QUIET_SHARE = 0.12                # a sound starts and ends where the voice is this much quieter than its loudest moment
MOST_SOUNDS = 12                  # that are kept and written out to be checked
MOST_PLACES = 3                   # more than three of them in one song are too many for the listener
LOWEST_TONE_HZ = 170              # what lies under it in a split voice is left over from the drums and the bass
ECHO_SHARE = 0.28


def _read_mono(path: Path) -> tuple[np.ndarray, int]:
    """Give me the sound of a file as one channel, with its samples a second."""

    sound, rate = soundfile.read(path, always_2d=True)

    return sound.mean(axis=1), rate


def _cut_low_tones(sound: np.ndarray,
                   rate: int) -> np.ndarray:
    """Give me the sound without the tones under `LOWEST_TONE_HZ`."""

    tones = np.fft.rfft(sound)
    pitch = np.fft.rfftfreq(len(sound), 1 / rate)
    tones *= np.clip((pitch - LOWEST_TONE_HZ * 0.7) / (LOWEST_TONE_HZ * 0.3), 0, 1)

    return np.fft.irfft(tones, len(sound))


def _measure_loudness(sound: np.ndarray,
                      rate: int) -> np.ndarray:
    """Give me how loud the sound is in each step of `FRAME_S`."""

    step = int(rate * FRAME_S)
    frames = sound[: len(sound) // step * step].reshape(-1, step)

    return np.sqrt((frames ** 2).mean(axis=1))


def _find_short_sounds(voice_path: Path) -> list[tuple[float, np.ndarray, int]]:
    """Give me every short sound of a split voice that stands alone, each with how much it stands out and its samples a second."""

    voice, rate = _read_mono(path=voice_path)
    voice = _cut_low_tones(sound=voice, rate=rate)
    music, _ = _read_mono(path=voice_path.with_name("no_vocals.wav"))
    loudness = _measure_loudness(sound=voice, rate=rate)
    music_loudness = _measure_loudness(sound=music, rate=rate)
    usual = np.percentile(loudness, 90)
    step = int(rate * FRAME_S)
    found = []
    peak = 1
    while peak < len(loudness) - 1:
        # 1. A moment louder than all beside it
        near = loudness[max(peak - 15, 0): peak + 16]
        if loudness[peak] < usual * 0.7 or loudness[peak] < near.max():
            peak += 1
            continue

        # 2. Its start and end: where the voice falls quiet on each side
        quiet = loudness[peak] * QUIET_SHARE
        start = peak
        while start > 0 and loudness[start] > quiet:
            start -= 1
        end = peak
        while end < len(loudness) - 1 and loudness[end] > quiet:
            end += 1
        long_s = (end - start) * FRAME_S

        # 3. Only a short one that begins fast is kept; it stands out more the less music played beside it
        if SHORTEST_S <= long_s <= LONGEST_S and (peak - start) * FRAME_S < 0.25:
            cut = voice[start * step: end * step].copy()
            stands_out = loudness[start:end].mean() / (music_loudness[start:end].mean() + 1e-4)
            found.append((float(stands_out), cut, rate))
        peak = end + 1

    return found


def _prepare_sound(cut: np.ndarray,
                   rate: int) -> np.ndarray:
    """Give me the sound with soft ends and the loudness every sound gets."""

    rise, fall = int(rate * 0.006), int(len(cut) * 0.35)
    shaped = cut.copy()
    shaped[:rise] *= np.linspace(0, 1, rise)
    shaped[-fall:] *= np.linspace(1, 0, fall) ** 1.5
    loudest = np.sort(np.abs(shaped))[-max(len(shaped) // 200, 1)]

    return shaped / max(loudest, 1e-6)


def _add_sound(target: np.ndarray,
               sound: np.ndarray,
               at: int,
               gain: float,
               side: float) -> None:
    """Add the sound to a stereo track from the sample `at` on; `side` runs from -1, left, to 1, right."""

    end = min(at + len(sound), len(target))
    if end <= at:
        return
    left, right = np.cos((side + 1) * np.pi / 4), np.sin((side + 1) * np.pi / 4)
    target[at:end, 0] += sound[: end - at] * gain * left
    target[at:end, 1] += sound[: end - at] * gain * right


def _choose_places(beat_list: list[float],
                   moment_list: list[float]) -> list[float]:
    """Give me the offbeat nearest to each wanted moment of the song."""

    beats = np.array(beat_list)
    offbeats = (beats[:-1] + beats[1:]) / 2

    return [float(offbeats[np.abs(offbeats - moment).argmin()]) for moment in moment_list]


def _parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Lay clean short voice sounds on the beat of a song.")
    parser.add_argument("--music", type=Path, required=True, help="the song without its voice, no_vocals.wav of Demucs")
    parser.add_argument("--beats", type=Path, required=True, help="the measured beats of the song, a JSON of analyze_song.py")
    parser.add_argument("--voice", type=Path, action="append", required=True, help="a split voice to take sounds from, vocals.wav of Demucs with its no_vocals.wav beside it")
    parser.add_argument("--output", type=Path, required=True, help="the finished song, a WAV")
    parser.add_argument("--sounds", type=Path, required=True, help="where all chosen sounds are written one after the other")
    parser.add_argument("--level", type=float, default=0.5, help="how loud a sound is against the usual loudest moments of the music")
    parser.add_argument("--at", type=float, nargs="+", required=True, help="the seconds of the song near which a sound comes, at most three")
    args = parser.parse_args()
    if len(args.at) > MOST_PLACES:
        parser.error(f"a song gets at most {MOST_PLACES} voice sounds")

    return args


def main() -> None:
    args = _parse_arguments()
    music, rate = soundfile.read(args.music, always_2d=True)

    # 1. The best short sounds of all voices
    candidates = [one for voice_path in args.voice for one in _find_short_sounds(voice_path=voice_path)]
    candidates.sort(key=lambda one: -one[0])
    kept = candidates[:MOST_SOUNDS]
    if not kept:
        raise SystemExit("no short sound stands alone in these voices")
    if any(sound_rate != rate for _, _, sound_rate in kept):
        raise SystemExit("the voices and the music do not have the same samples a second")
    sounds = [_prepare_sound(cut=cut, rate=rate) for _, cut, _ in kept]
    lengths = ", ".join(f"{len(cut) / rate:.2f} s (x{stands_out:.1f})" for stands_out, cut, _ in kept)
    print(f"{len(candidates)} short sounds found, {len(sounds)} kept: {lengths}")
    gap = np.zeros(int(rate * 0.4))
    soundfile.write(args.sounds, np.concatenate([part for sound in sounds for part in (sound * 0.6, gap)]), rate)

    # 2. Their places on the beat, and each one's echo a dotted eighth later on the other side
    beat_list = json.loads(args.beats.read_text(encoding="utf-8"))["steadyBeats"]
    places = _choose_places(beat_list=beat_list, moment_list=args.at)
    echo_s = 0.75 * float(np.median(np.diff(beat_list)))
    voices = np.zeros_like(music)
    usual_peak = float(np.percentile(np.abs(music), 99))
    gain = args.level * usual_peak
    for number, t in enumerate(places):
        sound = sounds[number % len(sounds)]
        side = 0.35 * (1 if number % 2 else -1)
        _add_sound(target=voices, sound=sound, at=int(t * rate), gain=gain, side=side)
        _add_sound(target=voices, sound=sound, at=int((t + echo_s) * rate), gain=gain * ECHO_SHARE, side=-side)

    # 3. Music and sounds together, never over full scale
    mixed = music + voices
    mixed *= min(1.0, 0.985 / np.abs(mixed).max())
    soundfile.write(args.output, mixed, rate, subtype="PCM_24")
    print(f"{len(places)} sounds laid on {len(beat_list)} beats: {args.output}")


if __name__ == "__main__":
    main()
