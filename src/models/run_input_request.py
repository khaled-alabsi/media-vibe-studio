"""What a new run is asked to make, as the command line gave it."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from models import output_kind


@dataclass(frozen=True)
class RunInputRequest:
    topic: str | None                                         # the subject in words, or None for a document
    document: Path | None                                     # the file the video teaches, or None for a topic
    duration_s: float                                         # the asked length in seconds; 0 for an image
    language: str                                             # en or de
    output_file: Path                                         # the MP4, PNG or GIF to write
    is_duration_hard: bool = False                            # `--duration`: plans and scripts are refused for their length
    output_kind: str = output_kind.DEFAULT_OUTPUT_KIND        # video, silent, animation or image
    has_captions: bool = True                                 # a silent video burns each animation's text on the picture
    owner_request: dict | None = None                         # a request folder's sections and pictures; None without one
    video_format: str = "landscape"                           # `--format`: landscape (1920 x 1080) or shorts (1080 x 1920)
    presenter: str = ""                                       # `--presenter` or the default face; "" for none
    is_presenter_given: bool = False                          # `--presenter` named it, so the planner may not change it
    presenter_stage: str = "final"                            # `draft`: her still portrait; `final`: her talking clips
    personality: str = ""                                     # `--personality`: the voice personality that gives each line its mood; "" for none
    longest_s: float = 0.0                                    # the longest the narration may last, from the video's style; 0 for no limit
    shortest_s: float = 0.0                                   # the least the narration must last, from the video's style; 0 for no least
