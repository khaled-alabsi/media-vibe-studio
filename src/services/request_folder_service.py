"""A request folder: the `request.md` and `resources/` that `mvs new-request` writes, and what `run --request`
reads from them and copies into the run folder."""

from __future__ import annotations

import math
import shutil
from pathlib import Path

from models import request_sections
from models.run_errors import BadTarget
from services import media_probe_service
from services import run_input_service
from utils import request_markdown_utils

TEMPLATE_INTRO = """\
# Video request

Write what you want under any heading below, in your own words, and leave the rest empty: an empty section changes
nothing, and the program decides that part as it always does. Each section goes only to the worker it is named for,
in the order they work, and what you write there comes before that worker's general rules. The hints between `<!--`
and `-->` are for you; no worker reads them.

Pictures you want in the video go in `resources/` beside this file, as PNG, JPG or SVG, and screen recordings as MP4.
Name one in the Director or the Scene designer section as `resource:<file name>`, such as `resource:logo.png`; a
recording plays inside its box in a `motion` scene, where a picture would stand.

Make the video, from the `media-vibe-studio` folder:

    mvs run --request {folder}{run_flags} --output output/{name}.mp4
"""
RESOURCES_NOTE = """\
# Your pictures for this video

Put the pictures you want in the video here, as PNG, JPG or SVG files, and screen recordings as MP4 files. In
`../request.md`, name one in the Director or the Scene designer section as `resource:<file name>`, such as
`resource:logo.png` or `resource:checkout-2-pc.mp4`. The program draws your picture as it is and plays your recording
from its start for the scene's time; it keeps a copy with the run, so a later redo of a scene still finds it. Other
files here are not used.
"""


def build_request_template(folder: Path) -> str:
    """Give me the text of a new `request.md`: how to fill it, then each section's heading with its hint."""

    blocks = [TEMPLATE_INTRO.format(folder=folder, name=folder.name, run_flags="")]
    for key, heading in request_sections.SECTION_HEADINGS.items():
        block = f"## {heading}\n\n<!-- {request_sections.SECTION_HINTS[key]} -->\n"
        if key == request_sections.VIDEO:
            block += "\n" + "\n".join(f"{label}:" for label in request_sections.VIDEO_LABELS) + "\n"
        blocks.append(block)

    return "\n".join(blocks)


def write_resources_folder(folder: Path) -> Path:
    """Make the folder's `resources/` with its note when missing, and give me its path."""

    resources_dir = folder / request_sections.RESOURCES_DIR
    resources_dir.mkdir(parents=True, exist_ok=True)
    note = resources_dir / request_sections.RESOURCES_NOTE_FILE
    if not note.is_file():
        note.write_text(RESOURCES_NOTE, encoding="utf-8")

    return resources_dir


def write_request_template(folder: Path) -> bool:
    """Write `request.md` and `resources/` with its note into `folder`; give me False when a `request.md` was already
    there, which is kept as the owner left it."""

    write_resources_folder(folder)
    request_file = folder / request_sections.REQUEST_FILE
    if request_file.is_file():
        return False
    request_file.write_text(build_request_template(folder), encoding="utf-8")

    return True


def _list_folder_files(folder: Path) -> tuple[list[str], dict[str, dict], dict[str, dict], list[str]]:
    """Give me the files in the folder's `resources/` a page can draw (pictures), the facts of each recording by file
    name (its seconds, width and height), the seconds of each sound file by name, and the other files there no worker
    gets. A recording or a sound file ffprobe cannot read is one of those other files."""

    resources_dir = folder / request_sections.RESOURCES_DIR
    if not resources_dir.is_dir():
        return [], {}, {}, []
    picture_list, clip_dict, sound_dict, skipped_list = [], {}, {}, []
    for path in sorted(resources_dir.iterdir()):
        if not path.is_file() or path.name.startswith(".") or path.name == request_sections.RESOURCES_NOTE_FILE:
            continue
        suffix = path.suffix.lower()
        if suffix in request_sections.PICTURE_SUFFIXES:
            picture_list.append(path.name)
        elif suffix in request_sections.CLIP_SUFFIXES:
            facts = media_probe_service.read_clip_facts(path)
            if facts is None:
                skipped_list.append(path.name)
            else:
                clip_dict[path.name] = facts
        elif suffix in request_sections.SOUND_SUFFIXES:
            seconds = media_probe_service.probe_media(path).get("duration") or 0.0
            if seconds > 0:
                sound_dict[path.name] = {"seconds": round(seconds, 2)}
            else:
                skipped_list.append(path.name)
        else:
            skipped_list.append(path.name)

    return picture_list, clip_dict, sound_dict, skipped_list


