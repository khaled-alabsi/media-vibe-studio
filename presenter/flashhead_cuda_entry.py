"""The talking presenter on an NVIDIA machine: SoulX-FlashHead-Lite, the upstream CUDA code, makes a face speak one
scene's narration. It is the twin of `flashhead_entry.py` (the Apple port) for an NVIDIA machine, even one whose card
has 4 GB: it takes the same face and WAV and writes the same silent MP4, exactly as long as the WAV. On a machine with
no NVIDIA card the same code runs on the processor.

It runs apart from d2v, in the FlashHead folder's own environment; the presenter service copies this file there with
each clip, so the machine needs no d2v checkout. The upstream code is used as downloaded: what Windows and a small card
lack (xfuser, mediapipe, Triton for `torch.compile`) is stood in for here, before it is imported.

    python flashhead_cuda_entry.py --flashhead-dir <upstream folder with models/> --face <png> --audio <wav>
                                   --output <mp4> [--ffmpeg <ffmpeg>]
"""

from __future__ import annotations

import argparse
import collections
import functools
import json
import os
import subprocess
import sys
import time
import types
from pathlib import Path

import librosa
import numpy as np
import torch

SEED = 42                                                     # the same face moves the same way for the same voice
MODEL_FOLDER = "models/SoulX-FlashHead-1_3B"                  # Model_Lite and VAE_LTX, as the upstream README fetches
WAV2VEC_FOLDER = "models/wav2vec2-base-960h"


def _stand_in_missing_modules() -> None:
    """Give the upstream imports what this machine lacks. xfuser serves only several GPUs at once, mediapipe only the
    face crop d2v never asks for (its faces are already cropped): neither is called with one GPU and a cropped face."""

    xfuser_distributed = types.ModuleType("xfuser.core.distributed")
    xfuser_distributed.get_sequence_parallel_rank = lambda: 0
    xfuser_distributed.get_sequence_parallel_world_size = lambda: 1
    xfuser_distributed.get_sp_group = lambda: None
    long_context = types.ModuleType("xfuser.core.long_ctx_attention")
    long_context.xFuserLongContextAttention = object
    for name, module in (("xfuser", types.ModuleType("xfuser")), ("xfuser.core", types.ModuleType("xfuser.core")),
                         ("xfuser.core.distributed", xfuser_distributed),
                         ("xfuser.core.long_ctx_attention", long_context),
                         ("mediapipe", types.ModuleType("mediapipe"))):
        sys.modules.setdefault(name, module)


class _TakeTurnsOnGpu:
    """The Lite model (3 GB at 16-bit) and the LTX picture decoder (0.8 GB) do not fit a 4 GB card together with their
    work: each moves onto the card only while it works, the other waiting in memory. Together they needed 5.4 GB, and
    Windows spilled the rest into normal memory, eight times slower than the Apple port."""

    def __init__(self,
                 pipeline) -> None:
        self.model = pipeline.model
        self.vae_model = pipeline.vae.model
        self.on_gpu = "model"
        self.vae_model.to("cpu")
        torch.cuda.empty_cache()

    def use(self,
            name: str) -> None:
        if self.on_gpu == name:
            return
        resting, working = (self.vae_model, self.model) if name == "model" else (self.model, self.vae_model)
        resting.to("cpu")
        torch.cuda.empty_cache()
        working.to("cuda")
        self.on_gpu = name


class _ModelOnGpu:
    """The Lite model, moved onto the card before each step."""

    def __init__(self,
                 turns: _TakeTurnsOnGpu) -> None:
        self.turns = turns

    def __call__(self, **kwargs):
        self.turns.use("model")

        return self.turns.model(**kwargs)


class _VoiceEncoderOnCpu:
    """FlashHead's voice encoder (0.4 GB), kept off the card: it reads a few seconds of narration once a block."""

    def __init__(self,
                 encoder) -> None:
        self.encoder = encoder.to("cpu")

    def __call__(self, audio_feature, **kwargs):
        return self.encoder(audio_feature.to("cpu"), **kwargs)


def _make_vae_take_turns(vae,
                         turns: _TakeTurnsOnGpu) -> None:
    """Move the picture decoder onto the card before each encode and decode."""

    encode, decode = vae.encode, vae.decode

    def encode_on_gpu(video):
        turns.use("vae")
        return encode(video)

    def decode_on_gpu(latents):
        turns.use("vae")
        return decode(latents)

    vae.encode, vae.decode = encode_on_gpu, decode_on_gpu


def _fit_small_card(pipeline) -> None:
    """Make the pipeline work inside a 4 GB card: the voice encoder on the CPU, the model and the decoder in turns."""

    pipeline.audio_encoder = _VoiceEncoderOnCpu(encoder=pipeline.audio_encoder)
    turns = _TakeTurnsOnGpu(pipeline=pipeline)
    pipeline.model = _ModelOnGpu(turns=turns)
    _make_vae_take_turns(vae=pipeline.vae, turns=turns)
    torch.cuda.reset_peak_memory_stats()


def _run_on_processor(inference) -> None:
    """Point the upstream code at the processor, for a machine with no NVIDIA card: its device
    is "cuda" in every place it is chosen, and it waits on the card between steps, which a processor has nothing to
    wait on. Its numbers are 16-bit (bfloat16), which a processor without bfloat16 instructions computes about 290
    times slower than 32-bit (measured on an AMD Ryzen laptop: 2.342 s against 0.008 s for one 1024x1024 product), so the
    processor gets 32-bit numbers."""

    inference.get_device = lambda *args, **kwargs: "cpu"
    torch.cuda.synchronize = lambda *args, **kwargs: None
    inference.FlashHeadPipeline = functools.partial(inference.FlashHeadPipeline, param_dtype=torch.float32)


