"""The voice sample: the part of a long recording of one person's voice that a voice-copying model is best given. The cases
build recordings from synthetic sound (a voiced tone with a syllable beat for speech, white noise for a game's bleed, a quiet
hiss for the room) and check which seconds are taken, how long the sample is, and how loud it is."""

from __future__ import annotations

import argparse
import logging
import re
import tempfile
from pathlib import Path

import numpy as np
import soundfile

import config
from cli import HANDLERS, build_parser
from cli import voice_sample_command
from models.voice_sample_errors import VoiceSampleError
from services import saved_voice_service
from services import voice_sample_service
from support import harness

RATE = 48000
ROOM_AMPLITUDE = 0.0003                                       # the hiss of a quiet room under everything
TARGET_S = voice_sample_service.TARGET_SECONDS
LENGTH_TOLERANCE_S = 0.35                                     # a cut moves up to 0.15 s at each end to land in a pause


def _build_speech(seconds: float,
                  amplitude: float = 0.05,
                  seed: int = 1) -> np.ndarray:
    """Give me a voice-like sound: a 130 Hz tone with its harmonics, swelling and dipping 7 times a second like syllables."""

    time_array = np.arange(int(seconds * RATE)) / RATE
    random = np.random.default_rng(seed)
    tone = sum(np.sin(2 * np.pi * 130 * harmonic * time_array + random.uniform(0, 6.28)) / harmonic for harmonic in range(1, 13))
    beat = 0.03 + 0.97 * np.sin(2 * np.pi * 3.5 * time_array) ** 2

    return (amplitude * beat * tone / 3.0).astype(np.float32)


def _build_hiss(seconds: float,
                amplitude: float,
                seed: int = 2) -> np.ndarray:
    return (amplitude * np.random.default_rng(seed).standard_normal(int(seconds * RATE))).astype(np.float32)


def _build_track(part_list: list[np.ndarray]) -> np.ndarray:
    """Give me the parts one after the other, with the room's hiss under all of it."""

    track = np.concatenate(part_list)

    return (track + _build_hiss(seconds=len(track) / RATE, amplitude=ROOM_AMPLITUDE, seed=9)).astype(np.float32)


def _silence(seconds: float) -> np.ndarray:
    return np.zeros(int(seconds * RATE), dtype=np.float32)


def _find_rms_db(samples: np.ndarray) -> float:
    return float(20 * np.log10(np.sqrt(np.mean(samples.astype(np.float64) ** 2)) + 1e-12))


def _find_longest_quiet_run_s(samples: np.ndarray) -> float:
    """Give me the longest stretch of 20 ms pieces in `samples` that are quieter than a hundredth of the sample's loudest piece."""

    piece = int(0.02 * RATE)
    count = len(samples) // piece
    rms_array = np.sqrt((samples[:count * piece].reshape(count, piece).astype(np.float64) ** 2).mean(axis=1))
    is_quiet_array = rms_array < 0.01 * rms_array.max()
    longest = run = 0
    for is_quiet in is_quiet_array:
        run = run + 1 if is_quiet else 0
        longest = max(longest, run)

    return longest * 0.02


def _is_inside(stretch_list: list[tuple[float, float]],
               start_s: float,
               end_s: float) -> bool:
    return all(start_s - 0.05 <= start and end <= end_s + 0.05 for start, end in stretch_list)


def test_a_long_track_gives_a_sample_of_the_wanted_length_taken_from_the_speech():
    track = _build_track([_silence(4.0), _build_speech(seconds=25.0), _silence(4.0)])

    result = voice_sample_service.pick_voice_sample(samples=track, sample_rate=RATE)

    harness.check("the sample is as long as wanted", abs(result.seconds - TARGET_S) < LENGTH_TOLERANCE_S, f"{result.seconds:.2f} s")
    harness.check("the sample is one channel of float samples", result.samples.ndim == 1 and result.samples.dtype == np.float32)
    harness.check("the sample keeps the recording's rate", result.sample_rate == RATE)
    harness.check("every second taken lies inside the speech", _is_inside(result.stretch_list, 4.0, 29.0), str(result.stretch_list))
    harness.check("the speech found is 25 seconds", abs(result.speech_seconds - 25.0) < 0.3, f"{result.speech_seconds:.2f} s")


def test_a_stereo_recording_is_made_one_channel():
    mono = _build_track([_silence(2.0), _build_speech(seconds=15.0)])
    stereo = np.stack([mono, mono * 0.9], axis=1)

    result = voice_sample_service.pick_voice_sample(samples=stereo, sample_rate=RATE)

    harness.check("a two-channel recording gives one channel",
                  result.samples.ndim == 1 and abs(result.seconds - TARGET_S) < LENGTH_TOLERANCE_S)


