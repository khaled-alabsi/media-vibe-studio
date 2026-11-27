"""Why a request for speech cannot be served."""

from __future__ import annotations


class SpeechRequestRefusedError(ValueError):
    """The request for speech is missing a field or holds a value no engine takes; the message names the field."""
