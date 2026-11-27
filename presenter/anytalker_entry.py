"""The talking presenter with AnyTalker 1.3B on an NVIDIA machine with 8 GB of graphics memory: it takes the same face and WAV
as `flashhead_cuda_entry.py` and writes the same silent MP4, exactly as long as the WAV. AnyTalker moves the mouth,
the eyes (blinks) and the head more naturally than FlashHead, but makes at most 81 frames (3.375 s at 24 per second)
at a time on 8 GB. Only the face's own turns are animated: each stretch of speech, from a little before its first sound
to a little after its last, is one piece as long as the turn (longer turns are cut at 81 frames), so a face that says
one word between another speaker's sentences costs one short piece, never a 3.4 s piece per word. Between its turns
the clip shows the face's nearest animated frame, since the assembly shows the face's listening clip while it does
not speak. `--animate-all` animates the whole voice: that is how a face's listening clip is made.

Several clips are made in one run of AnyTalker's own batch program (`--jobs`), so the model is loaded once for all of
them: a load and its preparation take about 6 minutes on an 8 GB card.

It runs apart from d2v, in AnyTalker's own environment; the presenter service copies this file there with each clip.

    python anytalker_entry.py --anytalker-dir <folder with src/ and checkpoints/> --face <png> --audio <wav>
                              --output <mp4> [--ffmpeg <ffmpeg>] [--animate-all] [--steps 20]
    python anytalker_entry.py --anytalker-dir <folder> --jobs <json: a list of {face, audio, output, animate_all}>
"""

from __future__ import annotations

import argparse
import json
import math
import os
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path

import cv2
import librosa
import numpy as np
import soundfile

FPS = 24                                                      # AnyTalker's own frame rate
PIECE_FRAMES = 81                                             # 3.375 s, the most the 8 GB card holds (241 did not fit)
SAMPLE_RATE = 16000                                           # what its voice encoder reads
VOICED_RMS = 0.01                                             # a 50 ms window louder than about -40 dB is speech
WINDOW_SECONDS = 0.05
TURN_GAP_SECONDS = 0.4                                        # a pause shorter than this keeps one turn together
TURN_LEAD_SECONDS = 0.1                                       # the mouth opens a little before the first sound
TURN_TAIL_SECONDS = 0.2                                       # and closes a little after the last one
MIN_PIECE_FRAMES = 25                                         # about 1 s, so a one-word turn still moves the face
STEPS = 10                                                    # half of 20, the mouths matched 20's frame for frame
SEED = 44
# one caption for every face: the text encoder runs 15 minutes on the processor for a new caption and its output is
# kept per caption, so one shared caption is paid once
CAPTION = "A person looks at the camera against a plain light background."
# the frames are turned back into pictures in 16-bit numbers: 9 s a piece on an 8 GB card instead of about
# 6 minutes in 32-bit, which spilled into main memory; read by the patched `src/wan/audio2video_multiID.py`
HALF_DECODE_ENVIRONMENT = {"ANYTALKER_HALF_DECODE": "1"}


@dataclass
class PieceRecord:
    """One stretch of a clip AnyTalker animates: where it starts, how many frames, and its own WAV."""
    start_frame: int
    frame_count: int
    wav_path: Path


@dataclass
class ClipJobRecord:
    """One clip to make: the face, its voice, where the clip goes, and whether the whole voice is animated."""
    face_path: Path
    audio_path: Path
    output_path: Path
    is_animating_all: bool


def _find_turns(samples: np.ndarray) -> list[tuple[float, float]]:
    """Give me each turn of speech as (first sound, last sound) in seconds: 50 ms windows louder than the speech
    level, with pauses shorter than TURN_GAP_SECONDS kept inside one turn."""

    window = int(WINDOW_SECONDS * SAMPLE_RATE)
    turn_list: list[tuple[float, float]] = []
    for start in range(0, max(1, len(samples) - window + 1), window):
        if float(np.sqrt(np.mean(samples[start:start + window] ** 2))) <= VOICED_RMS:
            continue
        window_start = start / SAMPLE_RATE
        window_end = (start + window) / SAMPLE_RATE
        if turn_list and window_start - turn_list[-1][1] < TURN_GAP_SECONDS:
            turn_list[-1] = (turn_list[-1][0], window_end)
        else:
            turn_list.append((window_start, window_end))

    return turn_list


