"""The owner's projects: one folder each, holding `project.json`, which the studio writes as the owner edits."""

from __future__ import annotations

import datetime
import json
import os
import re
import shutil
import sys
import threading
from pathlib import Path

import maker_service
import repo_paths
from studio_errors import StudioAccessError, StudioRequestError

sys.path.insert(0, str(repo_paths.D2V_DIR / "src"))
from utils import retired_names_utils  # noqa: E402  (found through the program's `src/` folder added just above)

PROJECT_FILE = "project.json"                             # the whole project, read and written whole
FOLDER_NAME_PATTERN = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")   # a folder name that is safe on every system
MAX_FOLDER_NAME_CHARS = 60                                # long enough for a title, short enough for any file system
KIND_SETTINGS = {                                         # the two kinds the start screen offers (PLAN.md, section 2)
    "short": {"resolution": [1080, 1920], "avatar": {"shape": "circle", "corner": "top-right", "size": "small"}},
    "long": {"resolution": [1920, 1080], "avatar": {"shape": "circle", "corner": "bottom-right", "size": "small"}},
}
OLD_AVATAR_SHAPE = "box"                                  # the square frame the studio offered once: a face is always a circle now
AVATAR_SHAPE = "circle"                                   # the shape that replaces it in a project saved with the old one
DEFAULT_LANGUAGE = "en"                                   # the language d2v speaks when a request names none
DEFAULT_FACE = "young-woman"                              # d2v's `presenter.defaultFace`, the owner's standing choice
DEFAULT_STYLE = "dark"                                    # d2v's default look
OPENING_TEMPLATE = "chapter"                              # the first scene: a big title with a small label above it
OPENING_LABEL = "Introduction"                            # the small line over the first scene's title
OPENING_TITLE_CHARS = 32                                  # the chapter template's `title` holds at most this many
SHORT_NAME_SUFFIX = " (Short)"                            # a Short made from a video is named "<video's name> (Short)"
SHORT_OWN_KEYS = ("folder", "name", "kind", "owner", "sharedWith", "resolution", "createdAt", "updatedAt", "revision")   # what a Short does not take from its video
OWNERSHIP_KEYS = ("folder", "owner", "sharedWith", "revision", "createdAt", "updatedAt")   # what belongs to one user's copy: a sample keeps none of it, a project made from a sample gets its own
RESOURCE_NAME_IN_TEXT = re.compile(r"resource:([A-Za-z0-9][A-Za-z0-9._-]*)")   # a file of the project's media folder the scenes name, never a path; a clip's `@from-to` is not part of it
MEDIA_NAME_IN_TEXT =re.compile(r"[A-Za-z0-9-]+\.(?:wav|png|jpg|mp4)")   # a made file's name inside a project's text, checked against `maker_service.MEDIA_FILE_PATTERN`
FIRST_OWNER = "admin"                                    # a project made before logins existed belongs to the first user


def _read_clock() -> str:
    return datetime.datetime.now().astimezone().isoformat(timespec="seconds")


def make_folder_name(project_name: str) -> str:
    """Give me the folder name of a project: its name in small letters and digits, words joined by dashes."""

    word_list = re.findall(r"[a-z0-9]+", project_name.lower())
    folder_name = "-".join(word_list)[:MAX_FOLDER_NAME_CHARS].strip("-")
    if not folder_name:
        raise StudioRequestError(f"The project name \"{project_name}\" has no letter or number in it. Type a name with at least one letter or number.")

    return folder_name


def build_opening_scene(project_name: str,
                        kind: str) -> dict:
    """Give me a project's first scene: its name large on a title card, the avatar in the kind's own place."""

    return {"id": "scene-1",
            "title": project_name[:OPENING_TITLE_CHARS],
            "template": OPENING_TEMPLATE,
            "data": {"label": OPENING_LABEL, "title": project_name[:OPENING_TITLE_CHARS]},
            "animations": [{"words": "", "mood": "calm", "events": [{"action": "show", "targets": []}]}],
            "avatar": {**KIND_SETTINGS[kind]["avatar"], "size": "large"}}


def _find_project_file(projects_dir: Path,
                       folder_name: str) -> Path:
    """A folder name comes from the page: it must be one of ours, never a path that leaves the projects folder."""

    if not FOLDER_NAME_PATTERN.match(folder_name):
        raise StudioRequestError("The studio does not know a project by that name. Go back to the project list and open the project from there.")

    return projects_dir / folder_name / PROJECT_FILE


