"""Where a video plays a recording's own sound, and where its background music is off."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class FilmSoundSegmentSpec:
    """One stretch of a recording's sound: the video's seconds it plays in, and the recording's second it starts from."""

    video_start_s: float                                      # where in the whole video the stretch starts
    video_end_s: float                                        # where in the whole video it ends
    film_file: Path                                           # the recording whose sound plays
    film_start_s: float                                       # the second of the recording the stretch starts from
    speed: float                                              # 1 plays as filmed; 2 reads two seconds of the recording each video second
    level_db: float                                           # the scene's own level, added to the leveling (0 for none)
    fade_in_s: float = 0.0                                    # the sound rises from silent to full over these first seconds (a TV turned up)
    fade_out_s: float = 0.0                                   # and goes down to silent over these last seconds (a TV turned down)


@dataclass(frozen=True)
class FilmSoundPlanSpec:
    """Every stretch of recording sound in a video, and the windows where its background music is off."""

    segment_list: tuple[FilmSoundSegmentSpec, ...]
    quiet_window_list: tuple[tuple[float, float], ...]        # (start second, end second) in the video, the music's fades outside them