def _round_piece_frames(frame_count: int) -> int:
    """Give me the frames a piece of `frame_count` needs as AnyTalker makes them: at least MIN_PIECE_FRAMES, 4n+1, and
    at most PIECE_FRAMES."""

    at_least = max(MIN_PIECE_FRAMES, frame_count)
    four_n_plus_one = 4 * math.ceil((at_least - 1) / 4) + 1

    return min(four_n_plus_one, PIECE_FRAMES)


def plan_pieces(samples: np.ndarray,
                is_animating_all: bool) -> list[tuple[int, int]]:
    """Give me, in order, (first frame, frame count) of every piece to animate: each turn from a little before its
    first sound to a little after its last, cut at PIECE_FRAMES; the whole voice when `is_animating_all`."""

    total_frames = max(1, math.ceil(len(samples) / SAMPLE_RATE * FPS))
    if is_animating_all:
        span_list = [(0, total_frames)]
    else:
        span_list = [(max(0, math.floor((first - TURN_LEAD_SECONDS) * FPS)),
                      math.ceil((last + TURN_TAIL_SECONDS) * FPS)) for first, last in _find_turns(samples)]
    piece_list: list[tuple[int, int]] = []
    next_free_frame = 0
    for span_start, span_end in span_list:
        frame = max(span_start, next_free_frame)
        while frame < span_end:
            frame_count = _round_piece_frames(span_end - frame)
            piece_list.append((frame, frame_count))
            frame += frame_count
        next_free_frame = frame

    return piece_list


def _cut_pieces(samples: np.ndarray,
                piece_dir: Path,
                is_animating_all: bool,
                name_prefix: str = "") -> list[PieceRecord]:
    """Write each piece to animate as its own WAV, exactly as long as its frames (padded with silence past the end of
    the voice), named `<name_prefix>p<number>`; give me the pieces in order. The names stay short: AnyTalker writes
    each piece's name twice into a path, and Windows refuses a path over 260 characters."""

    piece_dir.mkdir(parents=True, exist_ok=True)
    piece_record_list: list[PieceRecord] = []
    for number, (start_frame, frame_count) in enumerate(plan_pieces(samples=samples, is_animating_all=is_animating_all)):
        first_sample = round(start_frame / FPS * SAMPLE_RATE)
        sample_count = round(frame_count / FPS * SAMPLE_RATE)
        piece = samples[first_sample:first_sample + sample_count]
        piece = np.pad(piece, (0, sample_count - len(piece)))
        path = piece_dir / f"{name_prefix}p{number:03d}.wav"
        soundfile.write(path, piece, SAMPLE_RATE, subtype="PCM_16")
        piece_record_list.append(PieceRecord(start_frame=start_frame, frame_count=frame_count, wav_path=path))

    return piece_record_list


