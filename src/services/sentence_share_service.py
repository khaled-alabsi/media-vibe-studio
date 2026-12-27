"""Finds the words a script says as another finished video of the same person already says them, so that a viewer who watches both
never hears one sentence twice. The finished videos are the Studio's samples (constitution rule 39)."""

from __future__ import annotations

import json
import re
from pathlib import Path

from services import picture_share_service

# "Who is", "Who was", "Who is place, horror:" before the name in a sample's name
NAME_LEAD = re.compile(r"^Who (?:is|was)(?: place)?[^:A-Z]*:?\s*")
PERSON_NAME = re.compile(r"[A-Z][\w'’.-]+(?: [A-Z][\w'’.-]+)+")
QUOTATION = re.compile(r"[\"“][^\"”]*[\"”]")                  # a person's own words are said as they were said, in every video
WORD = re.compile(r"[\w'’]+")
# one name or title: capitalized words, with "of", "the", "and", a hyphen or a colon between them ("Tales of the Sea: The Long Way Home")
NAME = re.compile(r"[A-Z][\w'’]*(?:(?::? |-)(?:(?:of|the|and) )*[A-Z][\w'’]*)+")
QUOTATION_BREAK = "|"                                         # no run of words goes on across a quotation taken out
# "the star of the matrix" has 5 words; a year or a magazine's name with its little words has 4 at most
MIN_SHARED_WORDS = 5


def _split_words(line: str) -> list[str]:
    """Give me the narrator's words of one line in small letters, with a break where a quotation stood."""

    part_list = QUOTATION.sub(f" {QUOTATION_BREAK} ", line).lower().split(QUOTATION_BREAK)

    return f" {QUOTATION_BREAK} ".join(" ".join(WORD.findall(part)) for part in part_list).split()


def _list_runs(word_list: list[str]) -> set[str]:
    """Give me every run of `MIN_SHARED_WORDS` words of the line."""

    run_list = [word_list[start:start + MIN_SHARED_WORDS] for start in range(len(word_list) - MIN_SHARED_WORDS + 1)]

    return {" ".join(run) for run in run_list if QUOTATION_BREAK not in run}


def _list_name_runs(line: str) -> set[str]:
    """Give me the runs of words that stand wholly inside one name or title of the line, which every video may say."""

    run_set: set[str] = set()
    for name in NAME.findall(line):
        run_set |= _list_runs(WORD.findall(name.lower()))

    return run_set


def _find_longest_shared_run(word_list: list[str],
                             said_run_set: set[str]) -> str:
    """Give me the longest stretch of the line whose words all stand in runs the other videos say, or "" when there is none."""

    longest: list[str] = []
    start = None
    for place in range(len(word_list) - MIN_SHARED_WORDS + 2):
        if " ".join(word_list[place:place + MIN_SHARED_WORDS]) in said_run_set:
            start = place if start is None else start
        elif start is not None:
            stretch = word_list[start:place - 1 + MIN_SHARED_WORDS]
            longest = max(longest, stretch, key=len)
            start = None

    return " ".join(longest)


def _find_person(sample_name: str) -> str:
    """Give me the person's or place's name a sample's name opens on, or "" when it opens on none."""

    name = PERSON_NAME.match(NAME_LEAD.sub("", sample_name))

    return name.group() if name else ""


def list_narrator_lines(script: dict) -> list[str]:
    """Give me the lines the narrator speaks in a script.json of video-playbooks; a line heard from a recording is left out."""

    return [line["words"] for scene in script["scenes"] for line in scene.get("lines") or []
            if line.get("words") and not line.get("recording")]


def find_shared_sentences(line_list: list[str],
                          sample_folder: Path) -> list[str]:
    """Give me one sentence for each spoken line that another finished video of the same person says too, with those videos' names.
    A version of the same video (another voice, other subtitles) is left out."""

    script_text = " ".join(line_list)
    script_word_set = picture_share_service.list_words({"scenes": [{"animations": [{"words": line} for line in line_list]}]})
    said_dict: dict[str, set[str]] = {}
    for sample_file in sorted(sample_folder.glob(f"*/{picture_share_service.PROJECT_FILE}")):
        sample = json.loads(sample_file.read_text(encoding="utf-8"))
        person = _find_person(str(sample.get("name") or ""))
        if not person or person not in script_text:
            continue
        if picture_share_service.is_same_video(word_set=script_word_set, other_word_set=picture_share_service.list_words(sample)):
            continue
        for scene in sample.get("scenes") or []:
            for animation in scene.get("animations") or []:
                for run in _list_runs(_split_words(str(animation.get("words") or ""))):
                    said_dict.setdefault(run, set()).add(str(sample["name"]))
    fault_list = []
    for number, line in enumerate(line_list, start=1):
        word_list = _split_words(line)
        said_run_set = set(said_dict) - _list_name_runs(line)
        shared = _find_longest_shared_run(word_list=word_list, said_run_set=said_run_set)
        if shared:
            video_set = set().union(*(said_dict[run] for run in _list_runs(shared.split())))
            fault_list.append(f"spoken line {number} says \"{shared}\" as {len(video_set)} finished video(s) of the same person do "
                              f"({'; '.join(sorted(video_set))}): say it with other words, or tell another fact of the person "
                              f"(constitution rule 35): {line!r}")

    return fault_list
