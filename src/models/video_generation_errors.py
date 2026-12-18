"""What goes wrong when a video model makes a shot, or the voice is split from a song."""

from __future__ import annotations


class VideoNotMadeError(RuntimeError):
    """A video model gave no shot: Wan2GP is not set up, the weights are missing, its program ended with an error or ran
    out of time, or it wrote no clip. The model server answers a job with this message as `failed`."""


class VoiceNotSplitError(RuntimeError):
    """The voice split gave no voice: its Python is not named in the settings, the weights are missing, its program ended
    with an error or ran out of time, or it wrote no sound. The model server answers it HTTP 500 with this message."""
