"""Close the singer's mouth wherever the song's voice is silent: the owner saw "when there is no singing, the lips are moving
anyway", since a talking-face model keeps moving the lips over a quiet stretch.

`find_silent_span_list` finds the voice's silent stretches (quieter than 30 dB under its peak for at least 0.6 s). The
voice split from a song can hold sound where no words are sung (echo, an instrument leaking in): the owner saw her mouth
move there, "it's bad when the character should not sings because there is no lyrics". So when the song's score is
given, every stretch of 1.5 s or more where its singing voice rests is closed too (`song_score_service`). A score can
run far off its song (14.6 s in one), so the whole score is first moved to where its melody lies on the sung one
(`find_score_shift`); then each end of a rest is moved, at most 2.5 s, to where the voice really stops or starts,
and a sung line that runs on into a rest moves its start to the line's end however far (`find_closed_span_list`). `close_mouths`
lays over each stretch a listening clip of the same face (its mouth closed), played forward and then backward in
a loop, into a new singing clip: her head slides to the other face's place and changes face half way, never both at once. The clips are read and written frame by frame through
FFmpeg, so a three-minute clip never sits in memory whole."""

from __future__ import annotations

import subprocess
from pathlib import Path

import numpy as np
import soundfile

from models.video_generation_errors import VideoNotMadeError
from services import media_probe_service
from services import song_score_service

__all__ = ["BLEND_SECONDS", "calculate_listening_share", "close_mouths", "find_closed_span_list",
           "find_score_shift", "find_silent_span_list"]

SILENCE_DB_UNDER_PEAK = 30                                    # quieter than this under the voice's loudest moment counts as silent: at 40, faint echoes 35 to 39 dB under it between sung lines (Burn It Down 72.95 and 139.4 s, Golden Hour 48.5 and 117.7 s) kept her mouth singing; at 34, echoes 31 to 33 dB under it (Golden Hour 57.5 to 58.7 s) still did; sung lines stay above 24 dB under it
SILENT_SECONDS_MIN = 0.6                                      # a shorter gap is a breath inside a line: the mouth may move through it
SCORE_REST_SECONDS_MIN = 1.5                                  # a shorter rest in the score is a breath, and the score's timing may differ from the song's by a little
SCORE_FIT_SECONDS = 2.5                                       # a score's rest can run this far off the song: each end is fitted to the voice within it
SUNG_SECONDS_MIN = 0.3                                        # the voice loud this long is singing, never a click or a breath's edge
SUNG_LINE_SECONDS_MIN = 1.0                                   # a sung line that runs on past a rest's start has sung this long; a shorter lone sound there is an echo or an ad-lib the score leaves out
BLEND_SECONDS = 0.2                                           # her head slides from the singing face's place to the listening one's over this long, and changes face half way
JOIN_GAP_SECONDS = 2 * BLEND_SECONDS                          # two closed stretches nearer than this join: a gap that short only flickers her mouth open
STEP_SECONDS = 0.05                                           # the voice's loudness is read every 50 ms
ALIGN_STEP = 4                                                # her head's place in the two clips is compared on a quarter-size copy
MATCHED_FIT_SECONDS = 1.0                                     # the same for a score that was first moved onto the sung melody
ECHO_DB_UNDER_PEAK = 20                                       # there, a sound this far under the peak after a line's last note is its echo: Burn It Down's line ended at 88.8 s and its echo, 22 to 27 dB under, kept her mouth open to 92.4 s
SCORE_SHIFT_SECONDS_MAX = 20.0                               # a song can start its singing this far from where its score has it: Burn It Down sang 14.6 s before its score
SCORE_MATCH_MIN = 0.3                                         # how well the shifted notes must lie on the sung ones (1 is every note): the right shift gave 0.55 to 0.61 in three songs
SCORE_MATCH_LEAD = 1.5                                        # and how much better than every other shift: the right one was 2 to 5 times the next
PITCH_STEP_SECONDS = 0.1                                      # the voice's pitch is read every 0.1 s
PITCH_WINDOW_SECONDS = 0.186                                  # over this long, enough to tell two neighbouring notes apart
SUNG_HERTZ_RANGE = (160.0, 1200.0)                            # a sung note and its first overtones
CHANNELS = 3                                 # the frames go through FFmpeg as RGB
CRF = "16"


