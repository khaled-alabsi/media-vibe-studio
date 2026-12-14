"""Where this machine's ffmpeg is, so a program started from a shell whose search path lacks that folder still finds it."""

from __future__ import annotations

import os
import shutil
from pathlib import Path

__all__ = ["FFMPEG_FOLDER_LIST", "add_ffmpeg_folder_to_search_path"]

FFMPEG_FOLDER_LIST = [Path("/opt/homebrew/bin"),  # Homebrew on an Apple Silicon Mac (scripts/setup_environment.py installs it there)
                      Path("/usr/local/bin")]     # Homebrew on an Intel Mac, and a hand install on Linux


def add_ffmpeg_folder_to_search_path() -> Path | None:
    """Give me the folder that holds ffmpeg and ffprobe, put on the search path when it was not; nothing when none does."""

    found_ffmpeg = shutil.which("ffmpeg")
    if found_ffmpeg and shutil.which("ffprobe"):
        return Path(found_ffmpeg).parent

    for folder in FFMPEG_FOLDER_LIST:
        if (folder / "ffmpeg").is_file() and (folder / "ffprobe").is_file():
            os.environ["PATH"] = f"{folder}{os.pathsep}{os.environ.get('PATH', '')}"
            return folder

    return None
