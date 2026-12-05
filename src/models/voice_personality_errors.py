"""Why a voice personality could not be used."""

from __future__ import annotations


class VoicePersonalityUnknown(RuntimeError):
    """A project or a run names a personality that has no file in `assets/voice-personalities/`; the message names it and lists
    the ones there are."""
