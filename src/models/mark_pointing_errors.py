"""Why the model server could not name a place for the words of a mark."""

from __future__ import annotations


class MarkPointingError(RuntimeError):
    """The model server answered, but its answer gives no place for the words: `cause` says so in one sentence."""

    def __init__(self,
                 cause: str) -> None:
        super().__init__(cause)
        self.cause = cause
