"""Validate phase 3's narration timing in `03_timing.json` against the script. A pure function over bytes on disk."""

from __future__ import annotations

from pathlib import Path

from models import output_contract
from models import output_kind
from models.validation_report import ValidationReport
from utils import json_store_utils

MIN_ANIMATION_SECONDS = 0.3                                        # a spoken animation shorter than this was cut or is empty
MIN_CHARS_PER_SECOND = 9.0                                    # half the slowest measured voice: a stall or added silence
MIN_CHECKED_CHARS = 40                                        # an animation shorter than this is never refused for being slow
MAX_CHARS_PER_SECOND = 32.0                                   # well past the fastest measured (20.4): words were skipped

def validate_timing_file(paths) -> ValidationReport:
    """Judge the timing on disk: every script animation spoken, at a believable pace, in order, with its files present."""

    report = ValidationReport(subject=output_contract.TIMING_FILE)
    for code in ("C_MISSING", "TIMING_SCENES", "TIMING_ANIMATION", "TIMING_PACE", "TIMING_ORDER"):
        report.mark_ran(code)
    root = Path(paths.output_root)
    timing_path = root / output_contract.TIMING_FILE
    if not timing_path.is_file():
        report.add("C_MISSING", "the narration timing was not written", fix="run phase 3")
        return report
    timing = json_store_utils.read_json(timing_path)
    script = json_store_utils.read_json(root / output_contract.SCRIPT_FILE)
    # a run with no voice has no audio to find and no speaking pace to judge; its animations' order and length still count
    is_spoken = timing.get("voice") != output_kind.NO_VOICE
    scenes_by_slug = {scene["slug"]: scene for scene in timing.get("scenes", [])}
    for script_scene in script["scenes"]:
        slug = script_scene["id"]
        scene = scenes_by_slug.get(slug)
        if scene is None or len(scene["animations"]) != len(script_scene["animations"]):
            report.add("TIMING_SCENES", f"`{slug}` has no timing for every script animation", fix="run phase 3 again")
            continue
        if is_spoken and not (root / scene["audio"]).is_file():
            report.add("C_MISSING", f"`{slug}` audio {scene['audio']} is missing", fix="run phase 3 again")
        previous_end = -1.0
        for animation, script_animation in zip(scene["animations"], script_scene["animations"]):
            is_audio_missing = is_spoken and not (root / animation["audio"]).is_file()
            if animation["seconds"] < MIN_ANIMATION_SECONDS or is_audio_missing:
                report.add("TIMING_ANIMATION", f"`{slug}` animation {animation['index']} lasts {animation['seconds']} s",
                           fix="time the animation again; it is empty, or its audio is missing")
            # a worked step's hold is quiet asked for after its words: a lesson's held animations were refused as too slow
            # because the pause counted as speaking time
            hold_s = min(3.0, max(0.0, float(script_animation.get("hold") or 0.0)))
            pace = len(animation["text"]) / max(animation["seconds"] - hold_s, 0.01)
            # a short animation ("Phase One is the outline.", 25 characters) is slow by its fixed lead-in and pause alone:
            # round 13's script was refused for four of them at 8.4 to 8.7 characters a second; only an animation long enough
            # for a stall to show is judged for being slow
            is_too_slow = pace < MIN_CHARS_PER_SECOND and len(animation["text"]) >= MIN_CHECKED_CHARS
            if is_spoken and (is_too_slow or pace > MAX_CHARS_PER_SECOND):
                report.add("TIMING_PACE", f"`{slug}` animation {animation['index']} runs at {pace:.1f} characters/s",
                           fix="too slow: the animation holds digits or signs that take long to say (\"1,383,319\"); "
                               "spell them out in words and write the script again. Too fast: the voice skipped "
                               "words")
            if animation["start"] <= previous_end:
                report.add("TIMING_ORDER", f"`{slug}` animation {animation['index']} starts before the last one ended",
                           fix="this is a playbook bug: phase 3 lays animations end to end")
            previous_end = animation["end"]

    return report
