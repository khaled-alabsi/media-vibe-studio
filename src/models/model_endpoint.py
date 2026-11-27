"""One model server the program calls by URL: where it is, which environment variable holds its key, how long to wait."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ModelEndpoint:
    base_url: str                                             # the address up to and including `/v1`
    api_key_env: str                                          # the NAME of the environment variable with the key; "" for none
    timeout_s: int                                            # how long one request may take


@dataclass(frozen=True)
class MultipartFile:
    file_name: str                                            # the name the server sees for the part
    content: bytes                                            # the file's bytes
    media_type: str                                           # `audio/wav`, `image/png`, ...
