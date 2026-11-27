"""Phase 3 with no voice: every animation's start and end laid out by a rule, in the shape a spoken narration's timing has."""

from __future__ import annotations

import config
from models import output_kind

TIMED_BY = {output_kind.SILENT: "reading time",               # the timing file's `timedBy`, by the run's kind
            output_kind.ANIMATION: "asked length",
            output_kind.IMAGE: "fixed animation"}


def _calculate_animation_seconds(animations: list[dict],
                            language: str,
                            kind: str,
                            duration_s: float) -> list[float]:
    """Give me each animation's length: its reading time (silent), its even share of the asked length (animation), or a
    fixed time (image)."""

    kinds = config.settings.output_kinds
    narration = config.settings.narration
    if kind == output_kind.SILENT:
        chars_per_second = narration.chars_per_second[language]
        return [max(kinds.min_caption_animation_s, len(animation["text"]) / chars_per_second) for animation in animations]
    if kind == output_kind.ANIMATION:
        pauses = kinds.tail_s + (len(animations) - 1) * kinds.animation_gap_s            # tail + (n - 1) x gap
        share = (duration_s - pauses) / len(animations)                              # (D - pauses) / n
        return [max(kinds.min_animation_run_animation_s, share)] * len(animations)

    return [kinds.image_animation_s] * len(animations)


def _time_scene(slug: str,
                animations: list[dict],
                animation_seconds: list[float]) -> dict:
    """Give me one scene's timing: its animations end to end with the no-voice gap between them, and its closing tail."""

    kinds = config.settings.output_kinds
    timed_animations, cursor = [], 0.0
    for index, (animation, seconds) in enumerate(zip(animations, animation_seconds), start=1):
        if index > 1:
            cursor += kinds.animation_gap_s
        timed_animations.append({"index": index, "start": round(cursor, 3), "end": round(cursor + seconds, 3),
                            "seconds": round(seconds, 3), "words": len(animation["text"].split()), "text": animation["text"],
                            "cue": animation["cue"]})
        cursor += seconds
    duration = cursor + kinds.tail_s                          # the scene lasts its animations, their gaps and its tail

    return {"slug": slug, "duration": round(duration, 3), "animations": timed_animations}


def time_script_without_voice(script: dict,
                              language: str,
                              kind: str,
                              duration_s: float) -> dict:
    """Give me phase 3's file for a run with no voice: every scene's animations timed by the kind's rule, in script order."""

    scenes = []
    for scene in script["scenes"]:
        animation_seconds = _calculate_animation_seconds(scene["animations"], language, kind, duration_s)
        scenes.append(_time_scene(scene["id"], scene["animations"], animation_seconds))
    total = round(sum(scene["duration"] for scene in scenes), 3)

    return {"schemaVersion": 1, "language": language, "voice": output_kind.NO_VOICE, "timedBy": TIMED_BY[kind],
            "totalSeconds": total, "scenes": scenes}
