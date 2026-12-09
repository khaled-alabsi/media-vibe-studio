"""Make new music from a description with MusicGen small (Meta, `facebook/musicgen-small`; code MIT, weights CC BY-NC
4.0): the host side of `POST /v1/audio/music`, run by `mvs serve-models`. The music is new, made for the request, so a
video can have music in the spirit of a film or a play without copying its music.

The model makes at most 30 seconds at once. Longer music is made in pieces: each piece is started from the last
`CONTINUATION_S` seconds of the music so far, so it carries on the same tune, and only its new part is kept.
`mvs setup-model-server` fetches the files into the models folder, and nothing is downloaded when music is asked for.
"""

from __future__ import annotations

import functools
import importlib

import numpy as np

from models.server_model_spec import ServerModelSpec
from services import background_removal_service  # imports config, which points the Hugging Face cache at the models folder

__all__ = ["MAX_SECONDS", "MUSICGEN_MODEL", "make_music"]

MUSICGEN_MODEL = ServerModelSpec(kind="music", name="musicgen-small", repository="facebook/musicgen-small",
                                 file_patterns=("*.json", "model.safetensors", "spiece.model"),
                                 does="Makes new background music from a description of its style and mood; about "
                                      "1 minute for 10 seconds of music on the owner's Mac")
MAX_SECONDS = 300.0                           # the longest music one request may ask for
PIECE_S = 30.0                                # the most the model makes at once
CONTINUATION_S = 10.0                         # how much of the music so far starts each later piece
TOKENS_PER_SECOND = 50                        # the model writes 50 sound tokens a second
PEAK_LEVEL = 0.9                              # the loudest sample of the music, as a share of full scale


@functools.cache
def _load_model(device: str) -> tuple[object, object]:
    # host side only: transformers and torch come with the model server's requirements; loaded once and kept
    transformers = importlib.import_module("transformers")
    processor = transformers.AutoProcessor.from_pretrained(MUSICGEN_MODEL.repository, local_files_only=True)
    model = transformers.MusicgenForConditionalGeneration.from_pretrained(MUSICGEN_MODEL.repository,
                                                                          local_files_only=True).to(device)

    return processor, model


def _make_piece(description: str,
                seconds: float,
                start_samples: np.ndarray | None,
                device: str) -> np.ndarray:
    """Give me `seconds` of new music for `description`, carrying on from `start_samples` when given (they are not in
    what it gives back)."""

    torch = importlib.import_module("torch")
    processor, model = _load_model(device=device)
    rate = model.config.audio_encoder.sampling_rate
    if start_samples is None:
        inputs = processor(text=[description], padding=True, return_tensors="pt")
    else:
        inputs = processor(text=[description], audio=start_samples, sampling_rate=rate, padding=True, return_tensors="pt")
    new_token_count = int(seconds * TOKENS_PER_SECOND)
    with torch.no_grad():
        audio = model.generate(**inputs.to(device), max_new_tokens=new_token_count)
    samples = audio[0, 0].float().cpu().numpy()
    start_count = 0 if start_samples is None else len(start_samples)

    return samples[start_count:]


def make_music(description: str,
               seconds: float,
               device: str = "cpu") -> tuple[np.ndarray, int]:
    """Give me `seconds` of new music that fits `description`, made on `device` (a Mac's graphics chip, `mps`, makes 10 s
    in 14 s; its processor took over 15 minutes for 40 s), and its sample rate; ValueError when `description` is empty or
    `seconds` is not above 0 and at most `MAX_SECONDS`."""

    if not description.strip():
        raise ValueError("the description of the music is empty")
    if not 0 < seconds <= MAX_SECONDS:
        raise ValueError(f"seconds must be above 0 and at most {MAX_SECONDS:g}, not {seconds:g}")
    _, model = _load_model(device=device)
    rate = model.config.audio_encoder.sampling_rate
    wanted_count = int(seconds * rate)

    # 1. the first piece, then pieces that each carry on from the end of the music so far
    samples = _make_piece(description=description, seconds=min(seconds, PIECE_S), start_samples=None, device=device)
    while len(samples) < wanted_count:
        start_samples = samples[-int(CONTINUATION_S * rate):]
        piece_seconds = min(PIECE_S - CONTINUATION_S, (wanted_count - len(samples)) / rate)
        piece = _make_piece(description=description, seconds=piece_seconds, start_samples=start_samples, device=device)
        samples = np.concatenate([samples, piece])

    # 2. cut to the length asked for and bring the loudest sample to the same level every time
    samples = samples[:wanted_count]
    peak = max(1e-6, float(np.abs(samples).max()))

    return (samples / peak * PEAK_LEVEL).astype(np.float32), rate