def _gpu_peak_gb() -> float:
    """The most memory the NVIDIA card held, in GB; 0 on a machine without one."""

    return torch.cuda.max_memory_allocated() / 1e9 if torch.cuda.is_available() else 0.0


def _load_pipeline(flashhead_dir: Path):
    """The upstream pipeline with the Lite model on the GPU, or on the processor when the machine has no NVIDIA card,
    without `torch.compile` (Triton has no Windows build)."""

    os.chdir(flashhead_dir)                                   # the upstream code reads its settings by relative path
    sys.path.insert(0, str(flashhead_dir))
    _stand_in_missing_modules()
    from flash_head import inference
    from flash_head.src.pipeline import flash_head_pipeline

    flash_head_pipeline.COMPILE_MODEL = False
    flash_head_pipeline.COMPILE_VAE = False
    has_card = torch.cuda.is_available()
    if not has_card:
        _run_on_processor(inference=inference)
    pipeline = inference.get_pipeline(world_size=1,
                                      ckpt_dir=str(flashhead_dir / MODEL_FOLDER),
                                      model_type="lite",
                                      wav2vec_dir=str(flashhead_dir / WAV2VEC_FOLDER))
    if has_card:
        _fit_small_card(pipeline=pipeline)

    return inference, pipeline


def _generate_frames(inference,
                     pipeline,
                     samples: np.ndarray) -> np.ndarray:
    """Every frame of the face speaking `samples`, block by block as upstream's streaming mode makes them."""

    params = inference.get_infer_params()
    sample_rate, fps = params["sample_rate"], params["tgt_fps"]
    frame_count, motion_frame_count = params["frame_num"], params["motion_frames_num"]

    # 1. the narration padded with silence to whole blocks of new frames
    block_sample_count = (frame_count - motion_frame_count) * sample_rate // fps
    padded = np.pad(array=samples, pad_width=(0, -len(samples) % block_sample_count))
    block_list = padded.reshape(-1, block_sample_count)

    # 2. each block is heard with the seconds of narration before it, as upstream streams it
    history = collections.deque([0.0] * (sample_rate * params["cached_audio_duration"]),
                                maxlen=sample_rate * params["cached_audio_duration"])
    audio_end_index = params["cached_audio_duration"] * fps
    audio_start_index = audio_end_index - frame_count
    video_list = []
    for index, block in enumerate(block_list):
        started = time.perf_counter()
        history.extend(block.tolist())
        embedding = inference.get_audio_embedding(pipeline=pipeline,
                                                  audio_array=np.array(history),
                                                  audio_start_idx=audio_start_index,
                                                  audio_end_idx=audio_end_index)
        video = inference.run_pipeline(pipeline=pipeline, audio_embedding=embedding)[motion_frame_count:]
        video_list.append(video.to(dtype=torch.uint8).cpu().numpy())
        print(f"  presenter: block {index + 1}/{len(block_list)} in {time.perf_counter() - started:.1f} s, "
              f"GPU peak {_gpu_peak_gb():.2f} GB", flush=True)

    return np.concatenate(video_list)


def _write_silent_clip(frames: np.ndarray,
                       fps: float,
                       output_path: Path,
                       ffmpeg: str) -> None:
    """The frames as an H.264 MP4 with no sound: the assembly lays the narration under the whole video."""

    height, width = frames.shape[1:3]
    output_path.parent.mkdir(parents=True, exist_ok=True)
    partial_path = output_path.with_suffix(".partial.mp4")
    command = [ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
               "-s", f"{width}x{height}", "-r", str(fps), "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p",
               "-crf", "18", str(partial_path)]
    subprocess.run(command, input=np.ascontiguousarray(frames, dtype=np.uint8).tobytes(), check=True)
    partial_path.replace(output_path)


def make_clip(flashhead_dir: Path,
              face_path: Path,
              audio_path: Path,
              output_path: Path,
              ffmpeg: str) -> dict:
    """Write the face speaking the narration to `output_path`; give me what it took."""

    started = time.perf_counter()
    inference, pipeline = _load_pipeline(flashhead_dir=flashhead_dir)
    inference.get_base_data(pipeline=pipeline, cond_image_path_or_dir=str(face_path), base_seed=SEED,
                            use_face_crop=False)
    params = inference.get_infer_params()
    samples, _ = librosa.load(path=str(audio_path), sr=params["sample_rate"], mono=True)
    loaded_s = time.perf_counter() - started
    frames = _generate_frames(inference=inference, pipeline=pipeline, samples=samples)
    # the last block is padded with silence: the clip ends where the narration ends
    frame_count = round(len(samples) / params["sample_rate"] * params["tgt_fps"])
    _write_silent_clip(frames=frames[:frame_count], fps=params["tgt_fps"], output_path=output_path, ffmpeg=ffmpeg)

    return {"seconds": round(time.perf_counter() - started, 1), "load_seconds": round(loaded_s, 1),
            "frames": frame_count, "fps": params["tgt_fps"],
            "gpu_peak_gb": round(_gpu_peak_gb(), 2)}


def main() -> None:
    parser = argparse.ArgumentParser(description="Make a face speak one scene's narration with FlashHead-Lite (CUDA).")
    parser.add_argument("--flashhead-dir", type=Path, required=True)
    parser.add_argument("--face", type=Path, required=True)
    parser.add_argument("--audio", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--ffmpeg", default="ffmpeg", help="the ffmpeg program there, when it is not on the PATH")
    args = parser.parse_args()
    result = make_clip(flashhead_dir=args.flashhead_dir.resolve(), face_path=args.face.resolve(),
                       audio_path=args.audio.resolve(), output_path=args.output.resolve(), ffmpeg=args.ffmpeg)
    print(json.dumps(result), flush=True)


if __name__ == "__main__":
    main()
