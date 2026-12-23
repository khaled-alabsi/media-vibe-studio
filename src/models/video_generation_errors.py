"""What goes wrong when a clip of a music video is made on this machine."""

from __future__ import annotations


class VideoNotMadeError(RuntimeError):
    """No clip was made: a clip it is made from cannot be read or holds no frame, or FFmpeg wrote nothing."""
