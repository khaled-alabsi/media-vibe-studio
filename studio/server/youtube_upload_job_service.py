"""A project's finished full video sent to the owner's YouTube channel from the studio, through the program's own
`scripts/youtube_upload.py`, so the studio refuses what that script refuses (no tags, no `Narrator voice:` line) and keeps
the copy it makes on the home share server.

Two steps, as the script's rule asks: "check" gives back the title and the whole description as they would go out (with
the disclaimer the script adds) and the check list, and sends nothing; "upload" sends the video, private, made public by
YouTube at the publish time when one is given. One upload runs at a time on the server."""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import threading
from pathlib import Path

import repo_paths
from studio_errors import StudioRequestError

UPLOAD_SCRIPT = repo_paths.REPO_ROOT / "scripts" / "youtube_upload.py"
DESCRIPTION_FILE = "youtube-description.txt"              # beside the project's full videos
PUBLISH_AT_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")   # an ISO time in UTC, 2026-12-10T21:00:00Z
LINK_PATTERN = re.compile(r"https://www\.youtube\.com/watch\?v=[A-Za-z0-9_-]+")
CHECK_TIMEOUT_S = 120
UPLOAD_LOCK = threading.Lock()
JOB_DICT: dict[str, dict] = {}                            # each project's last upload: status, message, link


def _find_python() -> str:
    """Give me the repository environment's Python, which holds the Google libraries the script needs."""

    for relative in ((".venv", "bin", "python"), (".venv", "Scripts", "python.exe")):
        candidate = repo_paths.REPO_ROOT.joinpath(*relative)
        if candidate.is_file():
            return str(candidate)

    return sys.executable


def _build_command(video: Path,
                   title: str,
                   description_file: Path,
                   publish_at: str) -> list[str]:
    command = [_find_python(), str(UPLOAD_SCRIPT), "upload", str(video), title, str(description_file), "private"]
    if publish_at:
        command.append(publish_at)

    return command


def _check_request(title: str,
                   tags: str,
                   publish_at: str) -> None:
    """Refuse by name what the upload cannot take, before the script runs."""

    if not title.strip():
        raise StudioRequestError("Type the video's title first.")
    if not tags.strip():
        raise StudioRequestError("Type the video's own search words (tags), separated by commas: an upload with none is refused.")
    if publish_at and not PUBLISH_AT_PATTERN.match(publish_at):
        raise StudioRequestError(f"The publish time \"{publish_at}\" is not a time in UTC like 2026-12-10T21:00:00Z.")


def _read_video_style(project_dir: Path) -> str:
    """The project's style, by which the upload script picks the playlist of a Short; "other" for a project with none."""

    project_file = project_dir / "project.json"
    if not project_file.is_file():
        return "other"

    return json.loads(project_file.read_text(encoding="utf-8")).get("videoStyle") or "other"


def _run_upload(folder_name: str,
                command: list[str],
                environment: dict[str, str]) -> None:
    """Send the video and keep how it went in the project's job: the link on success, the script's last lines on a failure."""

    with UPLOAD_LOCK:
        done = subprocess.run(command, cwd=repo_paths.REPO_ROOT, env=environment, capture_output=True, text=True)
    output = (done.stdout or "") + (done.stderr or "")
    link = LINK_PATTERN.search(output)
    if link:                                              # the video is on YouTube: a failed share copy after it is said, never a failure
        JOB_DICT[folder_name] = {"status": "done", "link": link.group(0), "message": output.strip().splitlines()[-1]}
    else:
        JOB_DICT[folder_name] = {"status": "failed", "link": "", "message": "\n".join(output.strip().splitlines()[-5:])}


def upload_video(project_dir: Path,
                 video: Path,
                 title: str,
                 description: str,
                 tags: str,
                 publish_at: str,
                 is_checked: bool) -> dict:
    """Give me what the upload would send and its check list (`is_checked` false), or start sending the video and give
    me its job (`is_checked` true)."""

    _check_request(title=title, tags=tags, publish_at=publish_at)
    description_file = project_dir / "full" / DESCRIPTION_FILE
    description_file.parent.mkdir(parents=True, exist_ok=True)
    description_file.write_text(description, encoding="utf-8")
    environment = {**os.environ, "YT_TAGS": tags, "YT_STYLE": _read_video_style(project_dir=project_dir)}
    command = _build_command(video=video, title=title, description_file=description_file, publish_at=publish_at)

    # 1. The check: the script prints what would go out and the check list, and stops with no upload.
    if not is_checked:
        environment.pop("YT_CHECKED", None)
        done = subprocess.run(command, cwd=repo_paths.REPO_ROOT, env=environment, capture_output=True, text=True,
                              timeout=CHECK_TIMEOUT_S)
        return {"status": "checked", "text": ((done.stdout or "") + (done.stderr or "")).strip()}

    # 2. The upload, in the background: the page asks how it goes.
    if JOB_DICT.get(project_dir.name, {}).get("status") == "running":
        raise StudioRequestError("This video is being uploaded already. Wait for its link.")
    JOB_DICT[project_dir.name] = {"status": "running", "link": "", "message": "Uploading"}
    threading.Thread(target=_run_upload, args=(project_dir.name, command, {**environment, "YT_CHECKED": "yes"}),
                     daemon=True).start()

    return JOB_DICT[project_dir.name]


def read_upload(folder_name: str) -> dict:
    """Give me how the project's last upload went: idle, running, done with its link, or failed with the reason."""

    return JOB_DICT.get(folder_name, {"status": "idle", "link": "", "message": ""})
