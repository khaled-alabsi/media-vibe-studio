"""Every error of Song Studio's server. Each message is a sentence the page can show as it is."""

from __future__ import annotations


class SongStudioError(Exception):
    """A request that cannot be done; the page shows its message."""


class WrongRequestError(SongStudioError):
    """What was sent is not complete or not right."""


class ItemMissingError(SongStudioError):
    """There is no such style, template, song or video (any more)."""


class ProviderAwayError(SongStudioError):
    """The service provider does not answer: its computer is off, asleep or starting."""


class ProviderRefusedError(SongStudioError):
    """The service provider answered with an error."""

    def __init__(self,
                 message: str,
                 status: int) -> None:
        super().__init__(message)
        self.status = status
