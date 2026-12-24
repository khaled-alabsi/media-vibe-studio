"""A video made on the command line, brought into the studio: its run folder under `output/` becomes a project of the
user's, with every scene's tool, content, words, moods and actions, and every photo it showed kept in the project's media
with its credit (author, licence, source), so the studio can make the full video again and keep it as a sample.

Run as a script on the studio's machine: `python studio/server/run_import_service.py <run folder> [--owner admin]
[--voice velvet:jane] [--name "..."]`."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import tempfile
from pathlib import Path

import project_store
import repo_paths
from studio_errors import StudioRequestError

INPUT_FILE = "00_input.json"                              # the run's request: its topic, language and request folder
SCRIPT_FILE = "02_script.json"                            # each scene's spoken sentences with their moods
REPORT_FILE = "06_report.json"                            # the finished video's width and height, under media.video
ITEMS_DIR = "items"                                       # each scene's tool, content and actions, one file per scene
RUN_RESOURCES_DIR = "00_resources"                        # the run's copy of the photos it showed
CREDITS_FILE = "README.md"                                # the request's resources folder lists each photo's credit here
RESOURCE_PREFIX = "resource:"                             # how a scene's content names one of the photos
CREDIT_LINE = re.compile(r"^- `([^`]+)` \| (.+)$")        # "- `file.jpg` | what it shows | year | author | licence | URL"
EVENT_EMPTY_VALUES = (None, [], "")                       # an action's fields the run wrote with nothing in them
SILENT_SECONDS = 1.0                                      # an animation the run left without words stays this long
NO_AVATAR = {"shape": "none", "corner": "top-right", "size": "small"}   # a who-is video shows no presenter's face
DEFAULT_OWNER = project_store.FIRST_OWNER
DEFAULT_VOICE = "velvet:jane"                             # the narrator voice the owner chose for the who-is videos


def _read_json(path: Path) -> dict:
    if not path.is_file():
        raise StudioRequestError(f"The run folder has no {path.name}, so it is no finished command-line video: {path.parent}")

    return json.loads(path.read_text(encoding="utf-8"))


def _read_credit_dict(run_input: dict) -> dict[str, str]:
    """Give me each photo's credit line from the request's resources README, by file name; none when the run had no request."""

    request_folder = str((run_input.get("request") or {}).get("folder") or "")
    credits_file = Path(request_folder) / "resources" / CREDITS_FILE
    credit_dict = {}
    if request_folder and credits_file.is_file():
        for line in credits_file.read_text(encoding="utf-8-sig").splitlines():
            match = CREDIT_LINE.match(line.strip())
            if match:
                credit_dict[match.group(1)] = match.group(2).strip()

    return credit_dict


def _list_resource_names(value: object) -> set[str]:
    """Give me every photo name (`resource:<file>`) a scene's content holds, at any depth."""

    if isinstance(value, str) and value.startswith(RESOURCE_PREFIX):
        return {value[len(RESOURCE_PREFIX):]}
    if isinstance(value, dict):
        return set().union(*[_list_resource_names(value=inner) for inner in value.values()])
    if isinstance(value, list):
        return set().union(*[_list_resource_names(value=inner) for inner in value])

    return set()


def _rename_resources(value: object,
                      name_dict: dict[str, str]) -> object:
    """Give me the content with every `resource:<file>` changed to the photo's name in the project's media."""

    if isinstance(value, str) and value.startswith(RESOURCE_PREFIX):
        return RESOURCE_PREFIX + name_dict.get(value[len(RESOURCE_PREFIX):], value[len(RESOURCE_PREFIX):])
    if isinstance(value, dict):
        return {key: _rename_resources(value=inner, name_dict=name_dict) for key, inner in value.items()}
    if isinstance(value, list):
        return [_rename_resources(value=inner, name_dict=name_dict) for inner in value]

    return value


def _make_media_name(file_name: str) -> str:
    """Give me the name a photo takes in the project's media: a studio picture's name (`picture-<16 hex>.jpg`), the same
    for the same photo in every project, so a sample keeps it."""

    digest = hashlib.sha256(file_name.encode("utf-8")).hexdigest()[:16]
    extension = "png" if file_name.lower().endswith(".png") else "jpg"

    return f"picture-{digest}.{extension}"


def _build_animation(script_animation: dict,
                     item_animation: dict) -> dict:
    """Give me a studio animation: the run's sentence and mood, and its actions without the fields the run left empty."""

    event_list = []
    for event in item_animation.get("events") or []:
        kept_event = {key: value for key, value in event.items() if value not in EVENT_EMPTY_VALUES}
        event_list.append(kept_event)
    animation = {"words": str(script_animation.get("text") or ""), "mood": script_animation.get("mood") or "calm",
                 "events": event_list}
    if not animation["words"]:
        animation["seconds"] = float(script_animation.get("silentSeconds") or SILENT_SECONDS)

    return animation


