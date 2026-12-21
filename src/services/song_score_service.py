"""Read where the singer rests in a song's score: the ABC score a music model writes beside its song (ACE Music's
`--abc`), with the voice that sings and the instruments as voices of their own. A rest in the singing voice is a place
where no words are sung, even when the voice split from the song still holds sound there (echo, an instrument leaking
in), so the mouth tool closes her mouth there.

`find_vocal_rest_span_list` walks the singing voice's notes and rests in order, gives each its length from the score's
tempo (`Q:`), its note length (`L:`) and its metre (`M:`), and gives back the rests as `(start, end)` seconds.
`find_vocal_note_list` gives the notes she sings with their pitch, so the mouth tool can find how far the score runs
off the song it was written for."""

from __future__ import annotations

import re
from fractions import Fraction
from pathlib import Path

from models.music_clip_errors import MusicClipSpecError

__all__ = ["find_vocal_note_list", "find_vocal_rest_span_list"]

VOCAL_WORD = "vocal"                                          # the singing voice is the one whose name holds this word
PITCH_CLASS_DICT = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
SHARP_ORDER = "FCGDAEB"                                       # the order a key's sharps come in; its flats come in reverse
SHARP_COUNT_DICT = {"C": 0, "G": 1, "D": 2, "A": 3, "E": 4, "B": 5, "F": -1}  # how many sharps each major key has
TOKEN_PATTERN = re.compile(r'"[^"]*"'                         # a chord name over the notes: no time
                           r"|![^!]*!"                        # a decoration: no time
                           r"|(?P<bars>Z)(?P<bar_count>\d*)"  # a rest of whole bars
                           r"|(?P<rest>[zx])(?P<rest_length>\d*/*\d*)"
                           r"|(?P<note>[\^_=]*[A-Ga-g][',]*)(?P<note_length>\d*/*\d*)"
                           r"|\[[^\]]*\](?P<chord_length>\d*/*\d*)"  # notes sung together: one length
                           r"|.")                             # bar lines, ties, spaces and the rest: no time


def _read_fraction(text: str,
                   default: Fraction) -> Fraction:
    """Give me `text` ("1/16", "4/4", "C") as a fraction, or `default` when it holds none."""

    match = re.match(r"\s*(\d+)\s*/\s*(\d+)", text)
    if match:
        return Fraction(int(match.group(1)), int(match.group(2)))
    if text.strip() in ("C", "C|"):
        return Fraction(1)

    return default


def _read_length(text: str) -> Fraction:
    """Give me a note's length in note lengths (`L:` units) from its written length: "" 1, "3" 3, "/" 1/2, "3/2" 3/2."""

    if not text:
        return Fraction(1)
    numerator_text, _, denominator_text = text.partition("/")
    numerator = int(numerator_text) if numerator_text else 1
    if "/" not in text:
        return Fraction(numerator)
    denominator = int(denominator_text) if denominator_text else 2 ** text.count("/")

    return Fraction(numerator, denominator)


def _read_tempo(text: str) -> tuple[Fraction, float]:
    """Give me the beat's note length and the beats a minute from a `Q:` line's text ("1/4=118", or "118")."""

    match = re.match(r"\s*(\d+)\s*/\s*(\d+)\s*=\s*(\d+(?:\.\d+)?)", text)
    if match:
        return Fraction(int(match.group(1)), int(match.group(2))), float(match.group(3))
    match = re.match(r"\s*(\d+(?:\.\d+)?)", text)
    if match:
        return Fraction(1, 4), float(match.group(1))
    raise MusicClipSpecError(f"the score's tempo line Q:{text} holds no tempo")


def _split_voices(score_text: str) -> tuple[dict, dict[str, list[str]]]:
    """Give me the score's header fields (`M`, `L`, `Q`) and each voice's body lines, by the voice's name."""

    header_dict = {}
    body_dict: dict[str, list[str]] = {}
    voice_name = ""
    for raw_line in score_text.splitlines():
        line = raw_line.split("%", 1)[0].strip()
        field = re.match(r"([A-Za-z]):(.*)", line)
        if field and field.group(1) == "V":
            words = field.group(2).split()
            voice_name = words[0] if words else ""
            if 'name="' in field.group(2):
                full_name = re.search(r'name="([^"]*)"', field.group(2)).group(1)
                body_dict.setdefault(voice_name, [])
                header_dict.setdefault("voice_names", {})[voice_name] = full_name
            continue
        if field and field.group(1) in ("M", "L", "Q", "K", "X", "T"):
            header_dict[field.group(1)] = field.group(2)
            continue
        if line:
            body_dict.setdefault(voice_name, []).append(line)

    return header_dict, body_dict


def _find_vocal_voice(header_dict: dict,
                      body_dict: dict[str, list[str]]) -> str:
    """Give me the name of the voice that sings: the one whose name holds "vocal", else the first voice."""

    full_name_dict = header_dict.get("voice_names", {})
    for voice_name in body_dict:
        if VOCAL_WORD in voice_name.lower() or VOCAL_WORD in full_name_dict.get(voice_name, "").lower():
            return voice_name
    named_voice_list = [voice_name for voice_name in body_dict if voice_name]
    if not named_voice_list:
        raise MusicClipSpecError("the score has no voice to read")

    return named_voice_list[0]


