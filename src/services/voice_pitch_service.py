"""Find the spoken lines that sound as if the narrator suddenly feels something: a line spoken far above the pitch the narrator
has in the rest of the video. It reads the recordings themselves, so it needs no model."""

from __future__ import annotations

import statistics
from pathlib import Path

import numpy as np
import soundfile

from models import live_plan

FRAME_SECONDS = 0.04                                         # long enough for two swings of a low voice
STEP_SECONDS = 0.02
LOWEST_PITCH_HZ = 70.0                                       # a low man's voice
HIGHEST_PITCH_HZ = 500.0                                     # an excited woman's voice
MIN_FRAME_LEVEL_SHARE = 0.15                                 # a frame quieter than this share of the line's loudest one is a pause
MIN_LIKENESS = 0.5                                           # how alike a frame and itself one swing later must be to be a sung-like sound, not a hiss
FIRST_SWING_SHARE = 0.9                                      # the shortest swing this close to the best one wins, else a swing counted twice halves the pitch
MIN_VOICED_FRAMES = 5
MIN_LINES_TO_COMPARE = 5                                     # fewer lines have no usual pitch
SUDDEN_FEELING_RATIO = 1.18                                  # this far above the usual pitch a line is heard as acted: in two Shorts of one narrator the acted lines stood at 1.21 to 1.44, the plain ones up to 1.15


def _measure_frame_pitch(frame: np.ndarray,
                         sample_rate: int) -> float | None:
    """Give me the pitch of one short piece of sound in Hz, or None when it holds no voiced sound."""

    centred = frame - frame.mean()
    likeness = np.correlate(centred, centred, mode="full")[len(centred) - 1:]
    if likeness[0] <= 0:
        return None
    shortest, longest = int(sample_rate / HIGHEST_PITCH_HZ), min(int(sample_rate / LOWEST_PITCH_HZ), len(centred) - 1)
    overlap = np.arange(len(centred), len(centred) - longest - 1, -1) / len(centred)    # fewer samples overlap at a longer swing
    share = likeness[:longest + 1] / likeness[0] / overlap
    best = share[shortest:].max()
    if best < MIN_LIKENESS:
        return None
    for swing in range(shortest, longest):
        if share[swing] >= FIRST_SWING_SHARE * best and share[swing] >= share[swing - 1] and share[swing] >= share[swing + 1]:
            return sample_rate / swing

    return None


def measure_line_pitch(audio_path: Path) -> float | None:
    """Give me the usual pitch of one recorded line in Hz, or None when it holds too little voice to say."""

    samples, sample_rate = soundfile.read(audio_path)
    samples = samples if samples.ndim == 1 else samples.mean(axis=1)
    size, step = int(FRAME_SECONDS * sample_rate), int(STEP_SECONDS * sample_rate)
    frame_list = [samples[start:start + size] for start in range(0, len(samples) - size, step)]
    if not frame_list:
        return None
    level_list = [float(np.sqrt((frame ** 2).mean())) for frame in frame_list]
    quietest = MIN_FRAME_LEVEL_SHARE * max(level_list)
    pitch_list = [_measure_frame_pitch(frame=frame, sample_rate=sample_rate)
                  for frame, level in zip(frame_list, level_list) if level > quietest]
    pitch_list = [pitch for pitch in pitch_list if pitch is not None]

    return statistics.median(pitch_list) if len(pitch_list) >= MIN_VOICED_FRAMES else None


def find_feeling_lines(timing: dict,
                       output_root: Path) -> list[str]:
    """Give me one console line for each of the narrator's lines spoken far above their usual pitch, which a listener hears as a
    sudden feeling. It is a note, never a refusal: listen to the line, and word it anew when the voice acts it."""

    pitch_list = []
    for scene in timing["scenes"]:
        for animation in scene["animations"]:
            if animation.get("speaker", live_plan.NARRATOR) != live_plan.NARRATOR or not animation.get("audio") or not animation["text"].strip():
                continue
            pitch = measure_line_pitch(audio_path=output_root / animation["audio"])
            if pitch is not None:
                pitch_list.append((scene["slug"], animation, pitch))
    if len(pitch_list) < MIN_LINES_TO_COMPARE:
        return []
    usual_pitch = statistics.median(pitch for _, _, pitch in pitch_list)

    return [f"  {slug} animation {animation['index']}: sounds acted, spoken at {pitch:.0f} Hz where this narrator's usual pitch is "
            f"{usual_pitch:.0f}: listen to it, and word it anew when a feeling is heard ({animation['text']!r})"
            for slug, animation, pitch in pitch_list if pitch > SUDDEN_FEELING_RATIO * usual_pitch]
