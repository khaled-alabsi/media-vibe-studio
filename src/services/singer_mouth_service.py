"""Close the singer's mouth wherever the song's voice is silent: the owner saw "when there is no singing, the lips are moving
anyway", since a talking-face model keeps moving the lips over a quiet stretch.

`find_silent_span_list` finds the voice's silent stretches (quieter than 30 dB under its peak for at least 0.6 s). The
voice split from a song can hold sound where no words are sung (echo, an instrument leaking in): the owner saw her mouth
move there, "it's bad when the character should not sings because there is no lyrics". So when the song's score is
given, every stretch of 1.5 s or more where its singing voice rests is closed too (`song_score_service`); a score can
run up to 2 s off the song, so each end of a rest is moved, at most 2.5 s, to where the voice really stops or starts,
and a sung line that runs on into a rest moves its start to the line's end however far (`find_closed_span_list`). `close_mouths`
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

__all__ = ["BLEND_SECONDS", "calculate_listening_share", "close_mouths", "find_closed_span_list", "find_silent_span_list"]

SILENCE_DB_UNDER_PEAK = 30                                    # quieter than this under the voice's loudest moment counts as silent: at 40, faint echoes 35 to 39 dB under it between sung lines (Burn It Down 72.95 and 139.4 s, Golden Hour 48.5 and 117.7 s) kept her mouth singing; at 34, echoes 31 to 33 dB under it (Golden Hour 57.5 to 58.7 s) still did; sung lines stay above 24 dB under it
SILENT_SECONDS_MIN = 0.6                                      # a shorter gap is a breath inside a line: the mouth may move through it
SCORE_REST_SECONDS_MIN = 1.5                                  # a shorter rest in the score is a breath, and the score's timing may differ from the song's by a little
SCORE_FIT_SECONDS = 2.5                                       # a score's rest can run this far off the song: each end is fitted to the voice within it
SUNG_SECONDS_MIN = 0.3                                        # the voice loud this long is singing, never a click or a breath's edge
SUNG_LINE_SECONDS_MIN = 1.0                                   # a sung line that runs on past a rest's start has sung this long; a shorter lone sound there is an echo or an ad-lib the score leaves out
BLEND_SECONDS = 0.2                                           # the listening face fades in and out over this long
JOIN_GAP_SECONDS = 2 * BLEND_SECONDS                          # two closed stretches nearer than this join: a gap that short only flickers her mouth open
STEP_SECONDS = 0.05                                           # the voice's loudness is read every 50 ms
ALIGN_STEP = 4                                                # her head's place in the two clips is compared on a quarter-size copy
CHANNELS = 3                                                  # the frames go through FFmpeg as RGB
CRF = "16"


def _find_quiet_array(voice_path: Path) -> np.ndarray:
    """Give me, for every 50 ms of the voice, whether it is 30 dB or more under the voice's loudest moment."""

    voice_array, sample_rate = soundfile.read(voice_path, always_2d=True)
    mono_array = voice_array.mean(axis=1)
    step_samples = int(sample_rate * STEP_SECONDS)
    loudness_list = [np.sqrt((mono_array[start:start + step_samples] ** 2).mean())
                     for start in range(0, len(mono_array) - step_samples, step_samples)]
    level_array = 20 * np.log10(np.array(loudness_list) + 1e-9)

    return level_array < level_array.max() - SILENCE_DB_UNDER_PEAK


