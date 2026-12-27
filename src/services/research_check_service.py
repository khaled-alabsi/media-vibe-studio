"""What a finished research is missing for a reader who has only its files: an event with no full address of its sources or with no
media part, a link to a file that is not there, a download that is empty or a web page, a file with no row in the index, no
description, or no transcript of its words."""

from __future__ import annotations

import re
from pathlib import Path

NOTE_FILE = "research-note.md"
MEDIA_FOLDER = "media"
INDEX_FILE = "index.md"
DESCRIPTION_ENDING = ".md"
EVENT_HEADING = re.compile(r"^#{2,4} \W*(E\d+)\b", re.M)
ANY_HEADING = re.compile(r"^#{1,4} ", re.M)
ADDRESS = re.compile(r"https?://\S+")
MEDIA_PART = "**Media**"
CHARACTER_HEADING = re.compile(r"^## Who the character is\b", re.M)    # the note of a film or series character
CRITICISM_HEADING = re.compile(r"^## Criticism\b", re.M)
MEDIA_LINK = re.compile(r"\]\((media/[^)\s]+)\)")
FACT_LINE = re.compile(r"^- ", re.M)
SPOKEN_ENDINGS = (".mp4", ".webm", ".ogv", ".mov", ".mp3", ".wav", ".ogg", ".oga", ".flac", ".m4a", ".opus")
TIMED_LINE = re.compile(r"\d{1,2}:\d{2}")
NOBODY_SPEAKS = re.compile(r"nobody speaks|no speech|no words are spoken|no sound", re.I)
MIN_DESCRIPTION_WORDS = 80                                   # fewer cannot stand for a picture nobody sees; a guess
PAGE_OPENINGS = (b"<!doctype html", b"<html")
OPENING_BYTES = 512


def _find_event_faults(note_text: str,
                       research_folder: Path) -> list[str]:
    """Give me what each event's section is missing."""

    heading_list = list(EVENT_HEADING.finditer(note_text))
    if not heading_list:
        return [f"{NOTE_FILE} has no event: each is a section with a heading like `## E1: 1951, Leeds: a birth above a shop`"]
    fault_list: list[str] = []
    for heading in heading_list:
        following = ANY_HEADING.search(note_text, heading.end())
        section = note_text[heading.start():following.start() if following else len(note_text)]
        fact_text, media_mark, media_text = section.partition(MEDIA_PART)
        event = heading.group(1)
        bare_count = sum(1 for line in fact_text.splitlines() if FACT_LINE.match(line) and not ADDRESS.search(line))
        if not ADDRESS.search(fact_text):
            fault_list.append(f"{event}: no fact ends with the full address of its page")
        elif bare_count:
            fault_list.append(f"{event}: {bare_count} facts do not end with the full address of their page")
        if not media_mark:
            fault_list.append(f"{event}: it has no `{MEDIA_PART}` part with the photos, films and sounds that show it")
        fault_list += [f"{event}: it links {link}, which is not there" for link in MEDIA_LINK.findall(media_text)
                       if not (research_folder / link).is_file()]

    return fault_list


def _find_download_fault(file: Path) -> str | None:
    """Give me why this download is no photo, film or sound: it is empty, or it holds the page a site refused it with."""

    with file.open("rb") as opened:
        opening = opened.read(OPENING_BYTES)
    if not opening:
        return f"{file.name}: it is empty: download it again"
    if opening.lstrip().lower().startswith(PAGE_OPENINGS):
        return f"{file.name}: it holds a web page, the site's refusal: download it again"

    return None


def _find_file_faults(media_folder: Path,
                      note_text: str) -> list[str]:
    """Give me what each downloaded file is missing: its place in the note, its row, its description, its transcript."""

    file_list = [path for path in sorted(media_folder.iterdir()) if path.is_file() and path.suffix != DESCRIPTION_ENDING
                 and not path.name.startswith(".")]
    index_file = media_folder / INDEX_FILE
    index_text = index_file.read_text(encoding="utf-8") if index_file.is_file() else ""
    fault_list = [] if index_text else [f"{MEDIA_FOLDER}/{INDEX_FILE} is not there: a row for each file, with where it was found, its author "
                                        "and its licence"]
    row_text = "\n".join(line for line in index_text.splitlines() if line.startswith("|"))
    for file in file_list:
        download_fault = _find_download_fault(file)
        if download_fault:
            fault_list.append(download_fault)
        if f"{MEDIA_FOLDER}/{file.name}" not in note_text:
            fault_list.append(f"{file.name}: no event of {NOTE_FILE} shows it")
        if index_text and file.name not in row_text:
            fault_list.append(f"{file.name}: it has no row in {MEDIA_FOLDER}/{INDEX_FILE}")
        description_file = file.with_name(f"{file.name}{DESCRIPTION_ENDING}")
        if not description_file.is_file():
            fault_list.append(f"{file.name}: it has no description, {description_file.name}")
            continue
        description = description_file.read_text(encoding="utf-8")
        if file.suffix.lower() in SPOKEN_ENDINGS:
            if not TIMED_LINE.search(description) and not NOBODY_SPEAKS.search(description):
                fault_list.append(f"{file.name}: its description has no transcript with time stamps, and does not say that nobody speaks")
        elif len(description.split()) < MIN_DESCRIPTION_WORDS:
            fault_list.append(f"{file.name}: its description has {len(description.split())} words: too few for a model that cannot see it")

    return fault_list


def find_research_faults(research_folder: Path) -> list[str]:
    """Give me everything the research in this folder is missing, one sentence each; none means it is whole."""

    note_file, media_folder = research_folder / NOTE_FILE, research_folder / MEDIA_FOLDER
    if not note_file.is_file():
        return [f"there is no {NOTE_FILE} in {research_folder}"]
    note_text = note_file.read_text(encoding="utf-8")
    fault_list = _find_event_faults(note_text=note_text, research_folder=research_folder)
    if CHARACTER_HEADING.search(note_text) and not CRITICISM_HEADING.search(note_text):
        fault_list.append(f"{NOTE_FILE} is a character's and has no `## Criticism` part: search for criticism as hard as for praise, and "
                          "write it there with who said it, or write that the sources hold none")
    if not media_folder.is_dir():
        return [*fault_list, f"there is no folder {MEDIA_FOLDER}: download every item that is free to use into it"]

    return fault_list + _find_file_faults(media_folder=media_folder, note_text=note_text)
