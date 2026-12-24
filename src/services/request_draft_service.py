"""A drafted request folder: the plan of phases 1, 2 and 4 written into `request.md`'s sections as text the owner edits,
and the library pictures the cast uses copied into `resources/`, for `run --request` to make the video from.

Plain code: the planning is the run's; this module reads its phase files and writes words and copies files.
"""

from __future__ import annotations

import os
import shutil
from pathlib import Path

from models import output_contract
from models import output_kind
from models import request_sections
from models.run_paths import RunPaths
from models.validation_report import ValidationReport
from services import animation_timing_service
from services import phase_file_service
from services import picture_source_service
from services import request_folder_service
from services import run_input_service
from utils import request_markdown_utils

DRAFT_NOTE = """\
The program drafted every section below from the idea, without drawing anything: it planned the scenes, wrote the
words and chose each scene's template and the cast. Change what you want and leave the rest; a section you empty is
decided again by the program. The pictures in `resources/` are the library pictures the cast uses: replace a file with
your own picture under the same name, or name another one in the Director section.
"""
# the library kinds whose file is copied into `resources/`; an `icon:` or a `photo:` stays named as it is
LIBRARY_PREFIXES = (picture_source_service.OBJECT_PREFIX, picture_source_service.PROP_PREFIX)
ROLE_NAMES = {"intro": "Introduction", "agenda": "Agenda", "summary": "Closing summary"}  # a body scene has none
VOICE_NAMES = {"female": "a woman's voice", "male": "a man's voice"}
CALM_MOOD = "calm"                                            # the mood an animation has unless the script says another
NARRATOR = "narrator"                                         # the speaker an animation has unless a character says it

__all__ = ["write_reading_timing", "copy_library_pictures", "keep_earlier_request", "write_draft_request",
           "build_plan_sections", "build_direction_sections", "write_request_sections"]


def _write_whole(file: Path,
                 text: str) -> None:
    """Write the file beside itself and then replace it, so a killed run never leaves the owner's request half written."""

    half_written = file.with_name(f"{file.name}.part")
    half_written.write_text(text, encoding="utf-8")
    os.replace(half_written, file)


def _render_section(key: str,
                    body: str) -> str:
    """Give me one section as `new-request` writes it: its heading, its hint for the owner, then the text."""

    heading = request_sections.SECTION_HEADINGS[key]
    hint = request_sections.SECTION_HINTS[key]
    text = f"## {heading}\n\n<!-- {hint} -->\n"
    if body:
        text += f"\n{body}\n"

    return text


def _build_video_section(run_input: dict,
                         outline: dict) -> str:
    field_dict = {request_sections.IDEA_LABEL: run_input["topic"],
                  request_sections.AUDIENCE_LABEL: outline.get("audience", ""),
                  request_sections.LENGTH_LABEL: f"{float(run_input['durationSeconds']):.0f}",
                  request_sections.LANGUAGE_LABEL: run_input["language"]}

    return "\n".join(f"{label}: {field_dict[label]}" for label in request_sections.VIDEO_LABELS)


def _build_opening_line(introduction: dict) -> str:
    """Give me how the introduction opens, in one line: its question, the viewer's situation, its promise, its
    picture."""

    part_list = []
    if introduction.get("question"):
        part_list.append(f"It asks: \"{introduction['question']}\"")
    if introduction.get("situation"):
        part_list.append(f"The viewer's situation: {introduction['situation'].rstrip('.')}.")
    if introduction.get("promise"):
        part_list.append(f"It promises: {introduction['promise'].rstrip('.')}.")
    if introduction.get("opening_image"):
        part_list.append(f"It opens on: {introduction['opening_image'].rstrip('.')}.")

    return " ".join(part_list)


