"""The templates of the video styles (`agent-context/styles/examples/<style>/template/`): a project with every scene of the
style, grey cards where the pictures go and sentences that say what each line tells. Every user starts their own project
from one, and the template itself never changes."""

from __future__ import annotations

import json
from pathlib import Path

import project_store
import repo_paths
from studio_errors import StudioRequestError

EXAMPLES_DIR = repo_paths.D2V_DIR / "agent-context" / "styles" / "examples"   # one folder for each style that brings an example or a template
TEMPLATE_DIR_NAME = "template"                            # the template's folder inside its style's folder
NAME_ENDING = ": template"                                # a template's own name ends so; a project made from it does not


def _read_content(template_dir: Path) -> dict:
    """The template's settings and scenes, named as a project made from it is named."""

    content = json.loads((template_dir / project_store.PROJECT_FILE).read_text(encoding="utf-8"))

    return {**content, "name": content["name"].removesuffix(NAME_ENDING)}


def find_template_dir(style_name: str) -> Path:
    """Give me the folder of a style's template. The name comes from the page: it must be one of ours, never a path that
    leaves the styles folder."""

    template_dir = EXAMPLES_DIR / style_name / TEMPLATE_DIR_NAME
    if not project_store.FOLDER_NAME_PATTERN.match(style_name) or not (template_dir / project_store.PROJECT_FILE).is_file():
        raise StudioRequestError("The studio does not know a template by that name. Go back to the start screen and pick one from the row of templates.")

    return template_dir


def list_templates() -> list[dict]:
    """Give me the templates as {styleName, title, kind, sceneCount, firstScene, resolution, style, styleColours}, by title."""

    entry_list = []
    for project_file in EXAMPLES_DIR.glob(f"*/{TEMPLATE_DIR_NAME}/{project_store.PROJECT_FILE}"):
        content = _read_content(template_dir=project_file.parent)
        entry_list.append({"styleName": project_file.parent.parent.name, "title": content["name"], "kind": content["kind"],
                           "sceneCount": len(content["scenes"]), "firstScene": content["scenes"][0], "resolution": content["resolution"],
                           "style": content.get("style") or project_store.DEFAULT_STYLE, "styleColours": content.get("styleColours") or {}})
    entry_list.sort(key=lambda entry: entry["title"].lower())

    return entry_list


def start_from_template(projects_dir: Path,
                        style_name: str,
                        user_name: str) -> dict:
    """Make the user's own project from a style's template, under a name no project has yet, and give it back."""

    template_dir = find_template_dir(style_name=style_name)

    return project_store.create_project_from_content(projects_dir=projects_dir,
                                                     content=_read_content(template_dir=template_dir),
                                                     content_dir=template_dir,
                                                     owner=user_name)