def _run_anytalker(anytalker_dir: Path,
                   face_by_piece: dict[Path, Path],
                   work_dir: Path,
                   ffmpeg: str,
                   steps: int) -> Path:
    """Animate every piece, each with its own face, in one run of AnyTalker's batch program; give me the folder its
    clips are written to. Each piece's frame count follows its WAV's length."""

    batch = {path.stem: {"image_path": str(face_path), "caption": CAPTION, "enhance_caption": CAPTION,
                         "audio_list": [str(path)]} for path, face_path in face_by_piece.items()}
    batch_path = work_dir / "batch.json"
    batch_path.write_text(json.dumps(batch, indent=2), encoding="utf-8")
    output_dir = work_dir / "pieces-out"
    checkpoint_dir = anytalker_dir / "checkpoints"
    command = [sys.executable, "-u", str(anytalker_dir / "src" / "generate_a2v_batch_multiID.py"),
               f"--ckpt_dir={checkpoint_dir / 'Wan2.1-Fun-1.3B-Inp'}", "--task=a2v-1.3B", "--size=512*512",
               f"--batch_gen_json={batch_path}", f"--batch_output={output_dir}",
               f"--post_trained_checkpoint_path={checkpoint_dir / 'AnyTalker' / '1_3B-single-v1.pth'}",
               f"--sample_fps={FPS}", f"--sample_steps={steps}", "--sample_guide_scale=4.5", "--offload_model=True",
               f"--base_seed={SEED}", f"--dit_config={checkpoint_dir / 'AnyTalker' / 'config_af2v_1_3B.json'}",
               "--det_thresh=0.05", "--mode=pad", "--use_half=True", "--t5_cpu"]
    environment = dict(os.environ, PYTHONIOENCODING="utf-8", **HALF_DECODE_ENVIRONMENT,
                       PATH=os.pathsep.join([str(Path(ffmpeg).parent), os.environ.get("PATH", "")]))
    log_path = work_dir / "anytalker.log"
    with open(log_path, "w", encoding="utf-8") as log:
        finished = subprocess.run(command, cwd=anytalker_dir, env=environment, stdout=log, stderr=subprocess.STDOUT)
    if finished.returncode != 0:
        tail = log_path.read_text(encoding="utf-8", errors="replace").splitlines()[-15:]
        raise RuntimeError("AnyTalker failed: " + " | ".join(tail))

    return output_dir


def _read_frames(clip_path: Path) -> list[np.ndarray]:
    capture = cv2.VideoCapture(str(clip_path))
    frame_list = []
    while True:
        is_read, frame = capture.read()
        if not is_read:
            break
        frame_list.append(frame)
    capture.release()
    if not frame_list:
        raise RuntimeError(f"AnyTalker's clip {clip_path} holds no frame")

    return frame_list


def _join_pieces(piece_record_list: list[PieceRecord],
                 output_dir: Path,
                 face_path: Path,
                 frame_count: int) -> list[np.ndarray]:
    """Give me the clip's `frame_count` frames: each piece's own frames where it starts, and between pieces the last
    animated frame before (the first animated one when none came before, the face itself when none was animated)."""

    frame_slot_list: list[np.ndarray | None] = [None] * frame_count
    first_animated_frame = None
    for piece in piece_record_list:
        clip_list = sorted(output_dir.glob(f"{piece.wav_path.stem}_audio0_*.mp4"))
        if not clip_list:
            raise RuntimeError(f"AnyTalker wrote no clip for the piece {piece.wav_path.stem} in {output_dir}")
        frames = _read_frames(clip_list[0])[:piece.frame_count]
        frames += [frames[-1]] * (piece.frame_count - len(frames))
        if first_animated_frame is None:
            first_animated_frame = frames[0]
        for offset, frame in enumerate(frames):
            if piece.start_frame + offset < frame_count:
                frame_slot_list[piece.start_frame + offset] = frame
    last_frame = first_animated_frame
    if last_frame is None:
        last_frame = cv2.resize(cv2.imread(str(face_path)), (512, 512))
    joined: list[np.ndarray] = []
    for frame in frame_slot_list:
        if frame is not None:
            last_frame = frame
        joined.append(last_frame)

    return joined


def _write_silent_clip(frame_list: list[np.ndarray],
                       output_path: Path,
                       ffmpeg: str) -> None:
    """The frames as an H.264 MP4 with no sound: the assembly lays the narration under the whole video."""

    height, width = frame_list[0].shape[:2]
    output_path.parent.mkdir(parents=True, exist_ok=True)
    partial_path = output_path.with_suffix(".partial.mp4")
    command = [ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24",
               "-s", f"{width}x{height}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p",
               "-crf", "18", str(partial_path)]
    data = b"".join(np.ascontiguousarray(frame, dtype=np.uint8).tobytes() for frame in frame_list)
    subprocess.run(command, input=data, check=True)
    partial_path.replace(output_path)