def _build_planner_section(outline: dict) -> str:
    """Give me the title, what the viewer takes away and the scenes in order, each with its length and goal."""

    # 1. the video's title and what the viewer takes away
    line_list = [f"Title: {outline['title']}"]
    if outline.get("learningGoals"):
        line_list += ["", "The viewer takes away:"] + [f"- {goal}" for goal in outline["learningGoals"]]

    # 2. one numbered line per scene, with the introduction's opening, the agenda's stops and a scene's new terms
    number_by_slug = {item["slug"]: number for number, item in enumerate(outline["items"], start=1)}
    line_list += ["", "The scenes, in this order:"]
    for number, item in enumerate(outline["items"], start=1):
        role_name = ROLE_NAMES.get(item["role"], "")
        lead = f"{role_name}, \"{item['title']}\"" if role_name else f"\"{item['title']}\""
        line_list.append(f"{number}. {lead} (about {float(item['targetSeconds']):.0f} s): {item['goal']}")
        if item["role"] == "intro" and outline.get("introduction"):
            line_list.append(f"   {_build_opening_line(outline['introduction'])}")
        if item["role"] == "agenda" and outline.get("agenda"):
            stop_list = [f"{stop['label']} (scene "
                         + ", ".join(str(number_by_slug[slug]) for slug in stop["scenes"] if slug in number_by_slug)
                         + ")" for stop in outline["agenda"]["stops"]]
            line_list.append(f"   Its stops: {'; '.join(stop_list)}")
        if item.get("keyTerms"):
            line_list.append(f"   New terms: {', '.join(item['keyTerms'])}")

    return "\n".join(line_list)


def _build_animation_line(number: int,
                     animation: dict,
                     name_by_id: dict[str, str]) -> str:
    """Give me one animation as the owner reads it: who says it when not the narrator, its words, its mood when not calm,
    its new term, and what the screen shows."""

    speaker = animation.get("speaker") or NARRATOR
    line = f"{number}. "
    if speaker != NARRATOR:
        line += f"{name_by_id.get(speaker, speaker)}: "
    line += animation["text"]
    if (animation.get("mood") or CALM_MOOD) != CALM_MOOD:
        line += f" [said {animation['mood']}]"
    if animation.get("term"):
        line += f" [new term: {animation['term']}]"
    if animation.get("cue"):
        line += f" (screen: {animation['cue']})"

    return line


def _build_script_section(outline: dict,
                          script: dict) -> str:
    """Give me the characters besides the narrator, then every scene's words, one numbered line per animation."""

    character_list = script.get("characters") or []
    name_by_id = {character["id"]: character["name"] for character in character_list}
    line_list = []
    if character_list:
        voice_list = [f"{character['name']} ({VOICE_NAMES.get(character['voice'], character['voice'])})"
                      for character in character_list]
        line_list += [f"Characters besides the narrator: {', '.join(voice_list)}.", ""]
    line_list.append("The words of every scene, one numbered line per animation; after `screen:`, what the screen shows "
                     "while it is said.")
    animations_by_slug = {scene["id"]: scene["animations"] for scene in script["scenes"]}
    for number, item in enumerate(outline["items"], start=1):
        line_list += ["", f"### Scene {number}: {item['title']}", ""]
        for animation_number, animation in enumerate(animations_by_slug.get(item["slug"], []), start=1):
            line_list.append(_build_animation_line(animation_number, animation, name_by_id))

    return "\n".join(line_list)


def _find_shown_look(member: dict,
                     picture_dict: dict[str, str]) -> str:
    """Give me the picture a cast member is drawn with, as a name the director reads: its copy in `resources/`, the
    casting worker's look, its icon, or the picture its `stands_for` names; "" with none."""

    if member["id"] in picture_dict:
        return picture_source_service.RESOURCE_PREFIX + picture_dict[member["id"]]
    if "look" in member:
        return member["look"]
    if member.get("icon"):
        return picture_source_service.ICON_PREFIX + member["icon"]
    stands_for = str(member.get("stands_for") or "").strip()

    return stands_for if picture_source_service.is_picture_name(stands_for) else ""


def _build_director_section(outline: dict,
                            direction: dict,
                            picture_dict: dict[str, str]) -> str:
    """Give me the look, the music, the cast with each member's picture, and each scene's template."""

    line_list = [f"Look: {direction.get('style', '')}", f"Music: {direction.get('music') or 'none'}"]
    if direction.get("cast"):
        line_list += ["", "The cast, the same in every scene:"]
    for member in direction.get("cast", []):
        stands_for = str(member.get("stands_for") or "").strip()
        line = f"- {member['label']}"
        if stands_for and not picture_source_service.is_picture_name(stands_for):
            line += f": {stands_for}"
        line += f"; colour {member['style']}, shape {member['shape']}"
        look = _find_shown_look(member, picture_dict)
        line += f"; its picture {look}" if look else "; no picture, shown by its name"
        line_list.append(line)
    template_by_slug = {scene["id"]: scene["template"] for scene in direction["scenes"]}
    line_list += ["", "The template of each scene:"]
    for number, item in enumerate(outline["items"], start=1):
        line_list.append(f"{number}. {item['title']}: {template_by_slug.get(item['slug'], item['kind'])}")

    return "\n".join(line_list)