def _find_quiet_array(voice_path: Path,
                      decibels_under_peak: float = SILENCE_DB_UNDER_PEAK) -> np.ndarray:
    """Give me, for every 50 ms of the voice, whether it is `decibels_under_peak` or more under the voice's loudest moment."""

    voice_array, sample_rate = soundfile.read(voice_path, always_2d=True)
    mono_array = voice_array.mean(axis=1)
    step_samples = int(sample_rate * STEP_SECONDS)
    loudness_list = [np.sqrt((mono_array[start:start + step_samples] ** 2).mean())
                     for start in range(0, len(mono_array) - step_samples, step_samples)]
    level_array = 20 * np.log10(np.array(loudness_list) + 1e-9)

    return level_array < level_array.max() - decibels_under_peak


def _measure_pitch_array(voice_path: Path) -> np.ndarray:
    """Give me, for every 0.1 s of the voice, how strongly each of the 12 pitch classes sounds (C first), each step's
    strongest at 1, a step fainter than an eighth of the loudest one shrunk toward 0."""

    voice_array, sample_rate = soundfile.read(voice_path, always_2d=True)
    mono_array = voice_array.mean(axis=1)
    window_samples = int(sample_rate * PITCH_WINDOW_SECONDS)
    step_samples = int(sample_rate * PITCH_STEP_SECONDS)
    frequency_array = np.fft.rfftfreq(window_samples, d=1.0 / sample_rate)
    is_sung_array = (frequency_array > SUNG_HERTZ_RANGE[0]) & (frequency_array < SUNG_HERTZ_RANGE[1])
    class_array = np.round(12 * np.log2(frequency_array[is_sung_array] / 440.0) + 9).astype(int) % 12      # A is class 9
    window_array = np.hanning(window_samples)
    padded_array = np.pad(mono_array, (window_samples // 2, window_samples))
    pitch_array = np.zeros((len(mono_array) // step_samples, 12))
    for step in range(len(pitch_array)):
        start = step * step_samples
        strength_array = np.abs(np.fft.rfft(padded_array[start:start + window_samples] * window_array))[is_sung_array]
        pitch_array[step] = np.bincount(class_array, weights=strength_array, minlength=12)
    strongest_array = pitch_array.max(axis=1, keepdims=True)
    loud_array = np.minimum(1.0, 8.0 * strongest_array / (strongest_array.max() + 1e-9))

    return pitch_array / (strongest_array + 1e-9) * loud_array


def find_score_shift(voice_path: Path,
                     score_path: Path) -> float | None:
    """Give me how many seconds the score's notes must move (minus: earlier) to lie on the notes the voice really sings, or
    None when no one shift fits clearly better than every other."""

    note_list = song_score_service.find_vocal_note_list(score_path=score_path)
    if not note_list:
        return None
    pitch_array = _measure_pitch_array(voice_path=voice_path)
    pitch_array = pitch_array - pitch_array.mean(axis=0)                    # a pitch that sounds all song long says nothing
    sum_array = np.vstack([np.zeros(12), np.cumsum(pitch_array, axis=0)])   # so a note's sum is one subtraction
    step_count = len(pitch_array)
    note_steps = sum(end - start for start, end, _ in note_list) / PITCH_STEP_SECONDS
    reach_steps = int(round(SCORE_SHIFT_SECONDS_MAX / PITCH_STEP_SECONDS))
    match_list = []
    for shift in range(-reach_steps, reach_steps + 1):
        total = 0.0
        for start, end, pitch_class in note_list:
            first = min(step_count, max(0, int(round(start / PITCH_STEP_SECONDS)) + shift))
            last = min(step_count, max(0, int(round(end / PITCH_STEP_SECONDS)) + shift))
            total += sum_array[last, pitch_class] - sum_array[first, pitch_class]
        match_list.append(total / note_steps)
    match_array = np.array(match_list)
    best = int(match_array.argmax())
    near_steps = int(round(1.0 / PITCH_STEP_SECONDS))
    other_array = np.concatenate([match_array[:max(0, best - near_steps)], match_array[best + near_steps + 1:]])
    if match_array[best] < SCORE_MATCH_MIN or match_array[best] < SCORE_MATCH_LEAD * other_array.max():
        return None

    return (best - reach_steps) * PITCH_STEP_SECONDS


def _find_unsung_span_list(start: float,
                           is_quiet_array: np.ndarray) -> list[tuple[float, float]]:
    """Give me what lies between the sung lines from `start` to the voice's end; a line lasts 1 s or more, its breaths
    shorter than 0.6 s included."""

    breath_steps = int(round(SILENT_SECONDS_MIN / STEP_SECONDS))
    line_steps = int(round(SUNG_LINE_SECONDS_MIN / STEP_SECONDS))
    line_list: list[tuple[int, int]] = []
    for step in range(int(round(start / STEP_SECONDS)), len(is_quiet_array)):
        if is_quiet_array[step]:
            continue
        if line_list and step - line_list[-1][1] < breath_steps:
            line_list[-1] = (line_list[-1][0], step + 1)
        else:
            line_list.append((step, step + 1))
    span_list = []
    last_end = start
    for line_start, line_end in line_list:
        if line_end - line_start >= line_steps:
            span_list.append((last_end, line_start * STEP_SECONDS))
            last_end = line_end * STEP_SECONDS
    span_list.append((last_end, len(is_quiet_array) * STEP_SECONDS))

    return span_list


def _fit_rest_to_voice(start: float,
                       end: float,
                       is_quiet_array: np.ndarray,
                       reach_seconds: float) -> tuple[float, float]:
    """Give me a score's rest with each end moved, at most `reach_seconds`, to where the voice really stops or starts
    singing; an end with no such place near it stays where the score put it."""

    step_count = len(is_quiet_array)
    start_step = min(int(round(start / STEP_SECONDS)), step_count)
    end_step = min(int(round(end / STEP_SECONDS)), step_count)
    reach_steps = int(round(reach_seconds / STEP_SECONDS))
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

    # 1. the score's rests, moved as a whole to where the song really sings its notes; a song sung earlier than its score
    #    starts with its own intro, so the first rest still begins at 0
    found_shift = find_score_shift(voice_path=voice_path, score_path=score_path)
    shift = 0.0 if found_shift is None else found_shift
    reach_seconds = SCORE_FIT_SECONDS
    if found_shift is not None:
        # the score lies on the melody: its rests are right to within a second, and what fades on past a line's last
        # note is its echo, not singing
        reach_seconds = MATCHED_FIT_SECONDS
        is_quiet_array = _find_quiet_array(voice_path=voice_path, decibels_under_peak=ECHO_DB_UNDER_PEAK)
    song_seconds = len(is_quiet_array) * STEP_SECONDS
    moved_list = [(0.0 if start == 0 else start + shift, end + shift)
                  for start, end in song_score_service.find_vocal_rest_span_list(score_path=score_path)]
    rest_span_list = [(max(0.0, start), min(song_seconds, end)) for start, end in moved_list
                      if end > 0 and start < song_seconds]

    # 2. a score moved earlier ends before the song does and knows nothing of what is sung after it: from its last note
    #    on, the voice alone says where she sings
    tail_span_list: list[tuple[float, float]] = []
    note_list = song_score_service.find_vocal_note_list(score_path=score_path)
    if shift < -SCORE_FIT_SECONDS and note_list:
        last_note_end = note_list[-1][1] + shift
        rest_span_list = [span for span in rest_span_list if span[0] < last_note_end - STEP_SECONDS]
        tail_span_list = _find_unsung_span_list(start=last_note_end, is_quiet_array=is_quiet_array)
    fitted_list = [_fit_rest_to_voice(start=start, end=end, is_quiet_array=is_quiet_array, reach_seconds=reach_seconds)
                   for start, end in rest_span_list if end - start >= SCORE_REST_SECONDS_MIN]
    fitted_list += tail_span_list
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

    # 3. each frame is one of the two faces, the listening one from half its share on; around the change both slide onto one
    #    place, so her head does not jump. Never a mix: two faces laid over each other showed four eyes and two mouths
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
        shown_frame = listening_frame if share >= 0.5 else singing_frame
        writer.stdin.write(shown_frame.astype(np.uint8).tobytes())
        frame_count += 1
    writer.stdin.close()
    writer.wait()
    if writer.returncode != 0 or frame_count == 0:
        raise VideoNotMadeError(f"FFmpeg wrote no clip of {frame_count} frames to {output_path}")

    return {"frames": frame_count, "silent_spans": len(span_list),
            "silent_seconds": round(sum(end - start for start, end in span_list), 1)}
