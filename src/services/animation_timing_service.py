"""Phase 3 with no voice: every beat's start and end laid out by a rule, in the shape a spoken narration's timing has."""

from __future__ import annotations

import config
from models import output_kind

TIMED_BY = {output_kind.SILENT: "reading time",               # the timing file's `timedBy`, by the run's kind
            output_kind.ANIMATION: "asked length",
            output_kind.IMAGE: "fixed beat"}


def _calculate_beat_seconds(beats: list[dict],
                            language: str,
                            kind: str,
                            duration_s: float) -> list[float]:
    """Give me each beat's length: its reading time (silent), its even share of the asked length (animation), or a
    fixed time (image)."""

    kinds = config.settings.output_kinds
    narration = config.settings.narration
    if kind == output_kind.SILENT:
        chars_per_second = narration.chars_per_second[language]
        return [max(kinds.min_caption_beat_s, len(beat["text"]) / chars_per_second) for beat in beats]
    if kind == output_kind.ANIMATION:
        pauses = kinds.tail_s + (len(beats) - 1) * kinds.beat_gap_s            # tail + (n - 1) x gap
        share = (duration_s - pauses) / len(beats)                              # (D - pauses) / n
        return [max(kinds.min_animation_beat_s, share)] * len(beats)

    return [kinds.image_beat_s] * len(beats)


def _time_scene(slug: str,
                beats: list[dict],
                beat_seconds: list[float]) -> dict:
    """Give me one scene's timing: its beats end to end with the no-voice gap between them, and its closing tail."""

    kinds = config.settings.output_kinds
    timed_beats, cursor = [], 0.0
    for index, (beat, seconds) in enumerate(zip(beats, beat_seconds), start=1):
        if index > 1:
            cursor += kinds.beat_gap_s
        timed_beats.append({"index": index, "start": round(cursor, 3), "end": round(cursor + seconds, 3),
                            "seconds": round(seconds, 3), "words": len(beat["text"].split()), "text": beat["text"],
                            "cue": beat["cue"]})
        cursor += seconds
    duration = cursor + kinds.tail_s                          # the scene lasts its beats, their gaps and its tail

    return {"slug": slug, "duration": round(duration, 3), "beats": timed_beats}


def time_script_without_voice(script: dict,
                              language: str,
                              kind: str,
                              duration_s: float) -> dict:
    """Give me phase 3's file for a run with no voice: every scene's beats timed by the kind's rule, in script order."""

    scenes = []
    for scene in script["scenes"]:
        beat_seconds = _calculate_beat_seconds(scene["beats"], language, kind, duration_s)
        scenes.append(_time_scene(scene["id"], scene["beats"], beat_seconds))
    total = round(sum(scene["duration"] for scene in scenes), 3)

    return {"schemaVersion": 1, "language": language, "voice": output_kind.NO_VOICE, "timedBy": TIMED_BY[kind],
            "totalSeconds": total, "scenes": scenes}
