"""Hours of sound for sleep are made of short pieces: two sounds lie over each other at the asked distance, and joined pieces flow into each other and
back to the start with no gap, by the script `scripts/song-making/make_sleep_sounds.py`."""

import importlib.util
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import soundfile

from support import harness

SCRIPT_PATH = Path(__file__).resolve().parents[2] / "scripts" / "song-making" / "make_sleep_sounds.py"
RATE = 48000


def _load_script():
    """Give me the script loaded as a module."""

    spec = importlib.util.spec_from_file_location("make_sleep_sounds_under_test", SCRIPT_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    return module


def _make_noise(seconds: float, seed: int) -> np.ndarray:
    """Give me even noise in stereo."""

    return np.random.default_rng(seed).normal(0.0, 0.1, (int(seconds * RATE), 2))


def _measure_level(sound: np.ndarray) -> float:
    """Give me how loud a sound is, in decibels."""

    return float(20 * np.log10(np.sqrt(np.mean(sound ** 2))))


def test_the_second_sound_lies_under_the_first_by_the_asked_decibels() -> None:
    script = _load_script()
    first, second = _make_noise(seconds=2, seed=1), _make_noise(seconds=3, seed=2) * 7

    both = script.lay_together(first=first, second=second, second_below=5.0)

    distance = _measure_level(first) - _measure_level(both - first)
    harness.check(name="two sounds laid together last as long as the first one", is_ok=len(both) == len(first))
    harness.check(name="the second sound lies 5 decibels under the first", is_ok=abs(distance - 5.0) < 0.1, detail=f"it lies {distance:.2f}")


def test_joined_pieces_have_no_gap_and_flow_back_into_the_first() -> None:
    script = _load_script()
    piece_list = [_make_noise(seconds=5, seed=seed) for seed in (1, 2, 3)]

    joined = script.join_pieces(piece_list=piece_list, over_seconds=1.0)

    harness.check(name="each piece gives its length less the second in which it flows into the next one", is_ok=len(joined) == 3 * 4 * RATE)
    turned = np.roll(joined, 2 * RATE, axis=0)          # the seam from the last piece to the first now lies inside
    tenth = RATE // 10
    level_list = [_measure_level(turned[start:start + tenth]) for start in range(0, len(turned), tenth)]
    distance = max(level_list) - min(level_list)
    harness.check(name="no tenth of a second is louder or quieter than the others, seams included", is_ok=distance < 1.0, detail=f"{distance:.2f} dB")


def test_a_note_after_a_short_pause_is_no_jump_defect() -> None:
    # The defect: every calm song with pauses between its notes was called NOT EVEN, since each note was compared with the silence before it.
    # The fix: a second is compared with the loudest of the ten seconds before it.
    script = _load_script()
    song = _make_noise(seconds=60, seed=1)
    song[20 * RATE:23 * RATE] *= 0.02
    loud_song = song.copy()
    loud_song[40 * RATE:42 * RATE] *= 4

    pause_rise, loud_rise = script.find_largest_rise(sound=song), script.find_largest_rise(sound=loud_song)

    harness.check(name="the same loudness after three quiet seconds is no jump", is_ok=pause_rise < 1.0, detail=f"found {pause_rise:.1f} dB")
    harness.check(name="a second four times as loud as those before it is a jump of 12 dB", is_ok=abs(loud_rise - 12.0) < 0.5, detail=f"found {loud_rise:.1f}")


def test_another_seed_makes_another_noise_and_the_same_seed_the_same() -> None:
    folder = Path(tempfile.mkdtemp())
    sound_dict = {}
    for name, seed_list in {"plain": [], "seven": ["--seed", "7"], "eight": ["--seed", "8"]}.items():
        sound_path = folder / f"{name}.wav"
        subprocess.run(args=[sys.executable, str(SCRIPT_PATH), "noise", "rain", str(sound_path), "--seconds", "20", *seed_list], check=True, capture_output=True)
        sound_dict[name] = soundfile.read(file=sound_path)[0]

    likeness = float(np.corrcoef(sound_dict["plain"][:, 0], sound_dict["eight"][:, 0])[0, 1])
    harness.check(name="with no seed the noise is the one of seed 7", is_ok=np.array_equal(sound_dict["plain"], sound_dict["seven"]))
    harness.check(name="seed 8 makes another noise", is_ok=abs(likeness) < 0.05, detail=f"they are alike by {likeness:.3f}")


def test_a_slower_song_is_longer_and_deeper() -> None:
    script = _load_script()
    song_path = Path(tempfile.mkdtemp()) / "tone.wav"
    soundfile.write(file=song_path, data=0.3 * np.sin(2 * np.pi * 400 * np.arange(4 * RATE) / RATE), samplerate=RATE)

    slow = script.read_song(song_path=song_path, speed=0.8)

    pitch = float(np.argmax(np.abs(np.fft.rfft(slow[:, 0])))) * RATE / len(slow)
    harness.check(name="four seconds at a speed of 0.8 last five", is_ok=len(slow) == 5 * RATE, detail=f"they last {len(slow) / RATE:.2f}")
    harness.check(name="a tone of 400 goes down to 320", is_ok=abs(pitch - 320) < 1, detail=f"it is {pitch:.0f}")


def test_a_song_loses_its_long_silent_end() -> None:
    script = _load_script()
    song = _make_noise(seconds=60, seed=1)
    song[45 * RATE:] *= 0.001

    calm = script.calm_song(song=song)

    harness.check(name="the song ends where its sound ends", is_ok=44 * RATE < len(calm) < 47 * RATE, detail=f"after {len(calm) / RATE:.1f} s")


def test_a_song_ends_before_the_rest_that_a_last_note_follows_defect() -> None:
    # The defect: a song with a rest of three seconds before its last note kept both, and a hole came back at every repeat of a video of hours.
    # The fix: a song ends before a long rest in its last part; a rest in its middle stays.
    script = _load_script()
    song = _make_noise(seconds=60, seed=1)
    song[20 * RATE:24 * RATE] *= 0.001
    song[53 * RATE:57 * RATE] *= 0.001

    calm = script.calm_song(song=song)

    harness.check(name="the song ends where the rest before its last note begins", is_ok=52 * RATE < len(calm) < 54 * RATE, detail=f"after {len(calm) / RATE:.1f} s")


def test_a_piece_too_short_to_flow_into_the_next_is_refused() -> None:
    script = _load_script()
    message = ""
    try:
        script.join_pieces(piece_list=[_make_noise(seconds=5, seed=1), _make_noise(seconds=2, seed=2)], over_seconds=1.0)
    except SystemExit as refusal:
        message = str(refusal)

    harness.check(name="a piece shorter than three times the overlap is refused", is_ok="STOPPED" in message, detail=message)
