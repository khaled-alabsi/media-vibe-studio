"""The talking presenter's own process: SoulX-FlashHead-Lite makes a face speak one scene's narration.

It runs apart from d2v, as the renderer does, because it loads the FlashHead port's own packages and an 8 GB model on
the Apple GPU. Each scene is one call: a face picture (512 x 512, head and shoulders) and the scene's WAV in, a silent
MP4 of the face speaking out, exactly as long as the WAV.
    python presenter/flashhead_entry.py --flashhead-dir <port> --face <png> --audio <wav> --output <mp4>
"""

from __future__ import annotations

import argparse
import json
import math
import os
import subprocess
import sys
import time
import wave
from pathlib import Path

import numpy as np

SAMPLE_RATE = 16000                                           # FlashHead's voice encoder reads 16 kHz mono
SEED = 42                                                     # the same face moves the same way for the same voice


def _prepare_port(flashhead_dir: Path) -> None:
    """Make the port importable and point it at its own models, on the Apple GPU."""

    os.environ.setdefault("OPENSPLINE_DEVICE", "mps")
    os.environ.setdefault("OPENSPLINE_RESOLUTION", "512")
    os.environ.setdefault("PYTORCH_ENABLE_MPS_FALLBACK", "1")
    os.environ.setdefault("OPENSPLINE_MODEL_DIR", str(flashhead_dir / "models" / "avatar"))
    os.environ.setdefault("OPENSPLINE_AUDIO_MODEL_DIR", str(flashhead_dir / "models" / "audio"))
    sys.path.insert(0, str(flashhead_dir / "packages" / "server" / "src"))


def _keep_layer_outputs(wav2vec2_module) -> None:
    """FlashHead's voice encoder, with each encoder layer's output kept as `hidden_states`. The port was written for
    transformers 4.57, whose encoder returned them; transformers 5 (this repository's environment) returns None, and
    FlashHead stopped on `embeddings.hidden_states[1:]`. The first entry stands for the input, which FlashHead drops."""

    original_forward = wav2vec2_module.Wav2Vec2Model.forward

    def forward_with_layer_outputs(self, input_values, seq_len, **kwargs):
        layer_outputs = []
        hooks = [layer.register_forward_hook(
            lambda module, args, output: layer_outputs.append(output[0] if isinstance(output, tuple) else output))
            for layer in self.encoder.layers]
        try:
            result = original_forward(self, input_values, seq_len, **kwargs)
        finally:
            for hook in hooks:
                hook.remove()
        if kwargs.get("output_hidden_states") and result.hidden_states is None:
            result.hidden_states = (None, *layer_outputs)

        return result

    wav2vec2_module.Wav2Vec2Model.forward = forward_with_layer_outputs


def _read_16k_samples(audio_path: Path,
                      work_dir: Path) -> np.ndarray:
    """The narration as 16 kHz mono samples between -1 and 1."""

    mono_path = work_dir / f"{audio_path.stem}-16k.wav"
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(audio_path),
                    "-ar", str(SAMPLE_RATE), "-ac", "1", "-c:a", "pcm_s16le", str(mono_path)], check=True)
    with wave.open(str(mono_path), "rb") as wav:
        raw = wav.readframes(wav.getnframes())
    mono_path.unlink()

    return np.frombuffer(buffer=raw, dtype="<i2").astype(np.float32) / 32768


def _generate_frames(engine,
                     samples: np.ndarray) -> np.ndarray:
    """Every frame of the face speaking `samples`, block by block as the port streams them."""

    block_count = math.ceil(len(samples) / engine.chunk_samples)
    history = np.zeros(shape=engine.cache_samples, dtype=np.float32)
    videos = []
    for index in range(block_count):
        block = samples[index * engine.chunk_samples:(index + 1) * engine.chunk_samples]
        block = np.pad(array=block, pad_width=(0, engine.chunk_samples - len(block)))
        history = np.concatenate((history, block))[-engine.cache_samples:]
        started = time.perf_counter()
        videos.append(engine.infer(history))
        print(f"  presenter: block {index + 1}/{block_count} in {time.perf_counter() - started:.1f} s", flush=True)

    return np.concatenate(videos)


def _write_silent_clip(frames: np.ndarray,
                       fps: float,
                       output_path: Path) -> None:
    """The frames as an H.264 MP4 with no sound: the assembly lays the narration under the whole video."""

    height, width = frames.shape[1:3]
    output_path.parent.mkdir(parents=True, exist_ok=True)
    partial_path = output_path.with_suffix(".partial.mp4")
    command = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
               "-s", f"{width}x{height}", "-r", str(fps), "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p",
               "-crf", "18", str(partial_path)]
    subprocess.run(command, input=np.ascontiguousarray(frames, dtype=np.uint8).tobytes(), check=True)
    partial_path.replace(output_path)


def make_clip(flashhead_dir: Path,
              face_path: Path,
              audio_path: Path,
              output_path: Path) -> dict:
    """Write the face speaking the narration to `output_path`; give me what it took."""

    _prepare_port(flashhead_dir)
    from openspline_server import native
    from openspline_server.config import Settings
    from openspline_server.worker import GPUEngine
    from openspline_server._vendor.flash_head.audio_analysis import wav2vec2

    _keep_layer_outputs(wav2vec2)
    native.environment(root=flashhead_dir)
    settings = Settings.from_file(path=flashhead_dir / "workers-macos.yaml")
    samples = _read_16k_samples(audio_path=audio_path, work_dir=output_path.parent)
    started = time.perf_counter()
    engine = GPUEngine(settings={"quality": "low", "model_dir": settings.model_dir,
                                 "audio_model_dir": settings.audio_model_dir}, world_size=1)
    engine.prepare(image=str(face_path), seed=SEED)
    frames = _generate_frames(engine=engine, samples=samples)
    # the last block is padded with silence: the clip ends where the narration ends
    frame_count = round(len(samples) / SAMPLE_RATE * engine.fps)
    _write_silent_clip(frames=frames[:frame_count], fps=engine.fps, output_path=output_path)

    return {"seconds": round(time.perf_counter() - started, 1), "frames": frame_count, "fps": engine.fps}


def main() -> None:
    parser = argparse.ArgumentParser(description="Make a face speak one scene's narration with FlashHead-Lite.")
    parser.add_argument("--flashhead-dir", type=Path, required=True)
    parser.add_argument("--face", type=Path, required=True)
    parser.add_argument("--audio", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = make_clip(flashhead_dir=args.flashhead_dir.resolve(), face_path=args.face.resolve(),
                       audio_path=args.audio.resolve(), output_path=args.output.resolve())
    print(json.dumps(result), flush=True)


if __name__ == "__main__":
    main()
