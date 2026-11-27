"""What the model server answers one request with."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class RouteReply:
    status: int                                               # the HTTP status
    content_type: str                                         # `application/json`, `audio/wav`
    body: bytes                                               # the answer's bytes
