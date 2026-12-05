"""What starts a child server that speaks a model's lines: its command, its environment, its folder and its ready line."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ServerLaunchSettings:
    command: list[str]                                        # the program and its arguments
    environment: dict[str, str]                               # the environment variables it starts with
    working_dir: Path                                         # the folder it starts in
    ready_line: str                                           # the words of its output that say it is up
