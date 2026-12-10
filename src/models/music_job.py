"""One run of a music model's own program: the command that makes the music and where the sound it writes will be."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class MusicJobSpec:
    command: list[str]
    output_path: Path | None                                  # where the program writes its sound; None: it picks the file's name
    environment: dict[str, str]                               # variables the program gets besides the server's own
