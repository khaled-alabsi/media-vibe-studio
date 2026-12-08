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
    request_sections.CREATIVE_WORKER:
        "Pictures the owner gave for this video, which the director may use as a scene's picture or as the face on a quote "
        "card: {names}.",
}

# How each worker is told the owner's screen recordings (an MP4 in `resources/`), by its own job.
CLIP_LINES = {
    request_sections.DIRECTOR_WORKER:
        "Screen recordings the owner gave for this video, which the scene designer plays as they are in a `motion` "
        "scene, where a picture of the same step would stand: {names}.",
    request_sections.SCENE_DESIGNER_WORKER:
        "Screen recordings the owner gave for this video: use one as a `motion` object's `src` exactly as written here, "
        "sized and placed like a picture, and the program plays it inside the object's box from its start for the "
        "scene's time (its last picture stays when the recording is shorter than the scene; when it is longer, give "
        "the object `clip_start`, the second of the recording to begin at, so the scene shows the part its words "
        "talk about): {names}.",
    request_sections.CREATIVE_WORKER:
        "Video clips the owner gave for this video, which the director may play as they are in a `motion` scene, from "
        "any second of the clip: {names}.",
}

# How each worker is told the real voices the owner gave (a sound file in `resources/`).
SOUND_LINES = {
    request_sections.SCRIPTWRITER_WORKER:
        "Recordings of real voices the owner gave for this video: {names}. To let the real person speak, give an "
        "animation `recording` as `resource:<file>@<from>-<to>` (seconds into the file, at most 20 s), and "
        "write as its `text` the exact words heard in that cut, which the owner's sections above give with "
        "their times; the program plays the cut in place of the voice. Use only words the sections give.",
    request_sections.CREATIVE_WORKER:
        "Recordings of real voices the owner gave for this video: {names}. The scriptwriter can let the real person "
        "speak a cut of one of them (at most 20 s) in place of the narrator, when the owner's sections give the words "
        "heard in that cut.",
}

__all__ = ["render_owner_instructions", "OWNER_HEADING"]


def _describe_clips(clip_dict: dict[str, dict]) -> str:
    """The recordings by name with what the worker needs to size and time them: width by height and seconds."""

    return ", ".join(f"`resource:{name}` ({facts['width']} x {facts['height']}, {facts['seconds']} s long)"
                     for name, facts in clip_dict.items())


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
    clip_dict = owner_request.get("clips") or {}
    sound_dict = owner_request.get("sounds") or {}
    picture_name_list = [name for name in owner_request.get("resources") or []
                         if name not in clip_dict and name not in sound_dict]
    if worker in request_sections.RESOURCE_WORKERS and picture_name_list:
        names = ", ".join(f"`resource:{name}`" for name in picture_name_list)
        part_list.append(RESOURCE_LINES[worker].format(names=names))
    if worker in request_sections.RESOURCE_WORKERS and clip_dict:
        part_list.append(CLIP_LINES[worker].format(names=_describe_clips(clip_dict)))
    if worker in request_sections.SOUND_WORKERS and sound_dict:
        sound_names = ", ".join(f"`resource:{name}` ({facts['seconds']} s long)" for name, facts in sound_dict.items())
        part_list.append(SOUND_LINES[worker].format(names=sound_names))
    if not part_list:
        return ""

    return "\n" + OWNER_HEADING + "\n\n" + "\n\n".join(part_list) + "\n"
