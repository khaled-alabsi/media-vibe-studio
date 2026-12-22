"""Why a recording was not written down as text."""

from __future__ import annotations


class TranscriptionRefusedError(ValueError):
    """The recording cannot be written down as sent (empty, too long, no sound in it, or not a sound at all); the message
    says what to do about it."""


class TranscriptionHostError(RuntimeError):
    """No voice-to-text server is named in the settings, or the named one did not answer; the message says which."""
