"""The short "you are here" returns: before the first scene of each later stop, the agenda's route comes back for a
moment, the stop just finished gets its check and the marker moves on to the next stop.

Each return is rendered from the agenda scene's own accepted timeline, with the program's `step`, so it has the look
and the stops the viewer saw. It is silent and has no words: the assembly puts it between two scenes, and every
scene keeps its narration and its timing.
"""

from __future__ import annotations

import logging
from pathlib import Path

from services import scene_render_service
from utils import json_store_utils

RETURN_SECONDS = 1.8                                          # the route, the check, the marker's move and the light
FADE_OUT_SECONDS = 0.5                                        # every web page fades out in its last half second
# its one animation ends where the page's closing fade begins, as a scene's last animation does: measured at 1.7 s, the return's
# names were already faded out and the layout check saw none
RETURN_ANIMATION_END_S = RETURN_SECONDS - FADE_OUT_SECONDS
RETURN_DIR_NAME = "agenda-returns"                            # inside the assembly's working folder, one per stop


def _find_return_steps(outline: dict) -> dict[str, int]:
    """Give me, for the first scene of each stop after the first, that stop's number: where a return goes, and to
    which stop its marker moves. Nothing when the outline has no agenda."""

    stop_list = (outline.get("agenda") or {}).get("stops") or []
    step_dict = {}
    for number, stop in enumerate(stop_list[1:], start=2):
        if stop.get("scenes"):
            step_dict[stop["scenes"][0]] = number

    return step_dict


def count_returns(outline: dict) -> int:
    """Give me how many returns the video will play: one before the first scene of each later stop, none without an
    agenda scene."""

    has_agenda_scene = any(item.get("role") == "agenda" for item in outline.get("items") or [])
    if not has_agenda_scene:
        return 0

    return len(_find_return_steps(outline))


def render_return(agenda_timeline_path: Path,
                  step: int,
                  return_dir: Path) -> Path:
    """Give me the clip of one return: the agenda scene's timeline with `step`, as long as `RETURN_SECONDS`."""

    timeline = json_store_utils.read_json(agenda_timeline_path)
    returned = {**timeline, "scene": f"{timeline['scene']}-return-{step}", "duration": RETURN_SECONDS,
                "animations": [{"index": 1, "start": 0.0, "end": RETURN_ANIMATION_END_S}], "events": [],
                "data": {**timeline["data"], "step": step}}
    return_dir.mkdir(parents=True, exist_ok=True)
    json_store_utils.write_json(path=return_dir / "timeline.json", payload=returned)
    outcome = scene_render_service.render_scene(timeline_path=return_dir / "timeline.json", scene_dir=return_dir)
    if not outcome["ok"]:
        raise RuntimeError(f"the agenda's return to stop {step} did not render: {outcome['error']}")

    return return_dir / "video.mp4"


def insert_returns(clips: list[dict],
                   outline: dict,
                   work_dir: Path,
                   log: logging.Logger) -> list[dict]:
    """Give me the clips in playing order with a return before the first scene of each later stop. A video whose
    agenda scene became a text card gets none, since there is no route to come back to."""

    agenda_slug = next((item["slug"] for item in outline["items"] if item.get("role") == "agenda"), None)
    step_dict = _find_return_steps(outline)
    if agenda_slug is None or not step_dict:
        return clips
    agenda_clip = next((clip for clip in clips if clip["slug"] == agenda_slug), None)
    if agenda_clip is None or agenda_clip["isFallback"]:
        log.warning(f"  {agenda_slug}: no accepted agenda picture, so the video has no \"you are here\" returns")
        return clips
    agenda_timeline_path = Path(agenda_clip["path"]).parent / "timeline.json"
    placed_list = []
    for clip in clips:
        step = step_dict.get(clip["slug"])
        if step is not None:
            return_path = render_return(agenda_timeline_path=agenda_timeline_path,
                                        step=step,
                                        return_dir=work_dir / RETURN_DIR_NAME / f"stop-{step:02d}")
            placed_list.append({"slug": f"{agenda_slug}-return-{step}", "path": str(return_path), "isFallback": False,
                                "agendaReturn": step})
        placed_list.append(clip)

    return placed_list
