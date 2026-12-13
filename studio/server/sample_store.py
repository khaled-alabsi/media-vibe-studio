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
SAMPLE_FILE_BYTES_LIMIT = 95_000_000                      # the samples are pushed to GitHub, which refuses every file over 100 MB
SHRINKABLE_CLIP_SUFFIXES = (".mp4", ".mov", ".m4v")       # clips a smaller H.264 copy can be written into under the same name
SHRUNK_CLIP_SHORT_SIDE_PX = 720                           # a smaller copy is at most 720p: its shorter side is at most this
SHRUNK_SOUND_BITS_PER_SECOND = 96_000                     # the smaller copy's sound
SHRINK_SIZE_SHARE = 0.85                                  # the copy aims this far under the limit, since the encoder's size wanders a little
SHRINK_SECONDS_LIMIT = 1800                               # a long interview takes minutes to encode again; half an hour means it is stuck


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


def _shrink_clip(clip: Path) -> None:
    """Make the clip a smaller copy of itself, at most 720p, with the same name and length, so a scene's `@from-to` cut
    still finds its words."""

    # 1. The bits the copy may spend each second, so its size lands under the limit.
    probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(clip)],
                           capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=FFMPEG_SECONDS_LIMIT)
    if probe.returncode != 0 or not probe.stdout.strip():
        raise StudioRequestError(f"The clip {clip.name} could not be read, so it cannot be made small enough for a sample. The video program said: {probe.stderr.strip()[-300:]}")
    seconds = float(probe.stdout.strip())
    picture_bits_per_second = int(SAMPLE_FILE_BYTES_LIMIT * 8 * SHRINK_SIZE_SHARE / seconds) - SHRUNK_SOUND_BITS_PER_SECOND

    # 2. The copy is written beside the clip and takes its place only when it is whole and small enough.
    short_side = SHRUNK_CLIP_SHORT_SIDE_PX
    scale = f"scale='if(gt(iw,ih),-2,min({short_side},iw))':'if(gt(iw,ih),min({short_side},ih),-2)'"
    shrunk = clip.with_name(f"{clip.stem}.shrinking{clip.suffix}")
    encode = subprocess.run(["ffmpeg", "-nostdin", "-y", "-loglevel", "error", "-i", str(clip), "-vf", scale,
                             "-c:v", "libx264", "-preset", "veryfast", "-b:v", str(picture_bits_per_second),
                             "-maxrate", str(picture_bits_per_second), "-bufsize", str(picture_bits_per_second), "-pix_fmt", "yuv420p",
                             "-c:a", "aac", "-b:a", str(SHRUNK_SOUND_BITS_PER_SECOND), "-movflags", "+faststart", str(shrunk)],
                            capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=SHRINK_SECONDS_LIMIT)
    if encode.returncode != 0 or not shrunk.is_file():
        shrunk.unlink(missing_ok=True)
        raise StudioRequestError(f"A smaller copy of the clip {clip.name} could not be made for the sample. The video program said: {encode.stderr.strip()[-300:]}")
    if shrunk.stat().st_size > SAMPLE_FILE_BYTES_LIMIT:
        shrunk.unlink()
        raise StudioRequestError(f"The clip {clip.name} is too long to fit in a sample even at 720p. Cut it to the part the video plays, then keep the sample again.")
    os.replace(shrunk, clip)


def _shrink_large_clips(media_dir: Path) -> None:
    """Make every clip of the sample over `SAMPLE_FILE_BYTES_LIMIT` a smaller copy of itself; refuse any other file over it."""

    if not media_dir.is_dir():
        return
    for media_file in sorted(media_dir.iterdir()):
        if media_file.stat().st_size <= SAMPLE_FILE_BYTES_LIMIT:
            continue
        if media_file.suffix.lower() not in SHRINKABLE_CLIP_SUFFIXES:
            raise StudioRequestError(f"The file {media_file.name} is over {SAMPLE_FILE_BYTES_LIMIT // 1_000_000} MB, too large for a sample. Use a smaller copy of it in the project, then keep the sample again.")
        _shrink_clip(clip=media_file)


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
    _shrink_large_clips(media_dir=side_dir / "media")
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