def _build_designer_section(outline: dict,
                            direction: dict) -> str:
    """Give me scene by scene what each animation shows: what changes, and which cast members are on screen."""

    label_by_id = {member["id"]: member["label"] for member in direction.get("cast", [])}
    scene_by_slug = {scene["id"]: scene for scene in direction["scenes"]}
    line_list = ["What each scene shows, one numbered line per animation."]
    for number, item in enumerate(outline["items"], start=1):
        scene = scene_by_slug.get(item["slug"])
        if scene is None:
            continue
        line_list += ["", f"### Scene {number}: {item['title']} ({scene['template']})", ""]
        for shot in scene["shots"]:
            line = f"{shot['animation']}. {shot['action']}"
            if shot.get("on_screen"):
                line += f"; on screen: {', '.join(label_by_id.get(cast_id, cast_id) for cast_id in shot['on_screen'])}"
            line_list.append(line)

    return "\n".join(line_list)


def _find_library_look(member: dict) -> str:
    """Give me the cast member's library picture (`object:` or `prop:`): the casting worker's look when it
    judged one, else the picture its `stands_for` names; "" with none."""

    look = member["look"] if "look" in member else str(member.get("stands_for") or "").strip()

    return look if look.startswith(LIBRARY_PREFIXES) else ""


def write_reading_timing(paths: RunPaths) -> Path:
    """Write phase 3's file with no voice: every animation timed by its reading time, which is all the director needs."""

    script = phase_file_service.read_phase_file(paths, output_contract.PHASE_NUMBERS["script"])
    run_input = run_input_service.read_run_input(paths.output_root)
    timing = animation_timing_service.time_script_without_voice(script=script,
                                                           language=run_input["language"],
                                                           kind=output_kind.SILENT,
                                                           duration_s=float(run_input["durationSeconds"]))

    return phase_file_service.write_phase_file(paths, output_contract.PHASE_NUMBERS["narrate"], timing)


def copy_library_pictures(cast_list: list[dict],
                          resources_dir: Path) -> tuple[dict[str, str], list[str]]:
    """Copy each cast member's library picture into `resources/` as `<cast id>.png`; give me the file name by cast id
    and the pictures' credits. A thing the library does not hold is left named as it is: no image model runs here. A
    file of that name already there is the owner's (a picture put in place of an earlier draft's) and is kept."""

    picture_dict: dict[str, str] = {}
    credit_list: list[str] = []
    for member in cast_list:
        look = _find_library_look(member)
        if not look:
            continue
        words = look[len(picture_source_service.OBJECT_PREFIX):].strip()
        if look.startswith(picture_source_service.OBJECT_PREFIX) and picture_source_service.find_object_path(words) is None:
            continue
        member_credit_list: list[str] = []
        report = ValidationReport(subject=member["id"])
        path = picture_source_service.resolve_look(source=look, report=report, credit_list=member_credit_list)
        if path is None or Path(path).suffix.lower() not in request_sections.RESOURCE_SUFFIXES:
            continue
        name = f"{member['id']}{Path(path).suffix.lower()}"
        if not (resources_dir / name).exists():
            shutil.copyfile(path, resources_dir / name)
        picture_dict[member["id"]] = name
        credit_list += [credit for credit in member_credit_list if credit not in credit_list]

    return picture_dict, credit_list


def keep_earlier_request(folder: Path) -> Path | None:
    """Move a `request.md` already in the folder to the first free `request.before-draft*.md`, and give me where it
    went; None when there was none."""

    request_file = folder / request_sections.REQUEST_FILE
    if not request_file.is_file():
        return None
    kept = folder / f"{request_sections.BEFORE_DRAFT_STEM}.md"
    number = 1
    while kept.exists():
        number += 1
        kept = folder / f"{request_sections.BEFORE_DRAFT_STEM}-{number}.md"
    request_file.replace(kept)

    return kept


