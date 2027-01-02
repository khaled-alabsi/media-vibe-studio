"""Build subtitle cues from timed narration animations and write them as SRT text."""

from __future__ import annotations

import math
import re
import textwrap

LINE_CHARS = 42                                               # the usual subtitle line limit for readable captions
CUE_CHARS = 80                                                # two lines per cue at most, and one line of a wide video (`subtitle_image_service.WIDE_LINE_CHARS`): a second line there covers the picture's own captions
SHORT_PIECE_CHARS = 20                                        # a cue shorter than this passes before it is read
SHORTEST_ENDED_CUE_S = 0.6                                    # a cue ended early that stands shorter than this only flashes
CUE_PAUSE_S = 0.45                                            # the caption leaves the screen this long between two cues: a
                                                            # pause after each sentence is real in the voice and in the caption
                                                            # (constitution rule 5)
SHORTEST_SPOKEN_CUE_S = 1.0                                   # a cue is never shaved under this long on the screen
JOINING_WORD_CHARS = 3                                       # "and", "the", "of", "der": a word this short belongs to the next one
SENTENCE_ENDS =(".", "!", "?")
QUOTATION_MARKS =("“", "”", "„", "\"", "«", "»")
GERMAN_MONTHS ="Januar|Februar|März|April|Mai|Juni|Juli|August|September|Oktober|November|Dezember"
NOT_IN_GERMAN_DATE = rf"(?!(?<=\d\.)\s+(?:{GERMAN_MONTHS})\b)"  # "12. Dezember": that stop ends no sentence
SPLIT_POINT = re.compile(rf"(?<=[.!?;:,]){NOT_IN_GERMAN_DATE}\s+")  # cues break after punctuation first
SENTENCE_BREAK = re.compile(rf"(?<=[.!?]){NOT_IN_GERMAN_DATE}\s+")  # the space between two sentences
QUOTATION_START = re.compile(r"(?<=[:,])\s+(?=[„“\"«»])")      # the space before somebody's own words


def _find_even_cut(text: str) -> int:
    """Give me the place to end the first piece of a text over the limit, so that all its pieces are about the same length."""

    even_length = len(text) / math.ceil(len(text) / CUE_CHARS)
    # "... a singer's voice. But | monsters made him" and "she told of her mother: „I | had respect" read badly:
    # a sentence's end or a quotation's start near by is the better place
    natural_breaks = [*SENTENCE_BREAK.finditer(text), *QUOTATION_START.finditer(text)]
    natural_places = [found.start() for found in natural_breaks
                      if SHORT_PIECE_CHARS <= found.start() <= CUE_CHARS and len(text) - found.end() >= SHORT_PIECE_CHARS]
    if natural_places:
        return min(natural_places, key=lambda place: abs(place - even_length))
    space_places = [place for place in range(1, CUE_CHARS + 1) if text[place] == " "]
    if not space_places:
        return CUE_CHARS
    # "Romeo and | Juliet" reads badly: a piece ends on a word that joins nothing, which the small words of a language do
    good_places = [place for place in space_places if len(text[:place].split()[-1]) > JOINING_WORD_CHARS]

    return min(good_places or space_places, key=lambda place: abs(place - even_length))


def _split_text(text: str) -> list[str]:
    """Cut an animation's text into pieces of at most two subtitle lines, at punctuation where possible, no piece a lone word."""

    pieces, current = [], ""
    for part in SPLIT_POINT.split(text.strip()):
        candidate = f"{current} {part}".strip()
        if len(candidate) <= CUE_CHARS:
            current = candidate
            continue
        # a few words before or after a comma are gone before they are read: they are cut together with their neighbour
        is_lone_rest = min(len(current), len(part)) < SHORT_PIECE_CHARS and not current.endswith(SENTENCE_ENDS)
        if is_lone_rest:
            part = candidate
        elif current:
            pieces.append(current)
        while len(part) > CUE_CHARS:
            cut = _find_even_cut(text=part)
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
        # a real recording's words are the person's own, in quotation marks from its first cue to its last;
        # words written with their own marks („...“ in German) keep those
        if animation.get("isRecording") and pieces and not pieces[0].startswith(QUOTATION_MARKS):
            pieces[0] = f"“{pieces[0]}"
        if animation.get("isRecording") and pieces and not pieces[-1].endswith(QUOTATION_MARKS):
            pieces[-1] = f"{pieces[-1]}”"
        total_chars = sum(len(piece) for piece in pieces)
        start = offset + animation["start"]
        span = animation["end"] - animation["start"]
        for piece in pieces:
            end = start + span * len(piece) / total_chars
            cues.append({"start": round(start, 3), "end": round(end, 3), "text": piece})
            start = end

    return _leave_cue_pauses(cues)


def _leave_cue_pauses(cues: list[dict]) -> list[dict]:
    """Give me the cues with the screen left empty for `CUE_PAUSE_S` between two of them: the voice already pauses at every
    break a cue ends on, so a caption that runs straight into the next one writes a wall of text over the picture (the
    owner, 2027-01-02: "Crawded [crowded] information start short before this scenes, and keep happening"). The last cue
    keeps its end, so the video's closing words stand until the voice is done. A cue is never shaved under
    `SHORTEST_SPOKEN_CUE_S` on the screen."""

    paused = []
    for number, cue in enumerate(cues):
        end = cue["end"]
        if number + 1 < len(cues):
            next_start = cues[number + 1]["start"]
            # the least time the cue keeps on the screen: its own length, never under the shortest readable one
            least_end = cue["start"] + min(cue["end"] - cue["start"], SHORTEST_SPOKEN_CUE_S)
            end = min(cue["end"], max(next_start - CUE_PAUSE_S, least_end))
        paused.append({**cue, "end": round(end, 3)})

    return paused


def end_cues_at(cues: list[dict],
                end: float) -> list[dict]:
    """Give me the cues up to the second `end`: one that runs past it ends there, and one too short to read by then is left out."""

    ended_cue_list = [{**cue, "end": round(min(cue["end"], end), 3)} for cue in cues]

    return [ended for cue, ended in zip(cues, ended_cue_list)
            if ended["end"] == cue["end"] or ended["end"] - ended["start"] >= SHORTEST_ENDED_CUE_S]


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
