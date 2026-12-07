"""What goes wrong when `mvs setup-model-server` installs a model of the model server."""

from __future__ import annotations


class ModelInstallFailedError(RuntimeError):
    """A model's files could not be downloaded: no connection, a repository that refused, or a full disk."""
