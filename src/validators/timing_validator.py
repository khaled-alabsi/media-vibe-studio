"""Validate phase 3's narration timing in `03_timing.json` against the script. A pure function over bytes on disk."""

from __future__ import annotations

import re
from pathlib import Path

import config
from models import output_contract
from models import output_kind
from models import video_format
from models.validation_report import ValidationReport
from services import video_format_service
from utils import json_store_utils

MIN_ANIMATION_SECONDS = 0.3                                        # a spoken animation shorter than this was cut or is empty
MIN_CHARS_PER_SECOND = 9.0                                    # half the slowest measured voice: a stall or added silence
MIN_CHECKED_CHARS = 40                                        # an animation shorter than this is never refused for being slow
MAX_CHARS_PER_SECOND = 32.0                                   # well past the fastest measured (20.4): words were skipped
SENTENCE_END_PATTERN = re.compile(r"[.!?]\s+\S")             # a sentence ends and another follows in the same animation


def _measure_spoken_pace(text: str,
                         seconds: float,
                         hold_s: float,
                         language: str) -> float:
    """Give me the characters a second the voice spoke: an English text with its numbers as the voice says them ("72.6" is
    "seventy-two point six"), over the animation's length less its hold and the pauses between its sentences. A Short's
    opening of six short sentences and a line full of speeds were refused as too slow, though the voice was right: the
    0.55 s after each sentence and the numbers' spoken words counted against it."""

    from services import pocket_english_speech_service   # the voice's own number words; loaded only for English

    spoken = pocket_english_speech_service.build_spoken_text(text=text) if language == "en" else text
    sentence_gaps_s = len(SENTENCE_END_PATTERN.findall(text)) * config.settings.narration.sentence_gap_s

    return len(spoken) / max(seconds - hold_s - sentence_gaps_s, 0.01)

def validate_timing_file(paths) -> ValidationReport:
    """Judge the timing on disk: every script animation spoken, at a believable pace, in order, with its files present."""

    report = ValidationReport(subject=output_contract.TIMING_FILE)
    for code in ("C_MISSING", "TIMING_SCENES", "TIMING_ANIMATION", "TIMING_PACE", "TIMING_ORDER", "TIMING_SHORTS_LENGTH",
                 "TIMING_STYLE_LENGTH", "TIMING_STYLE_SHORT"):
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
    input_path = root / output_contract.INPUT_FILE
    run_input = json_store_utils.read_json(input_path) if input_path.is_file() else {}
    language = run_input.get("language") or "en"
    # the platform's own limit, not a wish: a tall video as long as the Shorts limit is no Short, and a voice that spoke it
    # cannot be sped up here; the script is written again shorter
    limit_s = config.settings.video.shorts_max_seconds
    narration_limit_s = limit_s - video_format.ENDING_HOLD_S      # the finished video holds its last picture after the narration
    if is_spoken and video_format_service.read_format(run_input) == video_format.SHORTS and timing["totalSeconds"] >= narration_limit_s:
        report.add("TIMING_SHORTS_LENGTH", f"the narration of this Short lasts {timing['totalSeconds']:.1f} s, and the video holds its last "
                                           f"picture {video_format.ENDING_HOLD_S:.1f} s longer; a Short is under {limit_s:.0f} s",
                   fix="go back to phase 2: write the script again with fewer words (the script's own check names the most that "
                       f"fit), so the narration lasts under {narration_limit_s:.1f} s; never speed the voice up")
    # the video's style names the longest it may last (a 15-minute style), which the Studio writes into the run's input
    longest_s = float(run_input.get("longestSeconds") or 0.0)
    if is_spoken and longest_s and timing["totalSeconds"] > longest_s:
        report.add("TIMING_STYLE_LENGTH", f"the narration lasts {timing['totalSeconds']:.0f} s; the video's style allows at "
                                          f"most {longest_s:.0f} s",
                   fix="go back to phase 2: cut the script (drop the events that mean least, keep every outcome and "
                       f"quotation), so the narration lasts under {longest_s:.0f} s; never speed the voice up")
    # and the least it must last (a long style's 13 minutes), so a narration too short is sent back before the drawing
    shortest_s = float(run_input.get("shortestSeconds") or 0.0)
    if is_spoken and shortest_s and timing["totalSeconds"] < shortest_s:
        report.add("TIMING_STYLE_SHORT", f"the narration lasts {timing['totalSeconds']:.0f} s; the video's style asks for at "
                                         f"least {shortest_s:.0f} s",
                   fix="go back to phase 2: add events of the story told in detail from the research, so the narration "
                       f"lasts at least {shortest_s:.0f} s; never slow the voice down")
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
            pace = _measure_spoken_pace(text=animation["text"], seconds=animation["seconds"], hold_s=hold_s,
                                        language=language)
            # a short animation ("Phase One is the outline.", 25 characters) is slow by its fixed lead-in and pause alone:
            # round 13's script was refused for four of them at 8.4 to 8.7 characters a second; only an animation long enough
            # for a stall to show is judged for being slow
            is_too_slow = pace < MIN_CHARS_PER_SECOND and len(animation["text"]) >= MIN_CHECKED_CHARS
            # a person's own recording keeps that person's pace, laughter and pauses included: only the narrator's voice is
            # judged for skipped words or a stall
            is_narrator_voice = not script_animation.get("recording")
            if is_spoken and is_narrator_voice and (is_too_slow or pace > MAX_CHARS_PER_SECOND):
                report.add("TIMING_PACE", f"`{slug}` animation {animation['index']} runs at {pace:.1f} characters/s",
                           fix="too slow: the animation holds digits or signs that take long to say (\"1,383,319\"); "
                               "spell them out in words and write the script again. Too fast: the voice skipped "
                               "words")
            if animation["start"] <= previous_end:
                report.add("TIMING_ORDER", f"`{slug}` animation {animation['index']} starts before the last one ended",
                           fix="this is a playbook bug: phase 3 lays animations end to end")
            previous_end = animation["end"]

    return report
