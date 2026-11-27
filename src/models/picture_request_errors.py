"""Why a request for a picture cannot be served."""

from __future__ import annotations


class PictureRequestRefusedError(ValueError):
    """The request for a picture is missing a field or holds a value no image model takes; the message names the field."""
