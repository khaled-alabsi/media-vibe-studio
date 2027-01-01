"""The templates of the video styles (`agent-context/styles/examples/<style>/template/`) and of their types
(`agent-context/styles/examples/<style>/types/<type>/template/`): a project with every scene of the style, grey cards
where the pictures go and sentences that say what each line tells. Every user starts their own project from one, which
names the template's style and type, and the template itself never changes."""

from __future__ import annotations

import json
from pathlib import Path

import project_store
import repo_paths
from studio_errors import StudioRequestError

EXAMPLES_DIR = repo_paths.D2V_DIR / "agent-context" / "styles" / "examples"   # one folder for each style that brings an example or a template
TEMPLATE_DIR_NAME = "template"                            # the template's folder inside its style's folder, or inside its type's folder
TYPES_DIR_NAME = "types"                                # a style's folder of its types' templates: types/<type>/template/
NAME_ENDING = ": template"                                # a template's own name ends so; a project made from it does not


def _read_content(template_dir: Path,
                  style_name: str,
                  type_name: str) -> dict:
    """The template's settings and scenes, named as a project made from it is named, and naming the template's style and
    its type (none for the style's own template), which the build reads to check what every video of them keeps."""

    content = json.loads((template_dir / project_store.PROJECT_FILE).read_text(encoding="utf-8"))
    named_content = {key: value for key, value in content.items() if key != "videoType"}
    named_content.update(name=content["name"].removesuffix(NAME_ENDING), videoStyle=style_name)
    if type_name:
        named_content["videoType"] = type_name

    return named_content


def find_template_dir(style_name: str,
                      type_name: str = "") -> Path:
    """Give me the folder of a style's template, or of one of its types' templates. The names come from the page: each
    must be one of ours, never a path that leaves the styles folder."""

    style_dir = EXAMPLES_DIR / style_name
    template_dir = style_dir / TYPES_DIR_NAME / type_name / TEMPLATE_DIR_NAME if type_name else style_dir / TEMPLATE_DIR_NAME
    given_name_list = [name for name in (style_name, type_name) if name]
    is_safe = all(project_store.FOLDER_NAME_PATTERN.match(name) for name in given_name_list)
    if not given_name_list or not is_safe or not (template_dir / project_store.PROJECT_FILE).is_file():
        raise StudioRequestError("The studio does not know a template by that name. Go back to the start screen and pick one from the row of templates.")

    return template_dir


def list_templates() -> list[dict]:
    """Give me the templates of the styles and of their types as {styleName, typeName, title, kind, sceneCount,
    firstScene, resolution, style, styleColours}, by title; `typeName` is "" for a style's own template."""

    style_file_list = [(file, file.parents[1].name, "") for file in EXAMPLES_DIR.glob(f"*/{TEMPLATE_DIR_NAME}/{project_store.PROJECT_FILE}")]
    type_file_list = [(file, file.parents[3].name, file.parents[1].name)
                       for file in EXAMPLES_DIR.glob(f"*/{TYPES_DIR_NAME}/*/{TEMPLATE_DIR_NAME}/{project_store.PROJECT_FILE}")]
    entry_list = []
    for project_file, style_name, type_name in style_file_list + type_file_list:
        content = _read_content(template_dir=project_file.parent, style_name=style_name, type_name=type_name)
        entry_list.append({"styleName": style_name, "typeName": type_name, "title": content["name"], "kind": content["kind"],
                           "sceneCount": len(content["scenes"]), "firstScene": content["scenes"][0], "resolution": content["resolution"],
                           "style": content.get("style") or project_store.DEFAULT_STYLE, "styleColours": content.get("styleColours") or {}})
    entry_list.sort(key=lambda entry: entry["title"].lower())

    return entry_list


def start_from_template(projects_dir: Path,
                        style_name: str,
                        user_name: str,
                        type_name: str = "") -> dict:
    """Make the user's own project from a style's template, or from one of its types' templates, under a name no project
    has yet, and give it back."""

    template_dir = find_template_dir(style_name=style_name, type_name=type_name)
    content = _read_content(template_dir=template_dir, style_name=style_name, type_name=type_name)

    return project_store.create_project_from_content(projects_dir=projects_dir,
                                                     content=content,
                                                     content_dir=template_dir,
                                                     owner=user_name)
