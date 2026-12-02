"""The ready-made scenes the studio offers beside its tools: one folder each under `studio/scene_templates/`, holding
`template.json` and the recordings or pictures the scene uses."""

from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

import repo_paths
from studio_errors import StudioRequestError

TEMPLATES_FOLDER = repo_paths.REPO_ROOT / "studio" / "scene_templates"
TEMPLATE_FILE = "template.json"
NAME_MAX_CHARS = 60
MEDIA_DIR_NAME = "media"                                # a project's made and kept files, as in maker_service


def _read_all() -> list[dict]:
    template_list = []
    for template_file in sorted(TEMPLATES_FOLDER.glob(f"*/{TEMPLATE_FILE}")):
        template = json.loads(template_file.read_text(encoding="utf-8"))
        template["folder"] = template_file.parent.name
        template_list.append(template)

    return template_list


def list_scene_templates() -> list[dict]:
    """Give me the ready-made scenes the page offers, the hottest first and equal ones by name. The hot score only
    sorts them: it is never sent to the page."""

    template_list = sorted(_read_all(), key=lambda template: (-float(template.get("hot", 0)), template["name"]))

    return [{"folder": template["folder"], "name": template["name"], "hint": template.get("hint", ""),
             "tool": template["scene"]["template"], "scene": template["scene"], "accent": template.get("accent", ""),
             "music": template.get("music", "")}
            for template in template_list]


def use_scene_template(projects_dir: Path,
                       project_folder: str,
                       template_folder: str,
                       scene_id: str) -> dict:
    """Copy a ready-made scene's files into the project's media folder and give me the scene (with `scene_id`) and the
    pictures it keeps, for the page to put into the project."""

    template = next((candidate for candidate in _read_all() if candidate["folder"] == template_folder), None)
    if template is None:
        raise StudioRequestError("The studio has no ready-made scene by that name. Reload the page and pick one from the list.")
    media_dir = projects_dir / project_folder / MEDIA_DIR_NAME
    media_dir.mkdir(parents=True, exist_ok=True)
    for picture in template.get("pictures", []):
        source = TEMPLATES_FOLDER / template_folder / picture["file"]
        if not (media_dir / picture["file"]).is_file():
            shutil.copyfile(source, media_dir / picture["file"])

    return {"scene": {**template["scene"], "id": scene_id}, "pictures": template.get("pictures", []),
            "accent": template.get("accent", ""), "music": template.get("music", "")}


def save_scene_as_template(projects_dir: Path,
                           project_folder: str,
                           scene: dict,
                           name: str,
                           hint: str,
                           style: str,
                           accent: str,
                           picture_list: list[dict],
                           music: str = "") -> dict:
    """Keep a project's scene as a ready-made scene under `name`, with the look it is drawn in (`style`), the accent
    colour and the music track of the project when it has them, and a copy of the recordings it uses. Its hot score starts at 0. Give me
    the folder it was saved in."""

    name = name.strip()
    if not name or len(name) > NAME_MAX_CHARS:
        raise StudioRequestError(f"Give the ready-made scene a name of 1 to {NAME_MAX_CHARS} letters.")
    base = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "scene"
    folder = base
    count = 2
    while (TEMPLATES_FOLDER / folder).exists():
        folder = f"{base}-{count}"
        count += 1
    media_dir = projects_dir / project_folder / MEDIA_DIR_NAME
    kept_picture_list = []
    for picture in picture_list:
        file_name = Path(str(picture.get("file") or "")).name
        if not file_name or not (media_dir / file_name).is_file():
            raise StudioRequestError(f"The scene uses {file_name or 'a file'} that the project does not hold any more.")
        kept_picture_list.append({"file": file_name, "prompt": str(picture.get("prompt") or file_name)})
    target = TEMPLATES_FOLDER / folder
    target.mkdir(parents=True)
    for picture in kept_picture_list:
        shutil.copyfile(media_dir / picture["file"], target / picture["file"])
    kept_scene = {key: value for key, value in scene.items() if key not in ("id", "titleIsDefault")}
    kept_scene["style"] = style
    template = {"name": name, "hint": hint.strip(), "hot": 0, "scene": kept_scene, "pictures": kept_picture_list}
    if accent:
        template["accent"] = accent
    if music:
        template["music"] = music
    (target / TEMPLATE_FILE).write_text(json.dumps(template, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    return {"folder": folder}