def make_clips(anytalker_dir: Path,
               job_list: list[ClipJobRecord],
               ffmpeg: str,
               steps: int) -> list[dict]:
    """Write every job's face speaking its voice to the job's output, with the model loaded once; give me what each
    took (its seconds are the whole run's)."""

    started = time.perf_counter()

    # 1. each job's voice cut into its turns' pieces, in a folder of its own beside its clip
    samples_list = []
    pieces_by_job = []
    face_by_piece: dict[Path, Path] = {}
    for job_number, job in enumerate(job_list):
        samples, _ = librosa.load(path=str(job.audio_path), sr=SAMPLE_RATE, mono=True)
        job_dir = job.output_path.parent / f"{job.output_path.stem}-anytalker"
        piece_record_list = _cut_pieces(samples=samples, piece_dir=job_dir / "pieces",
                                        is_animating_all=job.is_animating_all, name_prefix=f"j{job_number:02d}")
        for piece in piece_record_list:
            face_by_piece[piece.wav_path] = job.face_path
        samples_list.append(samples)
        pieces_by_job.append(piece_record_list)

    # 2. one run of AnyTalker for every piece of every job
    run_dir = job_list[0].output_path.parent / f"{job_list[0].output_path.stem}-anytalker"
    output_dir = run_dir / "pieces-out"
    if face_by_piece:
        output_dir = _run_anytalker(anytalker_dir=anytalker_dir, face_by_piece=face_by_piece, work_dir=run_dir,
                                    ffmpeg=ffmpeg, steps=steps)

    # 3. each clip joined from its pieces; it ends where its voice ends
    result_list = []
    for job, samples, piece_record_list in zip(job_list, samples_list, pieces_by_job):
        frame_count = round(len(samples) / SAMPLE_RATE * FPS)
        frame_list = _join_pieces(piece_record_list=piece_record_list, output_dir=output_dir, face_path=job.face_path,
                                  frame_count=frame_count)
        _write_silent_clip(frame_list=frame_list, output_path=job.output_path, ffmpeg=ffmpeg)
        animated_frames = sum(piece.frame_count for piece in piece_record_list)
        result_list.append({"output": str(job.output_path), "pieces": len(piece_record_list),
                            "animated_frames": animated_frames, "frames": frame_count, "fps": FPS})
    seconds = round(time.perf_counter() - started, 1)
    for result in result_list:
        result["seconds"] = seconds

    return result_list


def main() -> None:
    parser = argparse.ArgumentParser(description="Make a face speak one scene's narration with AnyTalker 1.3B (CUDA).")
    parser.add_argument("--anytalker-dir", type=Path, required=True)
    parser.add_argument("--face", type=Path)
    parser.add_argument("--audio", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--jobs", type=Path, help="a JSON list of {face, audio, output, animate_all}: one model load")
    parser.add_argument("--ffmpeg", default="ffmpeg", help="the ffmpeg program there, when it is not on the PATH")
    parser.add_argument("--animate-all", action="store_true", help="animate the whole voice (a listening clip)")
    parser.add_argument("--steps", type=int, default=STEPS, help="AnyTalker's drawing steps per piece")
    args = parser.parse_args()
    if args.jobs:
        job_entry_list = json.loads(args.jobs.read_text(encoding="utf-8"))
        job_list = [ClipJobRecord(face_path=Path(entry["face"]).resolve(), audio_path=Path(entry["audio"]).resolve(),
                                  output_path=Path(entry["output"]).resolve(),
                                  is_animating_all=bool(entry.get("animate_all"))) for entry in job_entry_list]
    elif args.face and args.audio and args.output:
        job_list = [ClipJobRecord(face_path=args.face.resolve(), audio_path=args.audio.resolve(),
                                  output_path=args.output.resolve(), is_animating_all=args.animate_all)]
    else:
        parser.error("give --jobs, or --face, --audio and --output")
    result_list = make_clips(anytalker_dir=args.anytalker_dir.resolve(), job_list=job_list, ffmpeg=args.ffmpeg,
                             steps=args.steps)
    # the presenter service reads the last line: one clip's result, or the list for --jobs
    printed = result_list if args.jobs else result_list[0]
    print(json.dumps(printed), flush=True)


if __name__ == "__main__":
    main()