def _load_project_file(project_file: Path) -> dict:
    """Give me a saved project; one copied into its folder by hand (a style's `template/`) takes the folder's name and
    the file's own time of change, which the page writes for every project it makes."""

    project = retired_names_utils.upgrade_retired_names(json.loads(project_file.read_text(encoding="utf-8")))   # a project saved with the old key opens
    changed_at = datetime.datetime.fromtimestamp(project_file.stat().st_mtime).astimezone().isoformat(timespec="seconds")

    return {"updatedAt": changed_at, **project, "folder": project_file.parent.name}


def _read_owner(project: dict) -> str:
    return project.get("owner") or FIRST_OWNER


def _can_open(project: dict,
              user_name: str) -> bool:

    return user_name == _read_owner(project=project) or user_name in project.get("sharedWith", [])


def _read_project_for(projects_dir: Path,
                      folder_name: str,
                      user_name: str) -> tuple[Path, dict]:
    """The project file and its saved content, refused when the user is neither its owner nor shared on it."""

    project_file = _find_project_file(projects_dir=projects_dir, folder_name=folder_name)
    if not project_file.is_file():
        raise StudioRequestError("This project does not exist any more. Go back to the project list and pick another one.")
    project = _load_project_file(project_file=project_file)
    if not _can_open(project=project, user_name=user_name):
        raise StudioAccessError("This project belongs to someone else and is not shared with you. Ask its owner to share it with you.")

    return project_file, project


SAVE_LOCK = threading.Lock()                              # two windows saving at once read and write the revision one after the other


def _write_project(project_file: Path,
                   project: dict) -> None:
    """Written to a side file and moved over the old one, so a kill mid-write never leaves half a project."""

    project_file.parent.mkdir(parents=True, exist_ok=True)
    side_file = project_file.with_suffix(f".json.{threading.get_ident()}.writing")   # one side file per thread: two saves never share one
    side_file.write_text(json.dumps(project, indent=1, ensure_ascii=False), encoding="utf-8")
    os.replace(side_file, project_file)


def create_project(projects_dir: Path,
                   project_name: str,
                   kind: str,
                   owner: str) -> dict:
    """Make a new project of the kind chosen on the start screen, owned by the user who made it, and give it back."""

    if kind not in KIND_SETTINGS:
        raise StudioRequestError(f"The studio does not make a project of the kind \"{kind}\". Pick one of: {', '.join(sorted(KIND_SETTINGS))}.")
    folder_name = make_folder_name(project_name=project_name)
    project_file = projects_dir / folder_name / PROJECT_FILE
    if project_file.parent.exists():   # the projects sit beside command-line runs: any folder of that name is taken
        raise StudioRequestError(f"A video with the name \"{folder_name}\" exists already. Pick another name.")
    created_at = _read_clock()
    project = {"folder": folder_name,
               "name": project_name,
               "kind": kind,
               "owner": owner,
               "sharedWith": [],
               "resolution": KIND_SETTINGS[kind]["resolution"],
               "language": DEFAULT_LANGUAGE,
               "face": DEFAULT_FACE,
               "style": DEFAULT_STYLE,
               "createdAt": created_at,
               "updatedAt": created_at,
               "scenes": [build_opening_scene(project_name=project_name, kind=kind)]}
    _write_project(project_file=project_file, project=project)

    return project


def _find_free_short_name(projects_dir: Path,
                          long_name: str) -> str:
    """The name of the Short made from a project: "<name> (Short)", then "<name> (Short 2)" and on while a folder has it."""

    short_name = f"{long_name}{SHORT_NAME_SUFFIX}"
    count = 1
    while (projects_dir / make_folder_name(project_name=short_name)).exists():
        count += 1
        short_name = f"{long_name} (Short {count})"

    return short_name


