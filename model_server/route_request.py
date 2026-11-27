"""What the model server takes from one request, for the function of its route to answer."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class RouteRequest:
    path: str                                                 # the URL's path, without its query: `/v1/videos/abc`
    query: str                                                # the URL's query: `wait=1`; "" for none
    content_type: str                                         # the `Content-Type` header; "" for none
    body: bytes                                               # the request's bytes; empty for a GET
