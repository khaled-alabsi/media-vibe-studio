"""What goes wrong when a music clip is planned or rendered."""

from __future__ import annotations


class MusicClipSpecError(ValueError):
    """The clip's spec is wrong or names a file that is not there; the message lists every problem in plain words."""


class MusicClipRenderError(RuntimeError):
    """The renderer ended with an error or wrote no clip; the message holds its last words."""
