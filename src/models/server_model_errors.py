"""What goes wrong when `mvs setup-model-server` installs a model of the model server, or when a model the server runs
in a process of its own gives nothing usable."""

from __future__ import annotations


class ModelInstallFailedError(RuntimeError):
    """A model's files could not be downloaded: no connection, a repository that refused, or a full disk."""


class MusicNotMadeError(RuntimeError):
    """ACE-Step gave no music: its folder is not named in the settings, its program ended with an error or ran out of time,
    or it wrote no sound. The model server answers it HTTP 500 with this message."""


class SvgNotMadeError(RuntimeError):
    """Unlimited SVG gave no drawing: its script ended without writing one, ran out of time, or wrote a drawing cut off
    before its end. The model server answers it HTTP 500 with this message."""
