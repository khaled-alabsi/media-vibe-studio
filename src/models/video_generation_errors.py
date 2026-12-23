"""What goes wrong when a video model makes a shot."""

from __future__ import annotations


class VideoNotMadeError(RuntimeError):
    """A video model gave no shot: Wan2GP is not set up, the weights are missing, its program ended with an error or ran
    out of time, or it wrote no clip. The model server answers a job with this message as `failed`."""
