"""Close the singer's mouth wherever the song's voice is silent: the owner saw "when there is no singing, the lips are moving
anyway", since a talking-face model keeps moving the lips over a quiet stretch.

`find_silent_span_list` finds the voice's silent stretches (quieter than 40 dB under its peak for at least 0.6 s). The
voice split from a song can hold sound where no words are sung (echo, an instrument leaking in): the owner saw her mouth
move there, "it's bad when the character should not sings because there is no lyrics". So when the song's score is
given, every stretch of 1.5 s or more where its singing voice rests is closed too (`song_score_service`). `close_mouths`
lays over each stretch a listening clip of the same face (its mouth closed), played forward and then backward in
a loop and blended in and out over 0.2 s, into a new singing clip. The clips are read and written frame by frame through
FFmpeg, so a three-minute clip never sits in memory whole."""

from __future__ import annotations

import subprocess
from pathlib import Path

import numpy as np
import soundfile

from models.video_generation_errors import VideoNotMadeError
from services import media_probe_service
from services import song_score_service

__all__ = ["BLEND_SECONDS", "calculate_listening_share", "close_mouths", "find_silent_span_list"]

SILENCE_DB_UNDER_PEAK = 40                                    # quieter than this under the voice's loudest moment counts as silent
SILENT_SECONDS_MIN = 0.6                                      # a shorter gap is a breath inside a line: the mouth may move through it
SCORE_REST_SECONDS_MIN = 1.5                                  # a shorter rest in the score is a breath, and the score's timing may differ from the song's by a little
BLEND_SECONDS = 0.2                                           # the listening face fades in and out over this long
STEP_SECONDS = 0.05                                           # the voice's loudness is read every 50 ms
CHANNELS = 3                                                  # the frames go through FFmpeg as RGB
CRF = "16"


def find_silent_span_list(voice_path: Path) -> list[tuple[float, float]]:
    """Give me the voice's silent stretches as `(start, end)` seconds: each at least 0.6 s of 40 dB under the voice's peak."""

    voice_array, sample_rate = soundfile.read(voice_path, always_2d=True)
    mono_array = voice_array.mean(axis=1)
    step_samples = int(sample_rate * STEP_SECONDS)
    loudness_list = [np.sqrt((mono_array[start:start + step_samples] ** 2).mean())
                     for start in range(0, len(mono_array) - step_samples, step_samples)]
    level_array = 20 * np.log10(np.array(loudness_list) + 1e-9)
    is_quiet_array = level_array < level_array.max() - SILENCE_DB_UNDER_PEAK
    span_list = []
    start_step = None
    for step, is_quiet in enumerate([*is_quiet_array, False]):
        if is_quiet and start_step is None:
            start_step = step
        if not is_quiet and start_step is not None:
            if (step - start_step) * STEP_SECONDS >= SILENT_SECONDS_MIN:
                span_list.append((start_step * STEP_SECONDS, step * STEP_SECONDS))
            start_step = None

    return span_list


def _join_span_list(span_list: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """Give me the stretches sorted, with every two that overlap or touch joined into one."""

    joined_list: list[tuple[float, float]] = []
    for start, end in sorted(span_list):
        if joined_list and start <= joined_list[-1][1]:
            joined_list[-1] = (joined_list[-1][0], max(joined_list[-1][1], end))
        else:
            joined_list.append((start, end))

    return joined_list


def calculate_listening_share(second: float,
                              span_list: list[tuple[float, float]]) -> float:
    """Give me how much of the listening face shows at `second`: 1 inside a silent stretch, ramping from 0 over the blend at
    each edge, 0 elsewhere."""

    share = 0.0
    for start, end in span_list:
        share = max(share, min(1.0, (second - start) / BLEND_SECONDS + 1, (end - second) / BLEND_SECONDS + 1))

    return max(0.0, min(1.0, share))


def _read_frames(video_path: Path,
                 width: int,
                 height: int):
    """Give me each frame of the clip as an array of `height` x `width` x 3, read from FFmpeg as it plays."""

    reader = subprocess.Popen(["ffmpeg", "-v", "error", "-i", str(video_path), "-vf", f"scale={width}:{height}",
                               "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    frame_bytes = width * height * CHANNELS
    while True:
        content = reader.stdout.read(frame_bytes)
        if len(content) < frame_bytes:
            break
        yield np.frombuffer(content, dtype=np.uint8).reshape(height, width, CHANNELS)
    reader.stdout.close()
    reader.wait()


def close_mouths(singing_path: Path,
                 listening_path: Path,
                 voice_path: Path,
                 output_path: Path,
                 score_path: Path | None = None) -> dict:
    """Write into `output_path` the singing clip with the listening face over every silent stretch of the voice, and over
    every rest of 1.5 s or more in the song's score when `score_path` is given, and give me `{"frames", "silent_spans",
    "silent_seconds"}`; VideoNotMadeError when a clip cannot be read."""

    # 1. the silent stretches (the voice's own, and the score's rests) and both clips' size and rate
    span_list = find_silent_span_list(voice_path=voice_path)
    if score_path is not None:
        rest_span_list = song_score_service.find_vocal_rest_span_list(score_path=score_path)
        long_rest_list = [(start, end) for start, end in rest_span_list if end - start >= SCORE_REST_SECONDS_MIN]
        span_list = _join_span_list(span_list=[*span_list, *long_rest_list])
    facts = media_probe_service.probe_media(path=singing_path)
    if not facts["ok"] or "video" not in facts:
        raise VideoNotMadeError(f"the singing clip {singing_path} cannot be read: {facts.get('error', 'it holds no picture')}")
    width, height, frame_rate = facts["video"]["width"], facts["video"]["height"], facts["video"]["fps"]

    # 2. the listening clip, looped forward then backward, so its loop has no jump where it turns
    listening_list = list(_read_frames(video_path=listening_path, width=width, height=height))
    if not listening_list:
        raise VideoNotMadeError(f"the listening clip {listening_path} holds no frame")
    loop_list = [*listening_list, *listening_list[::-1]]

    # 3. each frame is the singing face blended with the listening face by its share: (1 - share) * singing + share * listening
    output_path.parent.mkdir(parents=True, exist_ok=True)
    writer = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{width}x{height}",
                               "-r", str(frame_rate), "-i", "-", "-c:v", "libx264", "-crf", CRF, "-pix_fmt", "yuv420p",
                               str(output_path)], stdin=subprocess.PIPE)
    frame_count = 0
    for frame_number, singing_frame in enumerate(_read_frames(video_path=singing_path, width=width, height=height)):
        share = calculate_listening_share(second=frame_number / frame_rate, span_list=span_list)
        listening_frame = loop_list[frame_number % len(loop_list)]
        mixed_frame = singing_frame * (1 - share) + listening_frame * share
        writer.stdin.write(mixed_frame.astype(np.uint8).tobytes())
        frame_count += 1
    writer.stdin.close()
    writer.wait()
    if writer.returncode != 0 or frame_count == 0:
        raise VideoNotMadeError(f"FFmpeg wrote no clip of {frame_count} frames to {output_path}")

    return {"frames": frame_count, "silent_spans": len(span_list),
            "silent_seconds": round(sum(end - start for start, end in span_list), 1)}
