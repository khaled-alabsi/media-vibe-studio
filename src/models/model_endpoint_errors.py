"""Why a model server did not give the program what it asked for."""

from __future__ import annotations


class ModelEndpointError(RuntimeError):
    """A model server's answer was not usable: `url` is the address that was called, `status` the HTTP status it
    answered (None when it never answered), `detail` what it said or why nobody answered."""

    def __init__(self,
                 url: str,
                 status: int | None,
                 detail: str) -> None:
        reached = f"answered HTTP {status}" if status is not None else "did not answer"
        super().__init__(f"{url} {reached}: {detail}")
        self.url = url
        self.status = status
        self.detail = detail
