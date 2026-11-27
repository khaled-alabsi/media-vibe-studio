"""`request.md` read as data: the owner's hints taken out, the text under each `## ` heading kept by its section's key,
and the video section's labelled lines (Idea, Audience, Length in seconds, Language)."""

from __future__ import annotations

import re

from models import request_sections
from models.run_errors import BadTarget

HINT = re.compile(r"<!--.*?-->", re.DOTALL)                   # a hint `new-request` wrote for the owner, never sent
SECTION_HEADING = re.compile(r"^##[ \t]+(.+?)[ \t]*$", re.MULTILINE)  # `## Director`; `### Scene 1` stays inside
BLANK_LINES = re.compile(r"\n{3,}")                           # what a removed hint leaves behind
KEY_BY_HEADING = {heading.lower(): key for key, heading in request_sections.SECTION_HEADINGS.items()}
LABEL_BY_WORD = {label.lower(): label for label in request_sections.VIDEO_LABELS}
LABEL_LINE = re.compile(r"^(" + "|".join(re.escape(label) for label in request_sections.VIDEO_LABELS) + r")[ \t]*:(.*)$",
                        re.IGNORECASE)


def _clean_text(text: str) -> str:
    """The text with no space at a line's end and no run of blank lines."""

    lines = [line.rstrip() for line in text.split("\n")]

    return BLANK_LINES.sub("\n\n", "\n".join(lines)).strip()


def split_sections(text: str) -> dict[str, str]:
    """Give me each section's text by its key, the hints taken out; a section `request.md` lacks is empty, and a
    heading no worker reads is refused by name."""

    cleaned = HINT.sub("", text)
    section_dict = {key: "" for key in request_sections.SECTION_HEADINGS}
    match_list = list(SECTION_HEADING.finditer(cleaned))
    seen_keys: set[str] = set()
    for index, match in enumerate(match_list):
        heading = match.group(1)
        key = KEY_BY_HEADING.get(heading.lower())
        known_headings = ", ".join(f"\"## {name}\"" for name in request_sections.SECTION_HEADINGS.values())
        if key is None:
            raise BadTarget(f"{request_sections.REQUEST_FILE} has a section \"## {heading}\" that no worker reads; "
                            f"the sections are {known_headings}")
        if key in seen_keys:
            raise BadTarget(f"{request_sections.REQUEST_FILE} has the section \"## {heading}\" twice; write it once")
        seen_keys.add(key)
        end = match_list[index + 1].start() if index + 1 < len(match_list) else len(cleaned)
        section_dict[key] = _clean_text(cleaned[match.end():end])

    return section_dict


def parse_video_fields(section_text: str) -> dict[str, str]:
    """Give me the video section's value per label; text before the first label is part of the idea."""

    line_dict: dict[str, list[str]] = {label: [] for label in request_sections.VIDEO_LABELS}
    current = request_sections.IDEA_LABEL
    for line in section_text.split("\n"):
        match = LABEL_LINE.match(line.strip())
        if match:
            current = LABEL_BY_WORD[match.group(1).lower()]
            line = match.group(2)
        if line.strip():
            line_dict[current].append(line.strip())

    return {label: "\n".join(lines) for label, lines in line_dict.items()}


def render_video_section(field_dict: dict[str, str]) -> str:
    """Give me the video section as a worker reads it: one line per label the owner filled, in the template's order."""

    filled = [f"{label}: {field_dict[label]}" for label in request_sections.VIDEO_LABELS if field_dict.get(label)]

    return "\n".join(filled)
