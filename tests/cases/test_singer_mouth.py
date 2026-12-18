"""The singer's mouth closes wherever the voice is silent. The voice is made here: sung for 2 s, silent for 1.5 s, sung for
2 s. The face clips are plain colours (red singing, blue listening) so a frame shows which one it is."""

from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

import numpy as np
import soundfile

from support import harness

from services import media_probe_service
from services import singer_mouth_service

RATE = 16000
FPS = 10
SIDE = 64


def _build_voice() -> Path:
    """Write a voice that sings 0 to 2 s and 3.5 to 5.5 s and is silent between, and give me its path."""

    tone = 0.5 * np.sin(2 * np.pi * 220 * np.arange(int(RATE * 2)) / RATE).astype(np.float32)
    samples = np.concatenate([tone, np.zeros(int(RATE * 1.5), dtype=np.float32), tone])
    path = Path(tempfile.mkdtemp()) / "voice.wav"
    soundfile.write(path, samples, RATE)

    return path


def _build_colour_clip(path: Path,
                       colour: str,
                       seconds: float) -> Path:
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c={colour}:s={SIDE}x{SIDE}:r={FPS}:d={seconds}",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", str(path)], check=True)

    return path


def _read_frame_colour(clip_path: Path,
                       second: float) -> tuple[int, int, int]:
    """Give me the red, green and blue of the middle of the clip's frame at `second`."""

    raw_bytes = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(second), "-i", str(clip_path), "-frames:v", "1",
                                "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    frame = np.frombuffer(raw_bytes, dtype=np.uint8).reshape(SIDE, SIDE, 3)
    red, green, blue = frame[SIDE // 2, SIDE // 2]

    return int(red), int(green), int(blue)


def test_the_silent_stretch_of_a_voice_is_found_and_a_short_breath_is_left_alone():
    span_list = singer_mouth_service.find_silent_span_list(voice_path=_build_voice())
    harness.check("one stretch, from 2 s to 3.5 s", len(span_list) == 1 and abs(span_list[0][0] - 2.0) < 0.1
                  and abs(span_list[0][1] - 3.5) < 0.1, str(span_list))
    tone = 0.5 * np.sin(2 * np.pi * 220 * np.arange(int(RATE * 2)) / RATE).astype(np.float32)
    breath_path = Path(tempfile.mkdtemp()) / "breath.wav"
    soundfile.write(breath_path, np.concatenate([tone, np.zeros(int(RATE * 0.4), dtype=np.float32), tone]), RATE)
    harness.check("a gap of 0.4 s is a breath inside a line: the mouth may move through it",
                  singer_mouth_service.find_silent_span_list(voice_path=breath_path) == [],
                  str(singer_mouth_service.find_silent_span_list(voice_path=breath_path)))


def test_the_listening_face_shows_fully_inside_a_silence_and_fades_over_a_fifth_of_a_second_at_each_edge():
    span_list = [(2.0, 3.5)]
    share = lambda second: singer_mouth_service.calculate_listening_share(second=second, span_list=span_list)  # noqa: E731
    harness.check("none while she sings", share(1.0) == 0.0 and share(4.0) == 0.0, str((share(1.0), share(4.0))))
    harness.check("all of it in the middle of the silence", share(2.8) == 1.0, str(share(2.8)))
    harness.check("half of it halfway through the blend at the start and at the end",
                  abs(share(2.0 + 0.1) - 1.0) < 1e-9 and abs(share(1.9) - 0.5) < 1e-9 and abs(share(3.6) - 0.5) < 1e-9,
                  str((share(2.1), share(1.9), share(3.6))))


def test_a_singing_clip_shows_the_listening_face_only_in_the_voices_silence():
    folder = Path(tempfile.mkdtemp())
    singing_path = _build_colour_clip(path=folder / "singing.mp4", colour="red", seconds=5.5)
    listening_path = _build_colour_clip(path=folder / "listening.mp4", colour="blue", seconds=2.0)
    output_path = folder / "closed.mp4"
    result = singer_mouth_service.close_mouths(singing_path=singing_path, listening_path=listening_path,
                                               voice_path=_build_voice(), output_path=output_path)
    facts = media_probe_service.probe_media(path=output_path)
    harness.check("every frame of the singing clip is written, one stretch is closed", result["frames"] == 55
                  and result["silent_spans"] == 1 and facts["ok"] and facts["video"]["width"] == SIDE, str((result, facts)))
    singing_red, _, singing_blue = _read_frame_colour(clip_path=output_path, second=1.0)
    listening_red, _, listening_blue = _read_frame_colour(clip_path=output_path, second=2.8)
    after_red, _, after_blue = _read_frame_colour(clip_path=output_path, second=4.5)
    harness.check("she is the singing face (red) while the voice sings, the listening face (blue) in its silence, and red again",
                  singing_red > 150 > singing_blue and listening_blue > 150 > listening_red and after_red > 150 > after_blue,
                  str(((singing_red, singing_blue), (listening_red, listening_blue), (after_red, after_blue))))
