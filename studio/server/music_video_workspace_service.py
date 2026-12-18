"""A music video's workspace: one folder of the user's, `<projects folder>/.music-videos/<name>/`, that holds every file the
music video's tools make and take (the song, the singer's pictures and clips, the voice, the beats, the scenes' spec, the
clip) and a list of them with what each is and what it was made from. Only the user who made a workspace may open it.

A file is named by its place under `files/` (`song.mp3`, `plan-1/clip-spec.json`), never by a path on the computer: the page
and the jobs ask for a file by that name, and the name must be one the list holds or one a job made."""

from __future__ import annotations

import datetime
import json
import os
import re
import threading
from pathlib import Path

import project_store
from studio_errors import StudioAccessError, StudioRequestError

ROOT_DIR_NAME = ".music-videos"                           # under the projects folder; a dot first, so it is no project's folder
WORKSPACE_FILE = "workspace.json"                         # the workspace's name, owner and list of files
FILES_DIR_NAME = "files"                                  # under the workspace: every file the tools make or take
RESERVED_FOLDER_NAMES = ("contract", "models")            # the page's addresses `music-videos/contract` and `music-videos/models`
FILE_NAME_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*(/[A-Za-z0-9][A-Za-z0-9._-]*)?$")   # a file, or a file in one folder
MAX_UPLOAD_BYTES = 120 * 1024 * 1024                      # a song as a WAV file is about 30 MB, a clip about 20 MB; this is four times the largest
UNSAFE_NAME_CHARACTERS = re.compile(r"[^A-Za-z0-9._-]+")  # what is taken out of an uploaded file's name

SONG, PICTURE, VOICE = "song", "picture", "voice"
SINGING_CLIP, LISTENING_CLIP, CLOSED_CLIP = "singing-clip", "listening-clip", "closed-clip"
MASK, SHOT, JOINED_CLIP = "mask", "shot", "joined-clip"
BEATS, SPEC, CLIP, STILL = "beats", "spec", "clip", "still"

AUDIO_ENDINGS = (".wav", ".mp3", ".flac", ".m4a", ".ogg")
PICTURE_ENDINGS = (".png", ".jpg", ".jpeg")
VIDEO_ENDINGS = (".mp4",)
UPLOAD_ENDING_DICT = {SONG: AUDIO_ENDINGS, PICTURE: PICTURE_ENDINGS, VOICE: AUDIO_ENDINGS,   # what a user may bring in, by kind
                      SINGING_CLIP: VIDEO_ENDINGS, LISTENING_CLIP: VIDEO_ENDINGS, SHOT: VIDEO_ENDINGS}
MEDIA_TYPE_DICT = {".wav": "audio/wav", ".mp3": "audio/mpeg", ".flac": "audio/flac", ".m4a": "audio/mp4", ".ogg": "audio/ogg",
                   ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".mp4": "video/mp4",
                   ".json": "application/json; charset=utf-8"}
RANGE_ENDINGS = AUDIO_ENDINGS + VIDEO_ENDINGS             # a player seeks inside these by byte ranges

REGISTRY_LOCK = threading.RLock()                         # one change of a workspace's file list at a time


def _read_clock() -> str:
    return datetime.datetime.now().astimezone().isoformat(timespec="seconds")


def _find_workspace_dir(projects_dir: Path,
                        folder: str) -> Path:
    """A folder name comes from the page: it must be one of ours, never a path that leaves the workspaces."""

    if not project_store.FOLDER_NAME_PATTERN.match(folder):
        raise StudioRequestError("The studio does not know a music video by that name. Go back to the start screen and open it from there.")

    return projects_dir / ROOT_DIR_NAME / folder


def _read_workspace_file(workspace_dir: Path) -> dict:
    return json.loads((workspace_dir / WORKSPACE_FILE).read_text(encoding="utf-8"))