def test_the_longest_loud_noise_of_the_game_is_not_taken_for_the_voice():
    # 7 s of voice, then 30 s of white noise that is louder than the voice and longer than any speech
    track = _build_track([_silence(2.0), _build_speech(seconds=7.0), _silence(2.0), _build_hiss(seconds=30.0, amplitude=0.2),
                          _silence(2.0)])

    result = voice_sample_service.pick_voice_sample(samples=track, sample_rate=RATE)

    harness.check("only the voice's 7 seconds were taken", _is_inside(result.stretch_list, 2.0, 9.0), str(result.stretch_list))
    harness.check("the sample is the 7 seconds there are, not padded to the wanted length", 6.5 < result.seconds < 7.3,
                  f"{result.seconds:.2f} s")


def test_clean_speech_is_taken_over_speech_with_noise_under_it():
    noisy = _build_speech(seconds=14.0, seed=3) + _build_hiss(seconds=14.0, amplitude=0.02, seed=4)
    clean = _build_speech(seconds=14.0, seed=5)
    track = _build_track([_silence(2.0), noisy, _silence(3.0), clean, _silence(2.0)])

    result = voice_sample_service.pick_voice_sample(samples=track, sample_rate=RATE)

    harness.check("the sample comes from the clean speech", _is_inside(result.stretch_list, 19.0, 33.0), str(result.stretch_list))


def test_speech_that_is_clipped_is_not_taken_when_clean_speech_is_there():
    clipped = np.clip(_build_speech(seconds=14.0, amplitude=0.9, seed=6) * 4.0, -1.0, 1.0)
    clean = _build_speech(seconds=14.0, seed=7) + _build_hiss(seconds=14.0, amplitude=0.002, seed=8)   # less clear than the clipped one, but not clipped
    track = _build_track([_silence(2.0), clipped, _silence(3.0), clean, _silence(2.0)])

    result = voice_sample_service.pick_voice_sample(samples=track, sample_rate=RATE)

    harness.check("the sample comes from the speech that is not clipped", _is_inside(result.stretch_list, 19.0, 33.0),
                  str(result.stretch_list))


def test_short_phrases_are_joined_with_short_pauses_into_one_sample():
    part_list = [_silence(2.0)]
    for index in range(6):
        part_list += [_build_speech(seconds=2.5, seed=10 + index), _silence(2.0)]

    result = voice_sample_service.pick_voice_sample(samples=_build_track(part_list), sample_rate=RATE)

    harness.check("the sample is as long as wanted", abs(result.seconds - TARGET_S) < LENGTH_TOLERANCE_S, f"{result.seconds:.2f} s")
    harness.check("it is joined from at least 4 phrases", len(result.stretch_list) >= 4, str(result.stretch_list))
    harness.check("no pause in it is longer than half a second", _find_longest_quiet_run_s(samples=result.samples) <= 0.5,
                  f"{_find_longest_quiet_run_s(samples=result.samples):.2f} s")


def test_the_sample_is_brought_to_one_loudness_whatever_the_recording_level():
    for amplitude in (0.01, 0.05, 0.4):
        track = _build_track([_silence(2.0), _build_speech(seconds=20.0, amplitude=amplitude)])

        result = voice_sample_service.pick_voice_sample(samples=track, sample_rate=RATE)

        rms_db = _find_rms_db(samples=result.samples)
        harness.check(f"a recording at {amplitude} comes out at the target loudness",
                      abs(rms_db - voice_sample_service.TARGET_RMS_DB) < 1.0, f"{rms_db:.1f} dB")
        harness.check(f"a recording at {amplitude} stays under the peak limit",
                      float(np.abs(result.samples).max()) <= voice_sample_service.PEAK_LIMIT + 1e-6)


def test_a_recording_with_no_voice_is_refused_in_plain_words():
    for name, track in (("a quiet room", _build_track([_silence(30.0)])),
                        ("game noise only", _build_track([_silence(2.0), _build_hiss(seconds=30.0, amplitude=0.2)]))):
        try:
            voice_sample_service.pick_voice_sample(samples=track, sample_rate=RATE)
            harness.check(f"{name} is refused", False, "no error")
        except VoiceSampleError as refused:
            harness.check(f"{name} is refused as no speech", "no speech" in str(refused).lower(), str(refused))


def test_too_little_speech_is_refused_with_the_seconds_that_were_found():
    track = _build_track([_silence(10.0), _build_speech(seconds=2.0), _silence(10.0)])

    try:
        voice_sample_service.pick_voice_sample(samples=track, sample_rate=RATE)
        harness.check("2 seconds of speech are refused", False, "no error")
    except VoiceSampleError as refused:
        found = re.search(r"only (\d+\.\d) seconds", str(refused))
        harness.check("the message says how many seconds were found", found is not None and 1.8 < float(found.group(1)) < 2.3,
                      str(refused))
        harness.check("the message says how many seconds are needed", "at least 3 seconds" in str(refused), str(refused))


def test_the_wanted_length_can_be_asked_for_but_never_beyond_what_the_models_take():
    track = _build_track([_silence(2.0), _build_speech(seconds=60.0)])

    shorter = voice_sample_service.pick_voice_sample(samples=track, sample_rate=RATE, target_seconds=6.0)
    longest = voice_sample_service.pick_voice_sample(samples=track, sample_rate=RATE, target_seconds=500.0)

    harness.check("6 seconds are asked for and given", abs(shorter.seconds - 6.0) < LENGTH_TOLERANCE_S, f"{shorter.seconds:.2f} s")
    harness.check("a longer wish stops at the most the models take",
                  abs(longest.seconds - voice_sample_service.MAX_SECONDS) < LENGTH_TOLERANCE_S, f"{longest.seconds:.2f} s")


