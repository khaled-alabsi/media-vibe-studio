"""The owner's own words from a request folder, as one worker's message carries them: that worker's sections, the notes
for every worker, and for the director and the scene designer the owner's pictures by name. Nothing for a run with no
request folder, or a worker whose sections are empty."""

from __future__ import annotations

from models import request_sections

OWNER_HEADING = ("THE OWNER'S INSTRUCTIONS FOR THIS VIDEO\n"
                 "The person this video is made for wrote these for your part of the work. Where they conflict with "
                 "your general rules, follow them; the answer's format and its checks still apply.")
NOTES_TITLE = "Notes for every worker"                        # the notes section, as each worker reads it
# How each worker is told the owner's pictures, by its own job.
RESOURCE_LINES = {
    request_sections.DIRECTOR_WORKER:
        "Pictures the owner gave for this video, which the scene designer draws as they are: {names}. To make one of "
        "them a cast member's picture, write its name as that member's stands_for.",
    request_sections.SCENE_DESIGNER_WORKER:
        "Pictures the owner gave for this video: use one as an object's or a scenery's `src` exactly as written here, "
        "and the program draws the owner's file as it is: {names}.",
}

__all__ = ["render_owner_instructions", "OWNER_HEADING"]


def render_owner_instructions(owner_request: dict | None,
                              worker: str) -> str:
    """Give me the block a worker's message carries for the owner's request: its own sections and the notes under one
    heading, set apart by blank lines; empty when the run has no request or nothing in it is for this worker."""

    if not owner_request:
        return ""
    section_dict = owner_request["sections"]
    part_list = [f"{request_sections.SECTION_HEADINGS[key]}:\n{section_dict[key]}"
                 for key in request_sections.WORKER_SECTIONS[worker] if section_dict.get(key)]
    if section_dict.get(request_sections.NOTES):
        part_list.append(f"{NOTES_TITLE}:\n{section_dict[request_sections.NOTES]}")
    if worker in request_sections.RESOURCE_WORKERS and owner_request.get("resources"):
        names = ", ".join(f"`resource:{name}`" for name in owner_request["resources"])
        part_list.append(RESOURCE_LINES[worker].format(names=names))
    if not part_list:
        return ""

    return "\n" + OWNER_HEADING + "\n\n" + "\n\n".join(part_list) + "\n"
