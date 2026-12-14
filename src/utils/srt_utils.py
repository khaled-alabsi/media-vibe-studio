"""Build subtitle cues from timed narration animations and write them as SRT text."""

from __future__ import annotations

import re
import textwrap

LINE_CHARS = 42                                               # the usual subtitle line limit for readable captions
CUE_CHARS = 2 * LINE_CHARS                                    # two lines per cue at most
GERMAN_MONTHS = "Januar|Februar|März|April|Mai|Juni|Juli|August|September|Oktober|November|Dezember"
NOT_IN_GERMAN_DATE = rf"(?!(?<=\d\.)\s+(?:{GERMAN_MONTHS})\b)"  # "12. Dezember": that stop ends no sentence
SPLIT_POINT = re.compile(rf"(?<=[.!?;:,]){NOT_IN_GERMAN_DATE}\s+")  # cues break after punctuation first


def _split_text(text: str) -> list[str]:
    """Cut an animation's text into pieces of at most two subtitle lines, at punctuation where possible."""

    pieces, current = [], ""
    for part in SPLIT_POINT.split(text.strip()):
        candidate = f"{current} {part}".strip()
        if len(candidate) <= CUE_CHARS:
            current = candidate
            continue
        if current:
            pieces.append(current)
        while len(part) > CUE_CHARS:
            cut = part.rfind(" ", 0, CUE_CHARS)
            cut = cut if cut > 0 else CUE_CHARS
            pieces.append(part[:cut].strip())
            part = part[cut:].strip()
        current = part
    if current:
        pieces.append(current)

    return pieces


def build_cues(animations: list[dict],
               offset: float) -> list[dict]:
    """Give me cues for a scene's animations, shifted by the scene's start; a long animation's time is shared by text length."""

    cues = []
    for animation in animations:
        # an animation read in another language than it is spoken in carries the words to show as `subtitle`
        pieces = _split_text(animation.get("subtitle") or animation["text"])
        # a real recording's words are the person's own, in quotation marks from its first cue to its last
        if animation.get("isRecording") and pieces:
            pieces[0] = f"“{pieces[0]}"
            pieces[-1] = f"{pieces[-1]}”"
        total_chars = sum(len(piece) for piece in pieces)
        start = offset + animation["start"]
        span = animation["end"] - animation["start"]
        for piece in pieces:
            end = start + span * len(piece) / total_chars
            cues.append({"start": round(start, 3), "end": round(end, 3), "text": piece})
            start = end

    return cues


def _format_time(seconds: float) -> str:
    milliseconds = int(round(seconds * 1000))
    hours, rest = divmod(milliseconds, 3_600_000)
    minutes, rest = divmod(rest, 60_000)
    secs, millis = divmod(rest, 1000)

    return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"


def render_srt(cues: list[dict]) -> str:
    """Give me the SRT text of the cues, each wrapped to two lines of `LINE_CHARS`."""

    blocks = []
    for number, cue in enumerate(cues, start=1):
        wrapped = "\n".join(textwrap.wrap(cue["text"], width=LINE_CHARS))
        blocks.append(f"{number}\n{_format_time(cue['start'])} --> {_format_time(cue['end'])}\n{wrapped}\n")

    return "\n".join(blocks)