def _fit_rest_to_voice(start: float,
                       end: float,
                       is_quiet_array: np.ndarray) -> tuple[float, float]:
    """Give me a score's rest with each end moved, at most 2.5 s, to where the voice really stops or starts singing; an
    end with no such place near it stays where the score put it."""

    step_count = len(is_quiet_array)
    start_step = min(int(round(start / STEP_SECONDS)), step_count)
    end_step = min(int(round(end / STEP_SECONDS)), step_count)
    reach_steps = int(round(SCORE_FIT_SECONDS / STEP_SECONDS))
    sung_steps = int(round(SUNG_SECONDS_MIN / STEP_SECONDS))
    line_steps = int(round(SUNG_LINE_SECONDS_MIN / STEP_SECONDS))

    # 1. the voice's sung stretches in and near the rest, each at least 0.3 s, so a breath is not taken for an end; the
    #    reading starts 2.5 s before the rest, so a stretch that runs into it is measured from where it really began
    run_list = []
    run_start = None
    last_step = min(step_count, end_step + sung_steps)
    for step in range(max(0, start_step - reach_steps), last_step + 1):
        is_sung = step < last_step and not is_quiet_array[step]
        if is_sung and run_start is None:
            run_start = step
        if not is_sung and run_start is not None:
            if step - run_start >= sung_steps:
                run_list.append((run_start, step))
            run_start = None

    # 1b. stretches parted by a gap shorter than 0.6 s are one line with a breath in it: a line sung 10 s into a rest was
    #     taken only up to its first breath
    breath_steps = int(round(SILENT_SECONDS_MIN / STEP_SECONDS))
    line_list: list[tuple[int, int]] = []
    for run in run_list:
        if line_list and run[0] - line_list[-1][1] < breath_steps:
            line_list[-1] = (line_list[-1][0], run[1])
        else:
            line_list.append(run)
    run_list = line_list

    # 2. one sound over the whole rest is no singing the score knows of (an echo, an instrument leaking in): keep the rest
    if any(run[0] <= start_step and run[1] >= end_step for run in run_list):
        return start_step * STEP_SECONDS, end_step * STEP_SECONDS

    # 3. a sung line that goes on past the score's start: the rest starts where that stretch ends, however far, since a
    #    song's voice sang 10 s past a rest the score began; a lone sound shorter than 1 s there (an echo, an ad-lib after
    #    the line ended) keeps the score's start
    early_list = [run for run in run_list
                  if run[0] <= start_step < run[1] < end_step and run[1] - run[0] >= line_steps]
    if early_list:
        start_step = early_list[-1][1]

    # 4. singing that starts before the score's end: the rest ends where the first such stretch starts, within the reach
    late_list = [run for run in run_list if start_step < run[0] < end_step and run[1] > end_step - reach_steps]
    if late_list:
        end_step = late_list[0][0]

    return start_step * STEP_SECONDS, end_step * STEP_SECONDS


def find_silent_span_list(voice_path: Path) -> list[tuple[float, float]]:
    """Give me the voice's silent stretches as `(start, end)` seconds: each at least 0.6 s of 30 dB under the voice's peak."""

    is_quiet_array = _find_quiet_array(voice_path=voice_path)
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
    """Give me the stretches sorted, with every two that overlap or lie under 0.4 s apart joined into one."""

    joined_list: list[tuple[float, float]] = []
    for start, end in sorted(span_list):
        if joined_list and start < joined_list[-1][1] + JOIN_GAP_SECONDS:
            joined_list[-1] = (joined_list[-1][0], max(joined_list[-1][1], end))
        else:
            joined_list.append((start, end))

    return joined_list


def find_closed_span_list(voice_path: Path,
                          score_path: Path | None = None) -> list[tuple[float, float]]:
    """Give me every stretch where her mouth is closed: the voice's silences, and with `score_path` every rest of the
    score's singing voice of 1.5 s or more, its ends fitted to where the voice really stops and starts."""

    span_list = find_silent_span_list(voice_path=voice_path)
    if score_path is None:
        return span_list
    is_quiet_array = _find_quiet_array(voice_path=voice_path)
    rest_span_list = song_score_service.find_vocal_rest_span_list(score_path=score_path)
    fitted_list = [_fit_rest_to_voice(start=start, end=end, is_quiet_array=is_quiet_array)
                   for start, end in rest_span_list if end - start >= SCORE_REST_SECONDS_MIN]
    long_rest_list = [(start, end) for start, end in fitted_list if end - start >= SILENT_SECONDS_MIN]

    return _join_span_list(span_list=[*span_list, *long_rest_list])


def calculate_listening_share(second: float,
                              span_list: list[tuple[float, float]]) -> float:
    """Give me how much of the listening face shows at `second`: 1 inside a silent stretch, ramping from 0 over the blend at
    each edge, 0 elsewhere."""

    share = 0.0
    for start, end in span_list:
        share = max(share, min(1.0, (second - start) / BLEND_SECONDS + 1, (end - second) / BLEND_SECONDS + 1))

    return max(0.0, min(1.0, share))


