"""A line the narrator speaks far above their usual pitch is named after the voice is made, since a listener hears it as a sudden
feeling in a plain reading."""

import tempfile
from pathlib import Path

import numpy as np
import soundfile

from support import harness

from services import voice_pitch_service

RATE = 24000
USUAL_PITCH_HZ = 210.0


def _write_line(folder: Path,
                name: str,
                pitch: float) -> str:
    """Write one second of a voice-like sound of this pitch (its first six overtones) and give me its file name."""

    time_array = np.arange(RATE) / RATE
    samples = sum(np.sin(2 * np.pi * pitch * overtone * time_array) / overtone for overtone in range(1, 7))
    soundfile.write(folder / name, 0.2 * samples, RATE)

    return name


def _make_timing(folder: Path,
                 pitch_list: list[float],
                 speaker: str = "narrator") -> dict:
    """A timing of one scene with one recorded line for each pitch; `speaker` says the last one."""

    animation_list = [{"index": number, "speaker": "narrator", "text": f"Line {number}.",
                       "audio": _write_line(folder=folder, name=f"line-{number}.wav", pitch=pitch)}
                      for number, pitch in enumerate(pitch_list, start=1)]
    animation_list[-1]["speaker"] = speaker

    return {"scenes": [{"slug": "s01-story", "animations": animation_list}]}


def test_the_pitch_of_a_line_is_measured():
    folder = Path(tempfile.mkdtemp())
    for pitch in (110.0, 210.0, 320.0):
        measured = voice_pitch_service.measure_line_pitch(folder / _write_line(folder=folder, name="line.wav", pitch=pitch))
        harness.check(f"a voice at {pitch:.0f} Hz is measured within 3 percent", measured is not None and abs(measured - pitch) < 0.03 * pitch,
                      str(measured))
    soundfile.write(folder / "silence.wav", np.zeros(RATE), RATE)
    harness.check("a silent line has no pitch", voice_pitch_service.measure_line_pitch(folder / "silence.wav") is None)


def test_a_line_with_a_sudden_feeling_is_named_defect():
    # Defect: a narrator with no moods said "Damn it! It's not fair!" at 1.21 times her usual pitch and "She was." at 1.44 times; the
    # owner heard a sudden feeling, and no check of the voice had named the lines.
    # Fix: after the voice is made, each line far above the narrator's usual pitch is named in the log.
    folder = Path(tempfile.mkdtemp())
    plain_list = [USUAL_PITCH_HZ, 0.93 * USUAL_PITCH_HZ, 1.15 * USUAL_PITCH_HZ, USUAL_PITCH_HZ, 1.02 * USUAL_PITCH_HZ]
    note_list = voice_pitch_service.find_feeling_lines(timing=_make_timing(folder=folder, pitch_list=[*plain_list, 1.3 * USUAL_PITCH_HZ]),
                                                       output_root=folder)
    harness.check("only the high line is named, with its scene, its number and its words",
                  len(note_list) == 1 and "s01-story animation 6" in note_list[0] and "Line 6." in note_list[0], str(note_list))
    harness.check("a plain reading has no note",
                  voice_pitch_service.find_feeling_lines(timing=_make_timing(folder=folder, pitch_list=plain_list), output_root=folder) == [])


def test_another_speaker_is_not_held_to_the_narrators_pitch():
    folder = Path(tempfile.mkdtemp())
    timing = _make_timing(folder=folder, pitch_list=[USUAL_PITCH_HZ] * 5 + [1.6 * USUAL_PITCH_HZ], speaker="girl")
    harness.check("a character's higher voice is no feeling of the narrator",
                  voice_pitch_service.find_feeling_lines(timing=timing, output_root=folder) == [])
