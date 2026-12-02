"""The ready-made scenes the studio offers beside its tools: one folder each under `studio/scene_templates/`, holding
`template.json` and the recordings or pictures the scene uses."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import repo_paths
from studio_errors import StudioRequestError

TEMPLATES_FOLDER = repo_paths.REPO_ROOT / "studio" / "scene_templates"
TEMPLATE_FILE = "template.json"
MEDIA_DIR_NAME = "media"                                  # a project's made and kept files, as in maker_service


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
             "tool": template["scene"]["template"], "scene": template["scene"]} for template in template_list]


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

    return {"scene": {**template["scene"], "id": scene_id}, "pictures": template.get("pictures", [])}