def test_a_recording_file_becomes_a_one_channel_sample_file():
    stereo = np.stack([_build_track([_silence(3.0), _build_speech(seconds=20.0)])] * 2, axis=1)
    with tempfile.TemporaryDirectory() as folder:
        recording = Path(folder) / "my voice.wav"
        soundfile.write(file=recording, data=stereo, samplerate=RATE, subtype="PCM_16")

        result = voice_sample_service.make_voice_sample(recording=recording)
        wav_bytes = voice_sample_service.build_sample_wav(result=result)
        sample_file = Path(folder) / "sample.wav"
        sample_file.write_bytes(wav_bytes)
        info = soundfile.info(sample_file)

    harness.check("the file holds one channel at the recording's rate", info.channels == 1 and info.samplerate == RATE)
    harness.check("the file is 16-bit", info.subtype == "PCM_16", info.subtype)
    harness.check("the file is as long as the sample", abs(info.duration - result.seconds) < 0.01, f"{info.duration:.2f} s")


def test_a_file_that_is_not_sound_is_refused_naming_the_file():
    with tempfile.TemporaryDirectory() as folder:
        broken = Path(folder) / "notes.wav"
        broken.write_text("this is not a sound", encoding="utf-8")
        try:
            voice_sample_service.make_voice_sample(recording=broken)
            harness.check("a text file is refused", False, "no error")
        except VoiceSampleError as refused:
            harness.check("the refusal names the file", "notes.wav" in str(refused), str(refused))
        try:
            voice_sample_service.make_voice_sample(recording=Path(folder) / "missing.wav")
            harness.check("a missing file is refused", False, "no error")
        except VoiceSampleError as refused:
            harness.check("the refusal says the file is not there", "missing.wav" in str(refused) and "not there" in str(refused),
                          str(refused))


def test_the_command_saves_the_sample_as_a_voice_in_the_voices_folder():
    stereo = np.stack([_build_track([_silence(3.0), _build_speech(seconds=20.0)])] * 2, axis=1)
    saved_voices_dir = config.settings.narration.saved_voices_dir
    with tempfile.TemporaryDirectory() as folder:
        recording = Path(folder) / "my voice.wav"
        soundfile.write(file=recording, data=stereo, samplerate=RATE, subtype="PCM_16")
        config.settings.narration.saved_voices_dir = str(Path(folder) / "voices")
        try:
            args = build_parser().parse_args(["voice-from-recording", "--recording", str(recording), "--name", "owner game"])
            args.logger = logging.getLogger("test_voice_sample")
            exit_code = HANDLERS["voice-from-recording"](args)
            voice_list = saved_voice_service.list_saved_voices()
            saved_path = saved_voice_service.find_saved_voice_path(voice="clone:owner-game")
            info = soundfile.info(saved_path)
        finally:
            config.settings.narration.saved_voices_dir = saved_voices_dir

    harness.check("the command ends well", exit_code == 0, str(exit_code))
    harness.check("the voice is listed as clone:owner-game", voice_list == ["clone:owner-game"], str(voice_list))
    harness.check("the saved sound is the 10-second sample", abs(info.duration - TARGET_S) < LENGTH_TOLERANCE_S and info.channels == 1,
                  f"{info.duration:.2f} s, {info.channels} channels")


def test_the_command_for_a_recording_with_no_voice_ends_with_the_reason_and_saves_nothing():
    saved_voices_dir = config.settings.narration.saved_voices_dir
    with tempfile.TemporaryDirectory() as folder:
        recording = Path(folder) / "quiet.wav"
        soundfile.write(file=recording, data=_build_track([_silence(20.0)]), samplerate=RATE, subtype="PCM_16")
        config.settings.narration.saved_voices_dir = str(Path(folder) / "voices")
        try:
            args = build_parser().parse_args(["voice-from-recording", "--recording", str(recording), "--name", "quiet"])
            args.logger = logging.getLogger("test_voice_sample")
            exit_code = HANDLERS["voice-from-recording"](args)
            voice_list = saved_voice_service.list_saved_voices()
        finally:
            config.settings.narration.saved_voices_dir = saved_voices_dir

    harness.check("the command ends with a failure code", exit_code == 1, str(exit_code))
    harness.check("no voice was saved", voice_list == [], str(voice_list))


def test_the_command_is_in_the_parser_and_the_dispatch_table():
    harness.check("the dispatch table has the command",
                  HANDLERS.get("voice-from-recording") is voice_sample_command.cmd_voice_from_recording)
    harness.check("the parser takes the command", isinstance(build_parser(), argparse.ArgumentParser)
                  and build_parser().parse_args(["voice-from-recording", "--recording", "a.wav", "--name", "x"]).command
                  == "voice-from-recording")