def _find_face_offset(singing_frame: np.ndarray,
                      listening_frame: np.ndarray) -> tuple[int, int]:
    """Give me how many pixels `(down, right)` the listening frame must move so her head lies where the singing frame has
    it, read by phase correlation on a quarter-size grey copy of both."""

    singing_grey = singing_frame[::ALIGN_STEP, ::ALIGN_STEP].mean(axis=2)
    listening_grey = listening_frame[::ALIGN_STEP, ::ALIGN_STEP].mean(axis=2)
    cross_power = np.fft.fft2(singing_grey) * np.conj(np.fft.fft2(listening_grey))
    correlation = np.fft.ifft2(cross_power / (np.abs(cross_power) + 1e-9)).real
    peak_row, peak_column = np.unravel_index(np.argmax(correlation), correlation.shape)
    row_count, column_count = correlation.shape
    down = peak_row - row_count if peak_row > row_count // 2 else peak_row             # a peak past the middle is a move up
    right = peak_column - column_count if peak_column > column_count // 2 else peak_column

    return int(down * ALIGN_STEP), int(right * ALIGN_STEP)


def _shift_frame(frame: np.ndarray,
                 down: int,
                 right: int) -> np.ndarray:
    """Give me the frame moved `down` and `right` pixels, the edge it leaves filled with its own edge pixels."""

    height, width = frame.shape[:2]
    pad_down, pad_right = abs(down), abs(right)
    padded = np.pad(frame, ((pad_down, pad_down), (pad_right, pad_right), (0, 0)), mode="edge")
    top = pad_down - down
    left = pad_right - right

    return padded[top:top + height, left:left + width]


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
    span_list = find_closed_span_list(voice_path=voice_path, score_path=score_path)
    facts = media_probe_service.probe_media(path=singing_path)
    if not facts["ok"] or "video" not in facts:
        raise VideoNotMadeError(f"the singing clip {singing_path} cannot be read: {facts.get('error', 'it holds no picture')}")
    width, height, frame_rate = facts["video"]["width"], facts["video"]["height"], facts["video"]["fps"]

    # 2. the listening clip, looped forward then backward, so its loop has no jump where it turns
    listening_list = list(_read_frames(video_path=listening_path, width=width, height=height))
    if not listening_list:
        raise VideoNotMadeError(f"the listening clip {listening_path} holds no frame")
    loop_list = [*listening_list, *listening_list[::-1]]

    # 3. each frame is the singing face blended with the listening face by its share: (1 - share) * singing + share * listening;
    #    inside a blend both faces slide onto one place, so two heads at different places never show at once
    output_path.parent.mkdir(parents=True, exist_ok=True)
    writer = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{width}x{height}",
                               "-r", str(frame_rate), "-i", "-", "-c:v", "libx264", "-crf", CRF, "-pix_fmt", "yuv420p",
                               str(output_path)], stdin=subprocess.PIPE)
    frame_count = 0
    for frame_number, singing_frame in enumerate(_read_frames(video_path=singing_path, width=width, height=height)):
        share = calculate_listening_share(second=frame_number / frame_rate, span_list=span_list)
        listening_frame = loop_list[frame_number % len(loop_list)]
        if 0 < share < 1:
            down, right = _find_face_offset(singing_frame=singing_frame, listening_frame=listening_frame)
            singing_frame = _shift_frame(frame=singing_frame, down=round(-share * down), right=round(-share * right))
            listening_frame = _shift_frame(frame=listening_frame,
                                           down=round((1 - share) * down),
                                           right=round((1 - share) * right))
        mixed_frame = singing_frame * (1 - share) + listening_frame * share
        writer.stdin.write(mixed_frame.astype(np.uint8).tobytes())
        frame_count += 1
    writer.stdin.close()
    writer.wait()
    if writer.returncode != 0 or frame_count == 0:
        raise VideoNotMadeError(f"FFmpeg wrote no clip of {frame_count} frames to {output_path}")

    return {"frames": frame_count, "silent_spans": len(span_list),
            "silent_seconds": round(sum(end - start for start, end in span_list), 1)}
