"""Why a voice sample could not be taken from a recording."""

from __future__ import annotations


class VoiceSampleError(RuntimeError):
    """A recording cannot give a voice sample: it is not there, it is not sound, or it holds too little speech. The message
    says which in plain words, for the person who chose the recording."""
