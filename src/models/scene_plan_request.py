"""The director's plan for one scene, as the compile step applies it."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ScenePlanRequest:
    template: str                                             # the template the director chose for this scene
    cast_dict: dict[str, dict]                                # cast id -> {"label", "style", "shape", ...}, the whole video's
    on_screen_dict: dict[int, list[str]]                      # beat number -> the cast ids on screen when that beat ends
    resource_dir: Path | None = None                          # the run's copy of the owner's pictures (`resource:`)
    agenda_stop_list: tuple[str, ...] = ()                    # the planner's stop names, for the agenda scene only
    run_dir: Path | None = None                               # the run's folder: a `hosts` scene reads its beats' audio
    language: str = "en"                                      # the video's: a drawn screen prints its own words in it