def _read_length(length_text: str,
                 request_file: Path) -> float | None:
    """The video section's length in seconds, or None when the owner left it empty."""

    if not length_text:
        return None
    try:
        length_s = float(length_text.split()[0])
    except ValueError:
        # carrying on with no length refuses the line below, naming what the owner wrote
        length_s = 0.0
    if not math.isfinite(length_s) or length_s <= 0:
        raise BadTarget(f"{request_file}: \"{request_sections.LENGTH_LABEL}: {length_text}\" is no length; write a "
                        f"number of seconds, such as 90")

    return length_s


def read_request(folder: Path) -> dict:
    """Give me what a request folder asks: the idea, the length and the language when given, every section's text by
    its key, the pictures and recordings in `resources/` (`resources` lists both, `clips` holds each recording's
    seconds, width and height), the files there no worker gets, and its `content.md` as the document the video
    teaches ("" when it has none)."""

    request_file = folder / request_sections.REQUEST_FILE
    if not request_file.is_file():
        raise BadTarget(f"{request_file} is missing: write one with `mvs new-request {folder}`")
    section_dict = request_markdown_utils.split_sections(request_file.read_text(encoding="utf-8"))
    field_dict = request_markdown_utils.parse_video_fields(section_dict[request_sections.VIDEO])
    idea = field_dict[request_sections.IDEA_LABEL]
    if not idea:
        raise BadTarget(f"{request_file}: the section \"## {request_sections.SECTION_HEADINGS[request_sections.VIDEO]}\" "
                        f"has no idea; write what the video is about after \"{request_sections.IDEA_LABEL}:\"")
    language = field_dict[request_sections.LANGUAGE_LABEL].lower() or None
    if language is not None and language not in run_input_service.SUPPORTED_LANGUAGES:
        raise BadTarget(f"{request_file}: \"{request_sections.LANGUAGE_LABEL}: {language}\" is not a language d2v "
                        f"speaks; write one of {', '.join(run_input_service.SUPPORTED_LANGUAGES)}")
    section_dict[request_sections.VIDEO] = request_markdown_utils.render_video_section(field_dict)
    picture_list, clip_dict, sound_dict, skipped_list = _list_folder_files(folder)
    content_file = folder / request_sections.CONTENT_FILE

    return {"folder": str(folder.resolve()), "idea": idea,
            "durationSeconds": _read_length(field_dict[request_sections.LENGTH_LABEL], request_file),
            "language": language, "sections": section_dict,
            "resources": picture_list + list(clip_dict) + list(sound_dict),
            "clips": clip_dict, "sounds": sound_dict, "skippedFiles": skipped_list,
            "document": str(content_file.resolve()) if content_file.is_file() else ""}


def copy_resources(folder: Path,
                   name_list: list[str],
                   output_root: Path) -> None:
    """Copy the named pictures and recordings of the folder's `resources/` into the run folder, where a `resource:` name is drawn
    from, so a resume or a redo of one scene finds them however the folder changed since."""

    target_dir = output_root / request_sections.RUN_RESOURCES_DIR
    target_dir.mkdir(parents=True, exist_ok=True)
    for name in name_list:
        shutil.copyfile(folder / request_sections.RESOURCES_DIR / name, target_dir / name)
