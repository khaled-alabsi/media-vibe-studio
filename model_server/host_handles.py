"""What this machine can do for the server: one function per kind of model, set only for a kind the server serves. A kind
left out has no route, and `GET /v1/models` does not list it."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

import numpy as np
from PIL import Image

from models.picture_request import PictureRequest
from models.speech_request import SpeechRequest


@dataclass(frozen=True)
class HostHandles:
    speech_engine_name_list: list[str] = field(default_factory=list)          # the voices that can speak
    speak: Callable[[SpeechRequest], tuple[np.ndarray, int]] | None = None    # samples and their rate for one animation
    transcribe: Callable[[bytes, str], str] | None = None                      # recording and language ("" finds it) to words
    transcription_model_name: str = ""                                         # what `GET /v1/models` calls the transcriber
    picture_model_name_list: list[str] = field(default_factory=list)          # the image models that can draw
    draw_picture: Callable[[PictureRequest], Image.Image] | None = None       # one picture for a request
    cut_out: Callable[[Image.Image, bool], Image.Image | None] | None = None  # photo and "cropped" to the subject, None for none
    cutout_model_name: str = ""                                                # what `GET /v1/models` calls the cut-out model
    make_clip: Callable[[Path, Path, Path], None] | None = None                # face, narration and where the clip is written
    presenter_model_name: str = ""                                             # what `GET /v1/models` calls the presenter
