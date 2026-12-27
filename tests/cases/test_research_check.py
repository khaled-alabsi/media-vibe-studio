"""`mvs check-research`: a finished research read as a worker gets it, with only its files."""

import argparse
import contextlib
import io
import tempfile
from pathlib import Path

from support import harness

from cli import research_check_command

NOTE = """# Ann Lee

## E1: 1951, Leeds: a birth above a shop

- She was born above a shop. https://paper.example/birth

**Media**

- ![1951-leeds.jpg](media/1951-leeds.jpg) The shop. [Its description](media/1951-leeds.jpg.md) https://archive.example/shop

## E2: 1998, London: a talk on the radio

- She spoke for an hour. https://radio.example/talk

**Media**

- [1998-radio.mp3](media/1998-radio.mp3) Her voice. https://radio.example/talk
"""
INDEX = "| File | Found at |\n| --- | --- |\n| 1951-leeds.jpg | https://archive.example/shop |\n| 1998-radio.mp3 | https://radio.example/talk |\n"


def _check(note: str = NOTE,
           changed_dict: dict[str, str | None] | None = None) -> tuple[int, str]:
    """Give me the command's exit code and what it prints, for a whole research with some files changed or left out."""

    file_dict = {"research-note.md": note, "media/index.md": INDEX, "media/1951-leeds.jpg": "a photo", "media/1998-radio.mp3": "a sound",
                 "media/1951-leeds.jpg.md": "A brick shop with a green door. " * 14,
                 "media/1998-radio.mp3.md": "Ann Lee on the radio.\n\n- [01:01 to 01:15] I left.", **(changed_dict or {})}
    with tempfile.TemporaryDirectory() as folder, contextlib.redirect_stdout(io.StringIO()) as printed:
        for name, text in file_dict.items():
            path = Path(folder) / name
            path.parent.mkdir(exist_ok=True)
            if text is not None:
                path.write_text(text, encoding="utf-8")
        exit_code = research_check_command.cmd_check_research(argparse.Namespace(folder=Path(folder)))

    return exit_code, printed.getvalue()


def test_a_research_with_sources_media_descriptions_and_a_transcript_is_whole():
    exit_code, printed = _check()

    harness.check("a whole research exits 0", exit_code == 0, printed)


def test_a_characters_note_without_criticism_is_named_defect():
    # Defect: a character's research was finished with praise alone, and nothing asked whether criticism had been searched.
    # Fix: a note that says who the character is holds a `## Criticism` part, with the criticism or that the sources hold none.
    note = NOTE.replace("# Ann Lee", "# Ann Lee\n\n## Who the character is\n\n- A baker. https://paper.example/series")
    exit_code, printed = _check(note=note)

    harness.check("a character's note with no criticism exits 1", exit_code == 1 and "## Criticism" in printed, printed)
    exit_code, printed = _check(note=f"{note}\n## Criticism\n\n- The sources searched hold none.\n")
    harness.check("with its criticism part it is whole", exit_code == 0, printed)


def test_an_event_without_a_full_source_or_its_media_is_named_defect():
    # Defect: a finished research wrote "same page" for its sources and named no photo at any event, and nothing sent it back.
    # Fix: the check names each event whose facts have no full address and each event with no media part.
    note = NOTE.replace("She was born above a shop. https://paper.example/birth", "She was born above a shop. (same page)")
    exit_code, printed = _check(note=note.replace("**Media**\n\n- [1998", "- [1998"))

    harness.check("a research with a bare source exits 1", exit_code == 1, printed)
    harness.check("the event with no address is named", "E1: no fact ends with the full address of its page" in printed, printed)
    harness.check("the event with no media part is named", "E2: it has no `**Media**` part" in printed, printed)


def test_a_file_a_model_without_eyes_cannot_use_is_named_defect():
    # Defect: a research was a list of links: no index, no description of a photo, no words of a recording.
    # Fix: the check names each file with no row, a description too thin to stand for it, and a recording with no transcript.
    exit_code, printed = _check(changed_dict={"media/index.md": INDEX.replace("1998-radio.mp3", "another.mp3"),
                                              "media/1951-leeds.jpg.md": "A shop.",
                                              "media/1998-radio.mp3.md": "Ann Lee on the radio."})

    harness.check("a research with unusable files exits 1", exit_code == 1, printed)
    harness.check("the file with no row is named", "1998-radio.mp3: it has no row in media/index.md" in printed, printed)
    harness.check("the thin description is named", "1951-leeds.jpg: its description has 2 words" in printed, printed)
    harness.check("the missing transcript is named", "1998-radio.mp3: its description has no transcript with time stamps" in printed, printed)


def test_a_refusal_page_or_an_empty_file_saved_as_a_photo_is_named_defect():
    # Defect: a site refused two downloads, its refusal page was saved as a photo, and the check called the research whole.
    # Fix: the check opens each file and names one that holds a web page, or nothing.
    page_exit_code, page_printed = _check(changed_dict={"media/1951-leeds.jpg": "\n<!DOCTYPE html>\n<html lang=\"en\">Too many requests"})
    empty_exit_code, empty_printed = _check(changed_dict={"media/1998-radio.mp3": ""})

    harness.check("a research with a page for a photo exits 1", page_exit_code == 1, page_printed)
    harness.check("the page is named", "1951-leeds.jpg: it holds a web page, the site's refusal: download it again" in page_printed, page_printed)
    harness.check("a research with an empty file exits 1", empty_exit_code == 1, empty_printed)
    harness.check("the empty file is named", "1998-radio.mp3: it is empty: download it again" in empty_printed, empty_printed)


def test_a_link_to_a_file_that_is_not_there_and_a_missing_index_are_named():
    _, printed = _check(changed_dict={"media/1951-leeds.jpg": None, "media/index.md": None, "media/1998-radio.mp3.md": None})

    harness.check("the dead link is named", "E1: it links media/1951-leeds.jpg, which is not there" in printed, printed)
    harness.check("the missing index is named", "media/index.md is not there" in printed, printed)
    harness.check("the missing description is named", "1998-radio.mp3: it has no description, 1998-radio.mp3.md" in printed, printed)
