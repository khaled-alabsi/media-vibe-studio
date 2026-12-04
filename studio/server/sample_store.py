"""The samples: finished videos kept in the repository (`studio/samples/<folder>/`) so every user can start a project from one.
A sample folder holds `project.json` (the video's settings and scenes, with no owner, sharing or times), the made pictures
and faces the scenes name (`media/`), `thumbnail.jpg` (a still of the finished video) and `sample.json` (its title, kind,
scene count and an optional YouTube link). The built videos are never copied."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path

import full_video_service
import project_store
from studio_errors import StudioRequestError

SAMPLE_FILE = "sample.json"                               # the title, kind, scene count and YouTube link
THUMBNAIL_FILE = "thumbnail.jpg"                          # a still of the finished video
THUMBNAIL_WIDTH = 640                                     # the still's width in pixels
THUMBNAIL_AT_SHARE = 0.2                                  # the still is taken this share of the way into the video, past its title card
FFMPEG_SECONDS_LIMIT = 120                                # a still of a long video reads only a few seconds; two minutes means it is stuck


def _find_sample_dir(samples_dir: Path,
                     folder_name: str) -> Path:
    """A sample's folder name comes from the page: it must be one of ours, never a path that leaves the samples folder."""

    if not project_store.FOLDER_NAME_PATTERN.match(folder_name):
        raise StudioRequestError("The studio does not know a sample by that name. Go back to the start screen and pick one from the row of samples.")
    sample_dir = samples_dir / folder_name
    if not (sample_dir / SAMPLE_FILE).is_file():
        raise StudioRequestError("This sample does not exist any more. Go back to the start screen and pick another one.")

    return sample_dir


def _read_youtube_link(sample_dir: Path) -> str:
    """The YouTube link a kept sample has, so keeping the video again does not lose a link that was written by hand."""

    sample_file = sample_dir / SAMPLE_FILE
    if not sample_file.is_file():
        return ""

    return json.loads(sample_file.read_text(encoding="utf-8")).get("youtube", "")


def _make_thumbnail(video: Path,
                    thumbnail_file: Path) -> None:
    """Cut one still out of the video, `THUMBNAIL_WIDTH` pixels wide, `THUMBNAIL_AT_SHARE` of the way in."""

    # no input for FFmpeg: started from a terminal it read the terminal for its keys and waited there for ever
    probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(video)],
                           capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=FFMPEG_SECONDS_LIMIT)
    if probe.returncode != 0 or not probe.stdout.strip():
        raise StudioRequestError(f"The finished video could not be read, so there is no picture of it to show. Make the full video again. The video program said: {probe.stderr.strip()[-300:]}")
    second = float(probe.stdout.strip()) * THUMBNAIL_AT_SHARE
    cut = subprocess.run(["ffmpeg", "-nostdin", "-y", "-loglevel", "error", "-ss", f"{second:.2f}", "-i", str(video), "-frames:v", "1",
                          "-vf", f"scale={THUMBNAIL_WIDTH}:-2", "-q:v", "4", str(thumbnail_file)],
                         capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=FFMPEG_SECONDS_LIMIT)
    if cut.returncode != 0 or not thumbnail_file.is_file():
        raise StudioRequestError(f"A picture of the finished video could not be made. The video program said: {cut.stderr.strip()[-300:]}")


def save_as_sample(projects_dir: Path,
                   samples_dir: Path,
                   folder_name: str,
                   user_name: str) -> dict:
    """Keep the project, as it is saved now, as a sample everyone can start from, and give the sample's entry back. It takes a
    still of the project's newest finished full video; keeping the project again replaces the sample's files."""

    project = project_store.load_project(projects_dir=projects_dir, folder_name=folder_name, user_name=user_name)
    video = full_video_service.find_video(project_folder=folder_name, projects_dir=projects_dir)
    if video is None:
        raise StudioRequestError("This project has no finished full video yet, so there is no picture of it to show. Make the full video first, then keep it as a sample.")
    sample_dir = samples_dir / folder_name
    entry = {"title": project["name"], "kind": project["kind"], "sceneCount": len(project["scenes"]), "youtube": _read_youtube_link(sample_dir=sample_dir)}
    content = {key: value for key, value in project.items() if key not in project_store.OWNERSHIP_KEYS}

    # 1. The sample is built beside the old one and moved into its place, so a stop half way never leaves half a sample.
    side_dir = samples_dir / f"{folder_name}.writing"
    if side_dir.exists():
        shutil.rmtree(side_dir)
    side_dir.mkdir(parents=True)
    (side_dir / project_store.PROJECT_FILE).write_text(json.dumps(content, indent=1, ensure_ascii=False), encoding="utf-8")
    project_store.copy_made_files(source_dir=projects_dir / folder_name, target_dir=side_dir, project=content)
    _make_thumbnail(video=video, thumbnail_file=side_dir / THUMBNAIL_FILE)
    (side_dir / SAMPLE_FILE).write_text(json.dumps(entry, indent=1, ensure_ascii=False), encoding="utf-8")

    # 2. The new sample takes the old one's place.
    if sample_dir.exists():
        shutil.rmtree(sample_dir)
    os.replace(side_dir, sample_dir)

    return {"folder": folder_name, **entry}


def list_samples(samples_dir: Path) -> list[dict]:
    """Give me the samples as {folder, title, kind, sceneCount, youtube}, by title."""

    entry_list = []
    for sample_file in samples_dir.glob(f"*/{SAMPLE_FILE}"):
        entry_list.append({"folder": sample_file.parent.name, **json.loads(sample_file.read_text(encoding="utf-8"))})
    entry_list.sort(key=lambda entry: entry["title"].lower())

    return entry_list


def read_thumbnail(samples_dir: Path,
                   folder_name: str) -> bytes:
    """Give me the still of the sample's finished video, as a JPEG."""

    return (_find_sample_dir(samples_dir=samples_dir, folder_name=folder_name) / THUMBNAIL_FILE).read_bytes()


def start_from_sample(projects_dir: Path,
                      samples_dir: Path,
                      folder_name: str,
                      user_name: str) -> dict:
    """Make the user's own project from a sample, under a name no project has yet, and give it back. The sample is not changed."""

    sample_dir = _find_sample_dir(samples_dir=samples_dir, folder_name=folder_name)
    content = json.loads((sample_dir / project_store.PROJECT_FILE).read_text(encoding="utf-8"))

    return project_store.create_project_from_content(projects_dir=projects_dir, content=content, content_dir=sample_dir, owner=user_name)