def copy_made_files(source_dir: Path,
                    target_dir: Path,
                    project: dict) -> None:
    """Copy the made pictures, faces and recordings the project names from the source's media folder into the target's."""

    text = json.dumps(project)
    name_set = {name for name in MEDIA_NAME_IN_TEXT.findall(text) if maker_service.MEDIA_FILE_PATTERN.match(name)}
    name_set |= set(RESOURCE_NAME_IN_TEXT.findall(text))   # the project's own photos and clips, named `resource:<file>`
    for name in sorted(name_set):
        source_file = source_dir / maker_service.MEDIA_DIR_NAME / name
        if source_file.is_file():
            (target_dir / maker_service.MEDIA_DIR_NAME).mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source_file, target_dir / maker_service.MEDIA_DIR_NAME / name)


def make_short_from_project(projects_dir: Path,
                            folder_name: str,
                            scene_number_list: list[int],
                            user_name: str,
                            short_name: str = "") -> dict:
    """Copy a project into a new Short (tall frame) that keeps only the scenes with these numbers (counted from 1), in the
    order given, and give the new project back. Every setting of the project and each kept scene's words, actions, content,
    look and pictures come along; the project it was made from is not changed."""

    source_file, source = _read_project_for(projects_dir=projects_dir, folder_name=folder_name, user_name=user_name)
    if not scene_number_list:
        raise StudioRequestError("No scene was chosen for the Short. Choose at least one scene to keep.")
    scene_count = len(source["scenes"])
    for number in scene_number_list:
        if isinstance(number, bool) or not isinstance(number, int) or not 1 <= number <= scene_count:
            raise StudioRequestError(f"This video has {scene_count} scenes, so there is no scene \"{number}\". Choose scene numbers from 1 to {scene_count}.")
    repeated_list = sorted({number for number in scene_number_list if scene_number_list.count(number) > 1})
    if repeated_list:
        raise StudioRequestError(f"Scene {repeated_list[0]} is in the list twice. Name each scene once.")
    chosen_name = short_name.strip() or _find_free_short_name(projects_dir=projects_dir, long_name=source["name"])
    new_folder = make_folder_name(project_name=chosen_name)
    new_file = projects_dir / new_folder / PROJECT_FILE
    if new_file.parent.exists():
        raise StudioRequestError(f"A video with the name \"{new_folder}\" exists already. Pick another name for the Short.")
    created_at = _read_clock()
    kept = json.loads(json.dumps({key: value for key, value in source.items() if key not in SHORT_OWN_KEYS}))
    kept["scenes"] = [source["scenes"][number - 1] for number in scene_number_list]
    short = json.loads(json.dumps({**kept, "folder": new_folder, "name": chosen_name, "kind": "short", "owner": user_name,
                                   "sharedWith": [], "resolution": KIND_SETTINGS["short"]["resolution"],
                                   "createdAt": created_at, "updatedAt": created_at}))
    copy_made_files(source_dir=source_file.parent, target_dir=new_file.parent, project=short)
    _write_project(project_file=new_file, project=short)

    return short


def find_free_project_name(projects_dir: Path,
                           project_name: str) -> str:
    """Give me the project name no folder has yet: this name, else "<name> 2", "<name> 3" and on."""

    free_name = project_name
    count = 1
    while (projects_dir / make_folder_name(project_name=free_name)).exists():
        count += 1
        suffix = f" {count}"
        free_name = f"{project_name[:MAX_FOLDER_NAME_CHARS - len(suffix)].rstrip()}{suffix}"   # the number stays inside the folder name's length

    return free_name


def create_project_from_content(projects_dir: Path,
                                content: dict,
                                content_dir: Path,
                                owner: str) -> dict:
    """Make a new project owned by `owner` that holds the settings and scenes in `content` (a project without its folder, owner,
    sharing and times), and give it back. It takes the content's name, or that name with a number when a project has it already.
    The made pictures and faces the content names are copied from the `media` folder of `content_dir`."""

    project_name = find_free_project_name(projects_dir=projects_dir, project_name=content["name"])
    new_folder = make_folder_name(project_name=project_name)
    created_at = _read_clock()
    kept = {key: value for key, value in content.items() if key not in OWNERSHIP_KEYS}
    project = json.loads(json.dumps({**kept, "folder": new_folder, "name": project_name, "owner": owner, "sharedWith": [],
                                     "createdAt": created_at, "updatedAt": created_at}))
    new_file = projects_dir / new_folder / PROJECT_FILE
    copy_made_files(source_dir=content_dir, target_dir=new_file.parent, project=project)
    _write_project(project_file=new_file, project=project)

    return project


