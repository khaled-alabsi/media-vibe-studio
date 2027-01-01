"""Gives a filmed clip two or four times as many frames a second, each new one drawn between its neighbours, so that it can be played in slow motion.

Without it the visualizer lays two frames over each other in slow motion, and a hand that moves fast is seen twice.
It runs on the PC, started by add_between_frames.sh, in WanGP's Python environment, whose code for the model RIFE 4.26 (hzwer, MIT) it calls.

Usage: python add_between_frames_pc.py <clip> <clip to write> <number of the card as PyTorch counts> [<how many times as many frames: 2, or 4 for a near dance>]
It ends with FRAMES DONE and the two counts.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import cv2
import imageio_ffmpeg
import numpy as np
import torch

WANGP_DIR = Path(r"C:\Users\Khale\Wan2GP")
MODEL_PATH = r"D:\models\video\rife\rife4.26.pkl"      # huggingface.co/DeepBeepMeep/Wan2.1, 24.6 MB
USUAL_TIMES = 2                                        # from 24 to 48 frames a second, enough down to 0.6 of the speed in a video of 30
QUALITY = "8"                                          # x264's scale, where 0 loses nothing: the dancer is cut out of this clip afterwards


def _read_clip(clip_path: Path) -> tuple[torch.Tensor, float]:
    """Give me the clip as colour, frame, height, width, and how many frames it shows a second."""

    clip, frame_list = cv2.VideoCapture(str(clip_path)), []
    while True:
        is_there, frame = clip.read()
        if not is_there:
            break
        frame_list.append(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
    if not frame_list:
        raise SystemExit(f"STOPPED: {clip_path} holds no frame")

    return torch.from_numpy(np.stack(frame_list)).permute(3, 0, 1, 2), clip.get(cv2.CAP_PROP_FPS)


def _write_clip(frames: torch.Tensor,
                fps: float,
                clip_path: Path) -> None:
    """Write the frames as a film without sound."""

    height, width = frames.shape[-2:]
    command = [imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{width}x{height}", "-r", str(fps),
               "-i", "-", "-c:v", "libx264", "-crf", QUALITY, "-pix_fmt", "yuv420p", str(clip_path)]
    data = frames.permute(1, 2, 3, 0).contiguous().numpy().tobytes()
    subprocess.run(command, input=data, check=True)


def main() -> None:
    """Write the clip with its new frames."""

    clip_path, new_path, card_number = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), sys.argv[3]
    times = int(sys.argv[4]) if len(sys.argv) > 4 else USUAL_TIMES
    sys.path.insert(0, str(WANGP_DIR))
    from postprocessing.rife.inference import temporal_interpolation  # noqa: PLC0415  (WanGP's folder is on the search path only now)

    frames, fps = _read_clip(clip_path=clip_path)
    new_frames = temporal_interpolation(MODEL_PATH, frames, times, device=f"cuda:{card_number}")
    _write_clip(frames=new_frames, fps=fps * times, clip_path=new_path)
    print(f"FRAMES DONE: {frames.shape[1]} became {new_frames.shape[1]}", flush=True)


if __name__ == "__main__":
    main()
