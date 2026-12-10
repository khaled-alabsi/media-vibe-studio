"""Make new music from a description with MusicGen small (Meta, `facebook/musicgen-small`; code MIT, weights CC BY-NC
4.0): the host side of `POST /v1/audio/music`, run by `mvs serve-models`. The music is new, made for the request, so a
video can have music in the spirit of a film or a play without copying its music.

The model makes at most 30 seconds at once, and that is the longest piece it gives: a video loops it under its voice.
Started again from the end of its own music, it ran for over 15 minutes, so it is never asked to carry a piece on.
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
                                 does="Makes up to 30 seconds of new background music from a description of its style "
                                      "and mood; 30 seconds of music in 40 seconds on the owner's Mac's graphics chip",
                                 full_name="MusicGen small (300 million parameters)", maker="Meta AI",
                                 licence="CC BY-NC 4.0 (the weights, non-commercial use only); MIT (the code)")
MAX_SECONDS = 30.0                            # the most the model makes at once
TOKENS_PER_SECOND = 50                        # the model writes 50 sound tokens a second
EXTRA_TOKEN_COUNT = 10                        # it gives a little less than asked (9.9 s for 10 s): ask 0.2 s more, then cut
PEAK_LEVEL = 0.9                              # the loudest sample of the music, as a share of full scale


@functools.cache
def _load_model(device: str) -> tuple[object, object]:
    # host side only: transformers and torch come with the model server's requirements; loaded once and kept
    transformers = importlib.import_module("transformers")
    processor = transformers.AutoProcessor.from_pretrained(MUSICGEN_MODEL.repository, local_files_only=True)
    model = transformers.MusicgenForConditionalGeneration.from_pretrained(MUSICGEN_MODEL.repository,
                                                                          local_files_only=True).to(device)

    return processor, model


def make_music(description: str,
               seconds: float,
               device: str = "cpu") -> tuple[np.ndarray, int]:
    """Give me `seconds` of new music that fits `description`, made on `device` (a Mac's graphics chip, `mps`, makes 30 s
    in 40 s), and its sample rate; ValueError when `description` is empty or `seconds` is not above 0 and at most
    `MAX_SECONDS`."""

    if not description.strip():
        raise ValueError("the description of the music is empty")
    if not 0 < seconds <= MAX_SECONDS:
        raise ValueError(f"seconds must be above 0 and at most {MAX_SECONDS:g}, not {seconds:g}")
    torch = importlib.import_module("torch")
    processor, model = _load_model(device=device)
    rate = model.config.audio_encoder.sampling_rate
    wanted_count = int(seconds * rate)

    # 1. a little more music than asked, in one piece
    inputs = processor(text=[description], padding=True, return_tensors="pt")
    token_count = int(seconds * TOKENS_PER_SECOND) + EXTRA_TOKEN_COUNT
    with torch.no_grad():
        audio = model.generate(**inputs.to(device), max_new_tokens=token_count)
    samples = audio[0, 0].float().cpu().numpy()

    # 2. cut to the length asked for and bring the loudest sample to the same level every time
    samples = samples[:wanted_count]
    peak = max(1e-6, float(np.abs(samples).max()))

    return (samples / peak * PEAK_LEVEL).astype(np.float32), rate
