"""Measures how loud each spoken animation of a scene is, so a `hosts` page opens the speaking host's mouth with the real
voice, and a page of the sound-picture look moves its columns with it. Measured once when the scene is compiled and written into the timeline, so every seek of the page reads the
same numbers."""

from __future__ import annotations

import wave
from pathlib import Path

import numpy as np

LOUDNESS_RATE = 30            # loudness samples a second: one per video frame at 30 fps
LOUDEST_PERCENTILE = 95       # the animation's "loudest" is this percentile of its windows, so one click does not set it
QUIET_SHARE = 0.12            # a window this quiet beside the loudest reads as a closed mouth
SAMPLE_SCALE = {1: 128.0, 2: 32768.0, 4: 2147483648.0}   # bytes per sample -> the largest value a sample holds


def _read_samples(audio_path: Path) -> tuple[np.ndarray, int]:
    with wave.open(str(audio_path), "rb") as audio:
        channel_count = audio.getnchannels()
        sample_width = audio.getsampwidth()
        frame_rate = audio.getframerate()
        raw = audio.readframes(audio.getnframes())
    if sample_width == 1:
        samples = np.frombuffer(buffer=raw, dtype=np.uint8).astype(np.float64) - 128.0   # 8-bit WAV is unsigned
    else:
        sample_type = {2: np.int16, 4: np.int32}[sample_width]
        samples = np.frombuffer(buffer=raw, dtype=sample_type).astype(np.float64)
    samples = samples.reshape(-1, channel_count).mean(axis=1) / SAMPLE_SCALE[sample_width]

    return samples, frame_rate


def measure_loudness(audio_path: Path,
                     rate: int = LOUDNESS_RATE) -> list[float]:
    """Give me how loud the voice in `audio_path` is, `rate` times a second, from 0 (silent) to 1 (its loud speech)."""

    samples, frame_rate = _read_samples(audio_path=audio_path)
    window = max(1, frame_rate // rate)
    window_count = max(1, int(np.ceil(len(samples) / window)))
    padded = np.zeros(window_count * window)
    padded[:len(samples)] = samples
    rms_array = np.sqrt((padded.reshape(window_count, window) ** 2).mean(axis=1))      # loudness_w = sqrt(mean(s^2))
    loudest = float(np.percentile(a=rms_array, q=LOUDEST_PERCENTILE))
    if loudest <= 0:
        return [0.0] * window_count
    share_array = rms_array / loudest                                                  # 1 at the animation's loud speech
    above_quiet_array = (share_array - QUIET_SHARE) / (1 - QUIET_SHARE)
    opening_array = np.clip(above_quiet_array, a_min=0.0, a_max=1.0)

    return [round(float(value), ndigits=3) for value in opening_array]


def build_voice_list(scene: dict,
                     host_id_list: list[str] | None,
                     run_dir: Path | None) -> list[dict]:
    """Give me, for every animation a host of the scene speaks (every animation when `host_id_list` is None), who speaks, when the
    animation starts, and its loudness samples; the samples are empty when the animation has no audio file yet (a test, or a run with
    no voice), and the page then moves on a steady beat instead."""

    voice_list = []
    for animation in scene["animations"]:
        speaker = animation.get("speaker")
        if host_id_list is not None and speaker not in host_id_list:
            continue
        audio_path = run_dir / animation["audio"] if run_dir is not None and animation.get("audio") else None
        value_list = measure_loudness(audio_path=audio_path) if audio_path is not None and audio_path.is_file() else []
        voice_list.append({"animation": animation["index"], "who": speaker, "start": animation["start"], "end": animation["end"],
                           "rate": LOUDNESS_RATE, "values": value_list})

    return voice_list