def _write_workspace_file(workspace_dir: Path,
                          workspace: dict) -> None:
    """Write the workspace whole through a side file, so a stop never leaves half of it."""

    side_file = workspace_dir / f"{WORKSPACE_FILE}.part"
    side_file.write_text(json.dumps(workspace, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(side_file, workspace_dir / WORKSPACE_FILE)


def _choose_free_name(files_dir: Path,
                      stem: str,
                      ending: str) -> str:
    """Give me `<stem><ending>`, or `<stem>-2<ending>`, `<stem>-3<ending>` ... when a file of that name is there: nothing is written over."""

    name, number = f"{stem}{ending}", 1
    while (files_dir / name).exists():
        number += 1
        name = f"{stem}-{number}{ending}"

    return name


def _write_new_file(path: Path,
                    content: bytes) -> None:
    side_file = path.with_name(f"{path.name}.part")
    side_file.write_bytes(content)
    os.replace(side_file, path)


def find_workspace_dir(projects_dir: Path,
                       folder: str,
                       user_name: str) -> Path:
    """Give me the workspace's folder when the user made it; StudioRequestError when there is none, StudioAccessError when it is someone else's."""

    workspace_dir = _find_workspace_dir(projects_dir=projects_dir, folder=folder)
    if not (workspace_dir / WORKSPACE_FILE).is_file():
        raise StudioRequestError("This music video does not exist any more. Go back to the start screen and pick another one.")
    if _read_workspace_file(workspace_dir=workspace_dir)["owner"] != user_name:
        raise StudioAccessError("This music video belongs to someone else. Only the person who made it can open it.")

    return workspace_dir


def list_workspaces(projects_dir: Path,
                    user_name: str) -> list[dict]:
    """Give me the user's music videos, the one changed last first, each as `{folder, name, updatedAt, fileCount}`."""

    root_dir = projects_dir / ROOT_DIR_NAME
    summary_list = []
    for workspace_file in sorted(root_dir.glob(f"*/{WORKSPACE_FILE}")) if root_dir.is_dir() else []:
        workspace = _read_workspace_file(workspace_dir=workspace_file.parent)
        if workspace["owner"] == user_name:
            changed_at = datetime.datetime.fromtimestamp(workspace_file.stat().st_mtime).astimezone().isoformat(timespec="seconds")
            summary_list.append({"folder": workspace_file.parent.name, "name": workspace["name"], "updatedAt": changed_at,
                                 "fileCount": len(workspace["fileList"])})

    return sorted(summary_list, key=lambda summary: summary["updatedAt"], reverse=True)


def create_workspace(projects_dir: Path,
                     name: str,
                     user_name: str) -> dict:
    """Make the user's music video named `name` and give me it as `read_workspace` does; StudioRequestError for a name with no letter
    or number in it, or one that another music video already has."""

    folder = project_store.make_folder_name(project_name=name)
    if folder in RESERVED_FOLDER_NAMES:
        raise StudioRequestError(f"The name \"{name}\" is one the studio keeps for itself. Type another name.")
    workspace_dir = _find_workspace_dir(projects_dir=projects_dir, folder=folder)
    if workspace_dir.exists():
        raise StudioRequestError(f"A music video named \"{name}\" already exists. Type another name.")
    (workspace_dir / FILES_DIR_NAME).mkdir(parents=True)
    _write_workspace_file(workspace_dir=workspace_dir,
                          workspace={"name": name.strip(), "owner": user_name, "createdAt": _read_clock(), "fileList": []})

    return read_workspace(projects_dir=projects_dir, folder=folder, user_name=user_name)


def read_workspace(projects_dir: Path,
                   folder: str,
                   user_name: str) -> dict:
    """Give me the music video as `{folder, name, owner, fileList}`; each file as `{name, kind, madeBy, uses, createdAt, bytes}`."""

    workspace_dir = find_workspace_dir(projects_dir=projects_dir, folder=folder, user_name=user_name)
    with REGISTRY_LOCK:
        workspace = _read_workspace_file(workspace_dir=workspace_dir)

    return {"folder": folder, **workspace}


def list_files(workspace_dir: Path,
               kind_list: tuple[str, ...] | list[str] | None = None) -> list[dict]:
    """Give me the files of the workspace, or only those of the kinds named."""

    with REGISTRY_LOCK:
        file_list = _read_workspace_file(workspace_dir=workspace_dir)["fileList"]

    return [entry for entry in file_list if kind_list is None or entry["kind"] in kind_list]


def find_entry(workspace_dir: Path,
               name: str) -> dict | None:
    """Give me the list's entry of the file `name`, or None when the list has none."""

    return next((entry for entry in list_files(workspace_dir=workspace_dir) if entry["name"] == name), None)


def register_file(workspace_dir: Path,
                  name: str,
                  kind: str,
                  made_by: str,
                  uses: dict[str, str | list[str]]) -> dict:
    """Put the file `name` (already written under `files/`) in the list as a file of `kind`, made by `made_by` (`upload` or the tool's name)
    from the files `uses` names, and give me its entry."""

    path = workspace_dir / FILES_DIR_NAME / name
    entry = {"name": name, "kind": kind, "madeBy": made_by, "uses": uses, "createdAt": _read_clock(), "bytes": path.stat().st_size}
    with REGISTRY_LOCK:
        workspace = _read_workspace_file(workspace_dir=workspace_dir)
        workspace["fileList"] = [other for other in workspace["fileList"] if other["name"] != name] + [entry]
        _write_workspace_file(workspace_dir=workspace_dir, workspace=workspace)

    return entry


def choose_output_name(workspace_dir: Path,
                       prefix: str,
                       ending: str) -> str:
    """Give me the name of a file a tool is about to make: `<prefix>-<n><ending>` with the next number that no file of the list or the folder has."""

    pattern = re.compile(rf"^{re.escape(prefix)}-(\d+){re.escape(ending)}$")
    number_list = [int(match.group(1)) for entry in list_files(workspace_dir=workspace_dir)
                   for match in [pattern.match(entry["name"])] if match]
    number_list += [int(match.group(1)) for path in (workspace_dir / FILES_DIR_NAME).glob(f"{prefix}-*{ending}")
                    for match in [pattern.match(path.name)] if match]

    return f"{prefix}-{max(number_list, default=0) + 1}{ending}"


def save_upload(workspace_dir: Path,
                kind: str,
                file_name: str,
                content: bytes) -> dict:
    """Keep the file the user brought as a file of `kind` and give me its entry; the name is the file's own made safe, and one that is
    already there is never written over. StudioRequestError says what is wrong with the kind, the ending or the size."""

    ending_list = UPLOAD_ENDING_DICT.get(kind)
    if ending_list is None:
        raise StudioRequestError("The studio takes a song, a picture, a voice, a singing clip, a listening clip or a shot from you, "
                                 "and nothing else. Pick one of those.")
    ending = Path(file_name).suffix.lower()
    if ending not in ending_list:
        raise StudioRequestError(f"A {kind} here is a file ending in {', '.join(ending_list)}, not \"{file_name}\". Pick another file.")
    if not content:
        raise StudioRequestError(f"The file \"{file_name}\" is empty. Pick another file.")
    if len(content) > MAX_UPLOAD_BYTES:
        raise StudioRequestError(f"The file \"{file_name}\" is larger than {MAX_UPLOAD_BYTES // (1024 * 1024)} MB. Pick a smaller one.")
    stem = UNSAFE_NAME_CHARACTERS.sub("-", Path(file_name).stem).strip("-._") or kind
    files_dir = workspace_dir / FILES_DIR_NAME
    with REGISTRY_LOCK:
        name = _choose_free_name(files_dir=files_dir, stem=stem, ending=ending)
        _write_new_file(path=files_dir / name, content=content)

        return register_file(workspace_dir=workspace_dir, name=name, kind=kind, made_by="upload", uses={})


def find_file_path(workspace_dir: Path,
                   name: str) -> Path:
    """Give me the file of the workspace that `name` names (a file of the list, or one a job wrote beside it); StudioRequestError when
    the name is not a name of ours or no such file is there."""

    files_dir = (workspace_dir / FILES_DIR_NAME).resolve()
    path = (files_dir / name).resolve() if FILE_NAME_PATTERN.match(name) else None
    if path is None or not path.is_relative_to(files_dir) or not path.is_file():
        raise StudioRequestError(f"This music video has no file \"{name}\". Reload the page and pick a file from its list.")

    return path
