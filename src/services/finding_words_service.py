"""What a program can see in the English words of a video about a finding: no year said for any of its events, a "years later" in the
place of a date, and a first sentence about the people who tested in the place of the thing they found."""

from __future__ import annotations

import re

_TENS = "twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety"
_TEENS = "ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen"
_ONES = "one|two|three|four|five|six|seven|eight|nine"
# a year as the voice says it ("nineteen forty-six", "twenty fifteen", "nineteen hundred and two", "two thousand seven"), or in digits
SPOKEN_YEAR = re.compile(rf"\b(?:(?:fifteen|sixteen|seventeen|eighteen|nineteen|twenty) (?:hundred\b(?! (?:thousand|million))|oh (?:{_ONES})\b|(?:{_TEENS}|{_TENS})\b)"
                         rf"|two thousand (?:and )?(?:{_ONES}|{_TEENS})\b(?! (?:hundred|thousand|million))|(?:1[5-9]|20)\d\d\b)", re.I)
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
