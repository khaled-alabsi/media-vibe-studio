"""Judge a rendered scene by the clock the renderer kept: each event should start at its cue and end inside its
animation's narration.

The renderer's scene base writes `animation-times.json` beside the clip (`renderer/play_times.py`): for every animation
the seconds its narration runs, and for every event its cue (the start the timeline placed it at), the second it really
started and the second its motion really ended. A web template's runner writes no such file, and such a scene is not
judged here.
"""

from __future__ import annotations

from pathlib import Path

from models.validation_report import ValidationReport
from utils import json_store_utils

TIMES_FILE = "animation-times.json"                           # beside the clip: each event's cue, real start, real end
OFF_CUE_CODE = "EVENT_OFF_CUE"                                # an event started away from the second it was placed at
PAST_NARRATION_CODE = "EVENT_PAST_NARRATION"                  # an event's motion ended after its animation's narration
LATE_FIX = ("the motions before it were still running, or the animation holds too many events: give the events before "
            "it a shorter `seconds`, or put fewer events into the animation, so each starts at its cue")
EARLY_FIX = ("spread the animation's events further apart with `at`, or put fewer events into the animation, so each "
             "starts at its cue")
PAST_NARRATION_FIX = ("shorten its `seconds`, or start it earlier with `at`, so its motion ends before its animation's "
                      "narration does")


def _name_event(event: dict) -> str:
    """Give me the event as the finding names it: its action, and the parts it acts on when it has any."""

    target_list = [str(target) for target in event["targets"]]
    if not target_list:
        return f"`{event['action']}`"

    return f"`{event['action']}` of {', '.join(target_list)}"


def _add_off_cue_finding(report: ValidationReport,
                         animation: dict,
                         tolerance_s: float) -> None:
    """Add the finding for the event of this animation that started furthest from its cue, when it is past the
    tolerance."""

    offset_list = [(event["start"] - event["cue"], event) for event in animation["events"]]
    if not offset_list:
        return
    offset, event = max(offset_list, key=lambda pair: abs(pair[0]))
    if abs(offset) <= tolerance_s:
        return
    direction = "after" if offset > 0 else "before"
    report.add(OFF_CUE_CODE,
               f"animation {animation['index']}: {_name_event(event)} starts at {event['start']:.2f} s, "
               f"{abs(offset):.2f} s {direction} its cue at {event['cue']:.2f} s (this animation's narration runs "
               f"{animation['narrationStart']:.2f} s to {animation['narrationEnd']:.2f} s)",
               fix=LATE_FIX if offset > 0 else EARLY_FIX,
               is_soft=True)


def _add_past_narration_finding(report: ValidationReport,
                                animation: dict,
                                tolerance_s: float) -> None:
    """Add the finding for the event of this animation that ended furthest past its narration, when it is past the
    tolerance."""

    overrun_list = [(event["end"] - animation["narrationEnd"], event) for event in animation["events"]]
    if not overrun_list:
        return
    overrun, event = max(overrun_list, key=lambda pair: pair[0])
    if overrun <= tolerance_s:
        return
    report.add(PAST_NARRATION_CODE,
               f"animation {animation['index']}: {_name_event(event)} runs until {event['end']:.2f} s, {overrun:.2f} s "
               f"past the end of this animation's narration at {animation['narrationEnd']:.2f} s",
               fix=PAST_NARRATION_FIX,
               is_soft=True)


def add_cue_findings(report: ValidationReport,
                     scene_dir: Path,
                     tolerance_s: float) -> None:
    """Add a finding for each animation that holds an event started more than `tolerance_s` from its cue, and one for
    each that holds an event ending more than `tolerance_s` after its narration; a scene with no times file is not
    judged."""

    times_path = scene_dir / TIMES_FILE
    if not times_path.is_file():
        return
    times = json_store_utils.read_json(times_path)
    report.mark_ran(OFF_CUE_CODE)
    report.mark_ran(PAST_NARRATION_CODE)
    for animation in times["animations"]:
        _add_off_cue_finding(report=report, animation=animation, tolerance_s=tolerance_s)
        _add_past_narration_finding(report=report, animation=animation, tolerance_s=tolerance_s)
