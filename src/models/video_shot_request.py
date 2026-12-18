"""What one video shot of a video model is asked to be: the words, the length, the size and the files it starts from."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class VideoShotRequest:
    model: str                                                # the video model's name in a request's `model` field
    prompt: str                                               # what the shot shows, in words
    negative_prompt: str                                      # what it must not show; empty: the model's own default
    seconds: float                                            # how long the shot lasts
    width: int
    height: int
    seed: int
    reference_path: Path | None = None                        # a picture of the person or thing the shot keeps; None: none
    model_path: Path | None = None                            # a file or folder of the model's weights to use; None: the models folder's
