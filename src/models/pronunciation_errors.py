"""The error a pronunciation list raises when a line of it cannot be used."""

from __future__ import annotations


class PronunciationListError(ValueError):
    """A pronunciation list's file is not a list of lower-case words and their respellings; the message names the file
    and the line."""