def _build_scene(position: int,
                 script_scene: dict,
                 item: dict,
                 name_dict: dict[str, str]) -> dict:
    """Give me one studio scene from the run's script scene and its item, its photos named as the project keeps them."""

    item_animation_dict = {entry["animation"]: entry for entry in item.get("animations") or []}
    animation_list = []
    for number, script_animation in enumerate(script_scene.get("animations") or [], start=1):
        animation_list.append(_build_animation(script_animation=script_animation,
                                               item_animation=item_animation_dict.get(number, {})))
    # the headline the run printed is the scene's title; a scene with none gets its id's words, which the build never prints
    header = str(item.get("header") or "").strip()
    title = header or re.sub(r"^s\d+-", "", script_scene["id"]).replace("-", " ").capitalize()
    data = _rename_resources(value=item.get("web_data") or {}, name_dict=name_dict)
    picture_list = sorted(_list_resource_names(value=data))
    scene = {"id": f"scene-{position}", "title": title, "titleIsDefault": not header, "template": item["template"],
             "avatar": dict(NO_AVATAR), "data": data, "animations": animation_list, "pictures": picture_list}
    if item.get("header_line"):
        scene["titleLine"] = item["header_line"]

    return scene


def _find_kind(run_dir: Path) -> str:
    """Give me `short` when the finished video stands upright, `long` when it lies."""

    video = ((_read_json(path=run_dir / REPORT_FILE).get("media") or {}).get("video") or {})
    if not video.get("width") or not video.get("height"):
        raise StudioRequestError(f"The run's {REPORT_FILE} names no video width and height, so it is unknown whether it is a Short.")

    return "short" if int(video["height"]) > int(video["width"]) else "long"


def import_run_as_project(projects_dir: Path,
                          run_dir: Path,
                          owner: str,
                          voice: str,
                          project_name: str) -> dict:
    """Give me a new project of `owner` made from the finished command-line run in `run_dir`: its scenes, words, moods,
    actions and photos, each photo listed with its credit; the run folder is only read."""

    # 1. The run's request, script and scenes.
    run_input = _read_json(path=run_dir / INPUT_FILE)
    script = _read_json(path=run_dir / SCRIPT_FILE)
    kind = _find_kind(run_dir=run_dir)
    credit_dict = _read_credit_dict(run_input=run_input)
    item_list = [_read_json(path=run_dir / ITEMS_DIR / f"{scene['id']}.json") for scene in script["scenes"]]

    # 2. Each photo the scenes show gets the studio's name for it; a photo the run's copy lacks stops the import by name.
    resource_name_set = set().union(*[_list_resource_names(value=item.get("web_data") or {}) for item in item_list])
    missing_list = sorted(name for name in resource_name_set if not (run_dir / RUN_RESOURCES_DIR / name).is_file())
    if missing_list:
        raise StudioRequestError(f"The run's photos {', '.join(missing_list)} are not in {run_dir / RUN_RESOURCES_DIR}, so "
                                 f"the scenes that show them cannot be brought in.")
    name_dict = {name: _make_media_name(file_name=name) for name in sorted(resource_name_set)}

    # 3. The project: the scenes, and every photo with its credit in the project's picture list.
    scene_list = [_build_scene(position=position, script_scene=script_scene, item=item, name_dict=name_dict)
                  for position, (script_scene, item) in enumerate(zip(script["scenes"], item_list), start=1)]
    picture_list = [{"file": media_name, "prompt": name, "credit": credit_dict.get(name, ""),
                     "url": ""} for name, media_name in name_dict.items()]
    content = {"name": project_name or str(run_input.get("topic") or run_dir.name).split("?")[0][:60],
               "kind": kind, "resolution": project_store.KIND_SETTINGS[kind]["resolution"],
               "language": run_input.get("language") or project_store.DEFAULT_LANGUAGE, "face": "",
               "style": "dark", "voice": voice, "voiceEffect": "", "music": "", "styleColours": {},
               "pictures": picture_list, "importedFrom": run_dir.name, "scenes": scene_list}

    # 4. The photos are copied under their new names into a side folder the new project takes them from.
    with tempfile.TemporaryDirectory() as side_name:
        media_dir = Path(side_name) / "media"
        media_dir.mkdir()
        for name, media_name in name_dict.items():
            shutil.copyfile(run_dir / RUN_RESOURCES_DIR / name, media_dir / media_name)
        project = project_store.create_project_from_content(projects_dir=projects_dir, content=content,
                                                            content_dir=Path(side_name), owner=owner)
    for picture in project["pictures"]:
        picture["url"] = f"api/projects/{project['folder']}/media/{picture['file']}"
    project_store.save_project(projects_dir=projects_dir, folder_name=project["folder"], project=project, user_name=owner)

    return project


def main() -> None:
    parser = argparse.ArgumentParser(description="Bring a finished command-line video into the studio as a project.")
    parser.add_argument("run_dir", type=Path, help="the run folder under output/, such as output/who-is-chuck-norris-v4")
    parser.add_argument("--owner", default=DEFAULT_OWNER, help="the studio user who owns the new project")
    parser.add_argument("--voice", default=DEFAULT_VOICE, help="the narrator voice, such as velvet:jane")
    parser.add_argument("--name", default="", help="the project's name; the run's topic when left out")
    args = parser.parse_args()
    project = import_run_as_project(projects_dir=repo_paths.DEFAULT_PROJECTS_DIR, run_dir=args.run_dir.resolve(),
                                    owner=args.owner, voice=args.voice, project_name=args.name)
    credited_count = sum(1 for picture in project["pictures"] if picture["credit"])
    print(f"project {project['folder']}: {len(project['scenes'])} scenes, {len(project['pictures'])} photos, "
          f"{credited_count} with a credit")


if __name__ == "__main__":
    main()
