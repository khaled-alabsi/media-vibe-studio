"""Enlarges a filmed clip with the video model FlashVSR, which looks at the frames before each one, so that fine detail does not flicker.

Without it a close view filmed at 1248 x 704 is soft in a 4K video, with steps along its bright edges.
It runs on the PC, started by enlarge_clip.sh, in WanGP's Python environment, whose code for the model FlashVSR 1.1 (Apache 2.0) it calls.

Usage: python enlarge_clip_pc.py <clip> <clip to write> <times, such as 1.5 or 2>
The card is the one CUDA_VISIBLE_DEVICES names. It ends with CLIP ENLARGED, the two sizes, the seconds it took and the most card memory it held.
"""

from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

import cv2
import imageio_ffmpeg
import numpy as np
import torch

WANGP_DIR = Path(r"C:\Users\Khale\Wan2GP")
MODEL_DIR = Path(r"D:\models\video\flashvsr")      # huggingface.co/DeepBeepMeep/Wan2.1, folder FlashVSR, 3.5 GB
ON_CARD_MB = 4000                                  # how much of the model stays on the card: all of it
DECODER_TILE = 768                                # pixels: the picture is put together in squares of this size, so that it fits a card of 12 GB
QUALITY = "8"                                      # x264's scale, where 0 loses nothing: the clip is packed into picture sheets afterwards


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


def _hold_all_on_the_card(pipe: dict,
                             kwargs: dict,
                             profile: int) -> int:
    """Tell WanGP to keep the model and what it remembers of the frames before on the card.

    In its smallest mode it keeps that memory in locked main memory. Windows lets all programs together lock about half of it, and a
    film model on the other card locks nearly all of that, so the enlarger stopped with "out of memory" on an empty card.
    """

    from postprocessing import memory  # noqa: PLC0415  (WanGP's folder is on the search path only now)

    return memory.init_pipe(pipe, kwargs, profile, server_config={memory.MODE_KEY: "manual", memory.PRELOAD_KEY: ON_CARD_MB})


def main() -> None:
    """Write the enlarged clip."""

    clip_path, new_path, times = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), float(sys.argv[3])
    sys.path.insert(0, str(WANGP_DIR))
    from postprocessing.flashvsr import runtime  # noqa: PLC0415  (WanGP's folder is on the search path only now)

    started_at = time.time()
    frames, fps = _read_clip(clip_path=clip_path)
    paths = runtime.FlashVSRPaths(transformer=str(MODEL_DIR / "FlashVSR_v1.1_transformer_bf16.safetensors"),
                                  lq_proj=str(MODEL_DIR / "FlashVSR_v1.1_lq_proj_bf16.safetensors"),
                                  posi_prompt=str(MODEL_DIR / "FlashVSR_v1.1_posi_prompt_bf16.safetensors"),
                                  tcdecoder=str(MODEL_DIR / "FlashVSR_v1.1_tcdecoder_bf16.safetensors"),
                                  vae=None)
    runtime.load_models(paths, variant=runtime.FLASHVSR_VARIANT_TINY, init_pipe=_hold_all_on_the_card, profile=0, model=runtime.FLASHVSR_MODEL_V11)
    large_frames, _ = runtime.upscale_video(frames, times, vae_tile_size=DECODER_TILE)
    if large_frames is None or large_frames.shape[1] != frames.shape[1]:
        raise SystemExit("STOPPED: the model gave back no clip, or one of another length")
    if large_frames.dtype != torch.uint8:
        large_frames = ((large_frames.float().clamp(-1, 1) + 1) * 127.5).round().to(torch.uint8)
    _write_clip(frames=large_frames.cpu(), fps=fps, clip_path=new_path)

    height, width = frames.shape[-2:]
    new_height, new_width = large_frames.shape[-2:]
    held_gb = torch.cuda.max_memory_reserved() / 1024 ** 3
    print(f"CLIP ENLARGED: {frames.shape[1]} frames from {width}x{height} to {new_width}x{new_height} in {time.time() - started_at:.0f} s, "
          f"{held_gb:.1f} GB of the card", flush=True)


if __name__ == "__main__":
    main()
