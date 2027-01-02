"""What a program can see in the English words of a video about a finding: no year said for any of its events, a "years later" in the
place of a date, a first sentence about the people who tested in the place of the thing they found, and a year no picture shows."""

from __future__ import annotations

import re

_TENS = "twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety"
_TEENS = "ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen"
_ONES = "one|two|three|four|five|six|seven|eight|nine"
# a year as the voice says it ("nineteen forty-six", "twenty fifteen", "nineteen hundred and two", "two thousand seven"), or in digits
SPOKEN_YEAR = re.compile(rf"\b(?:(?:fifteen|sixteen|seventeen|eighteen|nineteen|twenty) (?:hundred\b(?! (?:thousand|million))|oh (?:{_ONES})\b|(?:{_TEENS}|{_TENS})\b)"
                         rf"|two thousand (?:and )?(?:{_ONES}|{_TEENS})\b(?! (?:hundred|thousand|million))|(?:1[5-9]|20)\d\d\b)", re.I)
NUMBER_DICT = {**{word: number for number, word in enumerate(_ONES.split("|"), start=1)},
               **{word: number for number, word in enumerate(_TEENS.split("|"), start=10)},
               **{word: number * 10 for number, word in enumerate(_TENS.split("|"), start=2)}}
DECADE_DICT = {f"{word[:-1]}ies": NUMBER_DICT[word] for word in _TENS.split("|")}
# the same spoken years in their parts, decades too, to write them in digits
YEAR_PARTS = re.compile(rf"\b(?P<century>fifteen|sixteen|seventeen|eighteen|nineteen|twenty) (?:(?P<decade>{'|'.join(DECADE_DICT)})\b"
                        rf"|(?:oh |hundred and )(?P<small>{_ONES})\b|(?:hundred and )?(?P<rest>{_TEENS}|{_TENS})\b(?:-(?P<last>{_ONES})\b)?)"
                        rf"|\btwo thousand (?:and )?(?P<after_two_thousand>{_ONES}|{_TEENS})\b(?! (?:hundred|thousand|million))"
                        r"|\b(?P<digits>(?:1[5-9]|20)\d\d)\b", re.I)
FIELDS_OFF_SCREEN = ("src", "action", "targets", "id")
VAGUE_TIME = re.compile(r"\b(?:(?:some |many |a few )?(?:years|decades|months) later|some time later|recently)\b", re.I)
TESTER_OPENING = re.compile(r"^(?:(?:a|an|the|new|some|two|three|international) )*"
                            r"(?:scientists?|researchers?|experts?|archaeologists?|astronomers?|biologists?|physicists?|mathematicians?|doctors|"
                            r"stud(?:y|ies)|tests?|research|analysis|paper|team)\b", re.I)


def list_faults(line_list: list[str]) -> list[str]:
    """Give me what is wrong with the spoken lines of a video about a finding, one sentence each."""

    fault_list = []
    if line_list and TESTER_OPENING.match(line_list[0]):
        fault_list.append(f"the first sentence {line_list[0]!r} begins with the people or the test behind the finding: open on the strange thing "
                          "itself, as somebody sees it who stands before it, and tell later who tested it")
    if not any(SPOKEN_YEAR.search(line) for line in line_list):
        fault_list.append("the words say no year: say when each important event happened, in the line that tells it first "
                          "(\"In June twenty twenty-six, scientists published a test of the teeth\")")
    vague_line_list = [line for line in line_list if VAGUE_TIME.search(line)]
    fault_list += [f"the line {line!r} says {VAGUE_TIME.search(line).group(0)!r} in the place of a date: say the month and the year, or the year"
                   for line in vague_line_list]

    return fault_list


def _write_year(spoken: re.Match) -> str:
    """Give me a spoken year as a picture writes it: "twenty twenty-six" is 2026, "nineteen seventies" is 1970s."""

    part_dict = {name: (value or "").lower() for name, value in spoken.groupdict().items()}
    if part_dict["digits"]:
        return part_dict["digits"]
    if part_dict["after_two_thousand"]:
        return str(2000 + NUMBER_DICT[part_dict["after_two_thousand"]])
    century_year = NUMBER_DICT[part_dict["century"]] * 100
    if part_dict["decade"]:
        return f"{century_year + DECADE_DICT[part_dict['decade']]}s"
    rest = NUMBER_DICT[part_dict["rest"] or part_dict["small"]] + NUMBER_DICT.get(part_dict["last"], 0)

    return str(century_year + rest)


def _list_written_texts(scene_part: object) -> list[str]:
    """Give me every text of a scene's data and actions; a picture's file name is on no screen."""

    if isinstance(scene_part, dict):
        return [text for name, part in scene_part.items() if name not in FIELDS_OFF_SCREEN for text in _list_written_texts(part)]
    if isinstance(scene_part, list):
        return [text for part in scene_part for text in _list_written_texts(part)]

    return [scene_part] if isinstance(scene_part, str) else []


def list_unwritten_years(scene_list: list[dict]) -> list[str]:
    """Give me one sentence for each year or decade the voice says in a scene whose pictures write it nowhere."""

    fault_list = []
    for scene in scene_list:
        animation_list = scene.get("animations") or []
        event_list = [animation.get("events") or [] for animation in animation_list]
        written = " ".join(_list_written_texts(scene.get("data") or {}) + _list_written_texts(event_list))
        spoken_list = [_write_year(spoken) for animation in animation_list for spoken in YEAR_PARTS.finditer(str(animation.get("words") or ""))]
        fault_list += [f"scene {scene['id']}: the voice says {year} and no picture of the scene shows it: write the date on the picture at that word, "
                       "as the tool's tag or a word on the board"
                       for year in dict.fromkeys(spoken_list) if year not in written]

    return fault_list
