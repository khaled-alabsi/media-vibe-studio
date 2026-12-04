"""Lay a filter over a finished scene video, the way the Studio's "Old screen" switch asks for it.

`old_screen` draws the scene as an old tube television shows it: scanlines, a little colour bleed and glow, a fine grille,
darker corners and a touch of noise. It works on the video file, so a scene of any template takes it the same way.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import config

NO_FILTER = ""                                              # the scene is left as drawn
OLD_SCREEN = "old_screen"
FILTER_OFF = "off"                                          # a scene that stays plain whatever the project's filter is
SCREEN_FILTERS = (NO_FILTER, OLD_SCREEN)
FILTER_SCRIPT = config.PLAYBOOK_ROOT / "renderer_web" / "old_screen_filter.mjs"
FILTER_TIMEOUT_SECONDS = 3600                               # about 0.03 s a frame at 1920 x 1080 on a Mac's graphics chip, 0.2 s in software: a long scene can take minutes
ERROR_TAIL_LINES = 6


def pick_filter(project_filter: str | None,
                scene_filter: str | None) -> str:
    """Give me the filter one scene is drawn with: its own when it has one (`off` means none), else the project's."""

    chosen_filter = scene_filter or project_filter or NO_FILTER

    return NO_FILTER if chosen_filter == FILTER_OFF else chosen_filter


def apply_filter(filter_name: str,
                 video_path: Path,
                 quality: str = "full") -> None:
    """Draw the filter over the video file in place; `quality` is `full` for the video and `preview` for the fast preview."""

    if filter_name not in SCREEN_FILTERS:
        raise ValueError(f"the screen filter {filter_name!r} is not one of {SCREEN_FILTERS}")
    if filter_name == NO_FILTER:
        return
    filtered_path = video_path.with_name(f"{video_path.stem}.filtered.mp4")
    completed = subprocess.run(["node", str(FILTER_SCRIPT), "--input", str(video_path), "--output", str(filtered_path),
                                "--quality", quality],
                               capture_output=True,
                               text=True,
                               timeout=FILTER_TIMEOUT_SECONDS,
                               cwd=config.PLAYBOOK_ROOT)
    if completed.returncode != 0 or not filtered_path.is_file():
        error_tail = "\n".join((completed.stdout + completed.stderr).strip().splitlines()[-ERROR_TAIL_LINES:])
        raise RuntimeError(f"the old-screen filter could not be laid over {video_path.name}: {error_tail}")
    filtered_path.replace(video_path)