def _read_key_steps(key_text: str) -> dict[str, int]:
    """Give me how many half steps the score's key (`K:`, "D#m") moves each note letter: 1 for a sharp, -1 for a flat."""

    step_dict = dict.fromkeys(SHARP_ORDER, 0)
    match = re.match(r"\s*([A-G])([#b]?)(m(?!aj)|min)?", key_text)
    if match is None:
        return step_dict
    sharp_count = SHARP_COUNT_DICT[match.group(1)] + {"#": 7, "b": -7, "": 0}[match.group(2)]
    if match.group(3):
        sharp_count -= 3                                                            # a minor key has 3 sharps fewer
    for index in range(abs(sharp_count)):
        letter = SHARP_ORDER[index % 7] if sharp_count > 0 else SHARP_ORDER[-1 - index % 7]
        step_dict[letter] += 1 if sharp_count > 0 else -1

    return step_dict


def find_vocal_note_list(score_path: Path) -> list[tuple[float, float, int]]:
    """Give me every note the score's singing voice sings, as `(start, end, pitch class)`: seconds from the song's start,
    and 0 for C up to 11 for B."""

    header_dict, body_dict = _split_voices(score_text=score_path.read_text(encoding="utf-8"))
    vocal_name = _find_vocal_voice(header_dict=header_dict, body_dict=body_dict)
    note_length = _read_fraction(text=header_dict.get("L", ""), default=Fraction(1, 8))
    bar_length = _read_fraction(text=header_dict.get("M", ""), default=Fraction(1))
    beat_length, beats_a_minute = _read_tempo(text=header_dict.get("Q", "1/4=120"))
    seconds_a_note = float(note_length / beat_length) * 60.0 / beats_a_minute
    key_step_dict = _read_key_steps(key_text=header_dict.get("K", ""))
    note_list = []
    second = 0.0
    for bar_text in " ".join(body_dict[vocal_name]).split("|"):
        bar_step_dict: dict[str, int] = {}                                          # a sharp or flat holds to its bar's end
        for match in TOKEN_PATTERN.finditer(bar_text):
            pitch_class = None
            if match.group("bars") is not None:
                length = bar_length / note_length * int(match.group("bar_count") or 1)
            elif match.group("rest") is not None:
                length = _read_length(text=match.group("rest_length"))
            elif match.group("note") is not None:
                length = _read_length(text=match.group("note_length"))
                sign_text, letter = re.match(r"([\^_=]*)([A-Ga-g])", match.group("note")).groups()
                if sign_text:
                    bar_step_dict[letter] = sign_text.count("^") - sign_text.count("_")
                step = bar_step_dict.get(letter, key_step_dict[letter.upper()])
                pitch_class = (PITCH_CLASS_DICT[letter.upper()] + step) % 12
            elif match.group("chord_length") is not None:
                length = _read_length(text=match.group("chord_length"))
            else:
                continue
            end = second + float(length) * seconds_a_note
            if pitch_class is not None:
                note_list.append((second, end, pitch_class))
            second = end

    return note_list


def find_vocal_rest_span_list(score_path: Path) -> list[tuple[float, float]]:
    """Give me every stretch where the score's singing voice rests, as `(start, end)` seconds from the song's start."""

    # 1. the score's voices, its note length, metre and tempo
    header_dict, body_dict = _split_voices(score_text=score_path.read_text(encoding="utf-8"))
    vocal_name = _find_vocal_voice(header_dict=header_dict, body_dict=body_dict)
    note_length = _read_fraction(text=header_dict.get("L", ""), default=Fraction(1, 8))
    bar_length = _read_fraction(text=header_dict.get("M", ""), default=Fraction(1))
    beat_length, beats_a_minute = _read_tempo(text=header_dict.get("Q", "1/4=120"))
    seconds_a_note = float(note_length / beat_length) * 60.0 / beats_a_minute       # one L: unit in seconds
    notes_a_bar = bar_length / note_length                                          # L: units in one bar

    # 2. the singing voice's notes and rests in order, each with its start and length, rests joined into stretches
    span_list: list[tuple[float, float]] = []
    second = 0.0
    rest_start = None
    for match in TOKEN_PATTERN.finditer(" ".join(body_dict[vocal_name])):
        if match.group("bars") is not None:
            length = notes_a_bar * (int(match.group("bar_count")) if match.group("bar_count") else 1)
            is_rest = True
        elif match.group("rest") is not None:
            length = _read_length(text=match.group("rest_length"))
            is_rest = True
        elif match.group("note") is not None:
            length = _read_length(text=match.group("note_length"))
            is_rest = False
        elif match.group("chord_length") is not None:
            length = _read_length(text=match.group("chord_length"))
            is_rest = False
        else:
            continue
        if is_rest and rest_start is None:
            rest_start = second
        if not is_rest and rest_start is not None:
            span_list.append((rest_start, second))
            rest_start = None
        second += float(length) * seconds_a_note
    if rest_start is not None:
        span_list.append((rest_start, second))

    return span_list