def write_draft_request(folder: Path,
                        paths: RunPaths,
                        run_flags: str,
                        picture_dict: dict[str, str],
                        credit_list: list[str]) -> Path:
    """Write `request.md` from the draft run's outline, script and direction, every section as text the owner edits;
    `run_flags` are the run line's flags (`--format shorts`) the command at its top carries."""

    # 1. the planned phases and what the run was asked
    outline = phase_file_service.read_phase_file(paths, output_contract.PHASE_NUMBERS["enumerate"])
    script = phase_file_service.read_phase_file(paths, output_contract.PHASE_NUMBERS["script"])
    direction = phase_file_service.read_phase_file(paths, output_contract.PHASE_NUMBERS["direct"])
    run_input = run_input_service.read_run_input(paths.output_root)

    # 2. each section's text, in the order the workers run
    notes = ""
    if credit_list:
        notes = "The pictures in `resources/` come from the program's own library: " + "; ".join(credit_list) + "."
    body_dict = {request_sections.VIDEO: _build_video_section(run_input, outline),
                 request_sections.PLANNER: _build_planner_section(outline),
                 request_sections.SCRIPTWRITER: _build_script_section(outline, script),
                 request_sections.DIRECTOR: _build_director_section(outline, direction, picture_dict),
                 request_sections.SCENE_DESIGNER: _build_designer_section(outline, direction),
                 request_sections.NOTES: notes}
    intro = request_folder_service.TEMPLATE_INTRO.format(folder=folder, name=folder.name, run_flags=run_flags)
    block_list = [intro, DRAFT_NOTE] + [_render_section(key, body_dict[key])
                                         for key in request_sections.SECTION_HEADINGS]

    # 3. the file
    request_file = folder / request_sections.REQUEST_FILE
    _write_whole(request_file, "\n".join(block_list))

    return request_file


def build_plan_sections(paths: RunPaths,
                        video_text: str) -> dict[str, str]:
    """Give me the plan of phases 1 and 2 as the owner edits it, by section key: the video section (`video_text`, the
    request's own, with the planner's audience written in), the planner's and the scriptwriter's."""

    outline = phase_file_service.read_phase_file(paths, output_contract.PHASE_NUMBERS["enumerate"])
    script = phase_file_service.read_phase_file(paths, output_contract.PHASE_NUMBERS["script"])
    field_dict = request_markdown_utils.parse_video_fields(video_text)
    field_dict[request_sections.AUDIENCE_LABEL] = outline.get("audience", "")
    video_body = "\n".join(f"{label}: {field_dict[label]}" for label in request_sections.VIDEO_LABELS)

    return {request_sections.VIDEO: video_body,
            request_sections.PLANNER: _build_planner_section(outline),
            request_sections.SCRIPTWRITER: _build_script_section(outline, script)}


def build_direction_sections(paths: RunPaths,
                             picture_dict: dict[str, str]) -> dict[str, str]:
    """Give me the direction of phase 4 as the owner edits it, by section key: the director's (each copied library
    picture named by its file in `resources/`, `picture_dict` by cast id) and the scene designer's."""

    outline = phase_file_service.read_phase_file(paths, output_contract.PHASE_NUMBERS["enumerate"])
    direction = phase_file_service.read_phase_file(paths, output_contract.PHASE_NUMBERS["direct"])

    return {request_sections.DIRECTOR: _build_director_section(outline, direction, picture_dict),
            request_sections.SCENE_DESIGNER: _build_designer_section(outline, direction)}


def write_request_sections(folder: Path,
                           body_dict: dict[str, str]) -> Path:
    """Write the sections `body_dict` names into the folder's `request.md`, each under its heading and hint, and keep
    every other section and the text above the first heading as they are."""

    request_file = folder / request_sections.REQUEST_FILE
    text = request_file.read_text(encoding="utf-8")
    first_heading = request_markdown_utils.SECTION_HEADING.search(text)
    intro = text[:first_heading.start()].rstrip("\n") + "\n" if first_heading else text
    kept_dict = request_markdown_utils.split_sections(text)
    block_list = [intro] + [_render_section(key, body_dict[key] if key in body_dict else kept_dict[key])
                            for key in request_sections.SECTION_HEADINGS]
    _write_whole(request_file, "\n".join(block_list))

    return request_file
