"""Give a singing face clip a closed mouth wherever the song's voice is silent (feedback 32: "when there is no singing,
the lips are moving anyway").

It finds the voice's silent stretches (quieter than 34 dB under its peak for at least 0.6 s), and over each one lays a
listening clip of the same face (its mouth closed), played forward then backward in a loop, blended in and out over
0.2 s.

    ~/projects/media-vibe-studio/.venv/bin/python make_lipsync_face.py --singing output/story/faces/nova-vidu-singing-song-fixed.mp4 \
        --listening output/story/faces/nova-vidu-listening-12s.mp4 --voice output/story/song/bottles-song-vocals.wav \
        --output output/story/faces/nova-vidu-singing-song-lipsync.mp4
"""

import argparse
import json
import subprocess
from pathlib import Path

import numpy as np
import soundfile

FFMPEG = "/opt/homebrew/bin/ffmpeg"
FFPROBE = "/opt/homebrew/bin/ffprobe"
SILENCE_DB_UNDER_PEAK = 34          # quieter than this under the voice's loudest moment counts as silent; at 40, faint echoes between sung lines kept her mouth singing
SILENT_SECONDS_MIN = 0.6            # a shorter gap is a breath inside a line, and the mouth may move through it
BLEND_SECONDS = 0.2
STEP_SECONDS = 0.05


def _parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Close the singer's mouth where the song's voice is silent.")
    parser.add_argument("--singing", required=True, help="the face singing the whole song")
    parser.add_argument("--listening", required=True, help="the same face with its mouth closed, a short clip")
    parser.add_argument("--voice", required=True, help="the song's voice alone, as a WAV")
    parser.add_argument("--output", required=True, help="the face clip with closed mouths in the silent stretches")

    return parser.parse_args()


def find_silent_span_list(voice_path: Path) -> list:
    """Give me the voice's silent stretches as (start, end) seconds."""

    voice_array, sample_rate = soundfile.read(voice_path, always_2d=True)
    mono_array = voice_array.mean(axis=1)
    step_samples = int(sample_rate * STEP_SECONDS)
    loudness_list = [np.sqrt((mono_array[start:start + step_samples] ** 2).mean())
                     for start in range(0, len(mono_array) - step_samples, step_samples)]
    level_array = 20 * np.log10(np.array(loudness_list) + 1e-9)
    is_quiet_array = level_array < level_array.max() - SILENCE_DB_UNDER_PEAK
    span_list = []
    start_step = None
    for step, is_quiet in enumerate(list(is_quiet_array) + [False]):
        if is_quiet and start_step is None:
            start_step = step
        if not is_quiet and start_step is not None:
            if (step - start_step) * STEP_SECONDS >= SILENT_SECONDS_MIN:
                span_list.append((start_step * STEP_SECONDS, step * STEP_SECONDS))
            start_step = None

    return span_list


def _read_video_size(video_path: Path) -> tuple:

    probe_text = subprocess.run([FFPROBE, "-v", "error", "-select_streams", "v:0", "-show_entries",
                                 "stream=width,height,r_frame_rate", "-of", "json", str(video_path)],
                                capture_output=True, text=True, check=True).stdout
    stream_dict = json.loads(probe_text)["streams"][0]
    numerator, denominator = stream_dict["r_frame_rate"].split("/")

    return stream_dict["width"], stream_dict["height"], float(numerator) / float(denominator)


def _read_frames(video_path: Path,
                 width: int,
                 height: int) -> np.ndarray:

    raw_bytes = subprocess.run([FFMPEG, "-v", "error", "-i", str(video_path), "-vf", f"scale={width}:{height}",
                                "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout

    return np.frombuffer(raw_bytes, dtype=np.uint8).reshape(-1, height, width, 3)


def main() -> int:
    args = _parse_arguments()

    # 1. the silent stretches and both clips' frames, the listening clip looped forward then backward
    span_list = find_silent_span_list(voice_path=Path(args.voice))
    width, height, frame_rate = _read_video_size(video_path=Path(args.singing))
    singing_array = _read_frames(video_path=Path(args.singing), width=width, height=height)
    listening_array = _read_frames(video_path=Path(args.listening), width=width, height=height)
    loop_array = np.concatenate([listening_array, listening_array[::-1]])

    # 2. each frame's share of the listening face: 1 inside a silent stretch, ramping over the blend at its edges
    writer = subprocess.Popen([FFMPEG, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s",
                               f"{width}x{height}", "-r", str(frame_rate), "-i", "-", "-c:v", "libx264", "-crf", "16",
                               "-pix_fmt", "yuv420p", args.output], stdin=subprocess.PIPE)
    for frame_number, singing_frame in enumerate(singing_array):
        time = frame_number / frame_rate
        share = 0.0
        for start, end in span_list:
            share = max(share, min(1.0, (time - start) / BLEND_SECONDS + 1, (end - time) / BLEND_SECONDS + 1))
        share = max(0.0, min(1.0, share))
        listening_frame = loop_array[frame_number % len(loop_array)]
        mixed_frame = singing_frame * (1 - share) + listening_frame * share                # frame = (1-s)*sing + s*listen
        writer.stdin.write(mixed_frame.astype(np.uint8).tobytes())
    writer.stdin.close()
    writer.wait()
    silent_seconds = sum(end - start for start, end in span_list)
    print("silent stretches", len(span_list), "seconds", round(silent_seconds, 1))

    return writer.returncode


if __name__ == "__main__":
    raise SystemExit(main())