def list_projects(projects_dir: Path,
                  user_name: str) -> list[dict]:
    """Give me the user's projects and those shared with them, the most recently changed first."""

    summary_list = []
    for project_file in projects_dir.glob(f"*/{PROJECT_FILE}"):
        project = _load_project_file(project_file=project_file)
        if not _can_open(project=project, user_name=user_name):
            continue
        summary_list.append({"folder": project["folder"], "name": project["name"], "kind": project["kind"],
                             "owner": _read_owner(project=project), "sceneCount": len(project["scenes"]),
                             "updatedAt": project["updatedAt"], "firstScene": project["scenes"][0] if project["scenes"] else None,
                             "resolution": project["resolution"], "style": project.get("style") or DEFAULT_STYLE,
                             "styleColours": project.get("styleColours") or {}})
    summary_list.sort(key=lambda summary: summary["updatedAt"], reverse=True)

    return summary_list


def load_project(projects_dir: Path,
                 folder_name: str,
                 user_name: str) -> dict:
    """Give me one project as it was last saved, when it is the user's or shared with them."""

    _, project = _read_project_for(projects_dir=projects_dir, folder_name=folder_name, user_name=user_name)
    scene_list = [{**scene, "avatar": {**scene["avatar"], "shape": AVATAR_SHAPE}}
                  if (scene.get("avatar") or {}).get("shape") == OLD_AVATAR_SHAPE else scene
                  for scene in project["scenes"]]

    return {**project, "scenes": scene_list, "owner": _read_owner(project=project),
            "sharedWith": project.get("sharedWith", [])}


def save_project(projects_dir: Path,
                 folder_name: str,
                 project: dict,
                 user_name: str) -> dict:
    """Save the project the page sends, whole, and give it back with its time of change. Its owner and the users it
    is shared with stay as saved: only `share_project` changes them."""

    with SAVE_LOCK:
        return _save_project_locked(projects_dir=projects_dir, folder_name=folder_name, project=project, user_name=user_name)


def _save_project_locked(projects_dir: Path,
                         folder_name: str,
                         project: dict,
                         user_name: str) -> dict:
    """The body of `save_project`, run by one request at a time."""

    project_file, saved = _read_project_for(projects_dir=projects_dir, folder_name=folder_name, user_name=user_name)
    if project.get("folder") != folder_name:
        raise StudioRequestError("The page sent another project than the one it saves to, so nothing was saved. Reload the page and try again.")
    if not isinstance(project.get("scenes"), list):
        raise StudioRequestError("The project the page sent has no scenes, so nothing was saved. Reload the page and try again.")
    # each save counts up the project's `revision`; the page sends the one it last saved or loaded (`baseRevision`): another
    # count on disk means another window or person saved in between. This save is still kept, and the answer says so, so the
    # page can warn (two saves in one second share a time, so a count tells them apart)
    base_revision = project.get("baseRevision")
    disk_revision = saved.get("revision", 0)
    changed_elsewhere = base_revision is not None and base_revision != disk_revision
    saved_project = {**{key: value for key, value in project.items() if key not in ("baseRevision", "changedElsewhere")},
                     "owner": _read_owner(project=saved),
                     "sharedWith": saved.get("sharedWith", []),
                     "revision": disk_revision + 1,
                     "updatedAt": _read_clock()}
    _write_project(project_file=project_file, project=saved_project)

    return {**saved_project, "changedElsewhere": changed_elsewhere}


def share_project(projects_dir: Path,
                  folder_name: str,
                  user_name: str,
                  shared_with: list[str],
                  known_user_names: list[str]) -> dict:
    """Let the owner choose who else may open and edit the project; give back the project as saved."""

    project_file, project = _read_project_for(projects_dir=projects_dir, folder_name=folder_name, user_name=user_name)
    if user_name != _read_owner(project=project):
        raise StudioAccessError("Only the project's owner can choose who it is shared with.")
    unknown_list = [name for name in shared_with if name not in known_user_names]
    if unknown_list:
        raise StudioRequestError(f"There is no user named {', '.join(unknown_list)}. Check how the name is spelled.")
    other_user_list = sorted({name for name in shared_with if name != user_name})
    shared_project = {**project, "owner": user_name, "sharedWith": other_user_list}
    _write_project(project_file=project_file, project=shared_project)

    return shared_project
