"""The small pictures of scenes the page shows in the scene list, the tool picker, the look cards and the start screen: one
still of each scene's tool page at the end of its first animation, drawn by the same template pages the live view uses (never
by a model) and kept as a file named by what it shows, so the same scene is never drawn twice."""

from __future__ import annotations

import hashlib
import json
import subprocess
import threading
from pathlib import Path

import preview_video_service
import repo_paths
import scene_preview_service
import scene_template_service
import video_template_store
from studio_errors import StudioRequestError

THUMBNAIL_DIR_NAME = ".thumbnails"                        # under the projects folder: no project's folder, so no project list sees it
THUMBNAIL_SCRIPT = repo_paths.REPO_ROOT / "studio" / "server" / "thumbnail_frames.mjs"
THUMBNAIL_SCRIPT_VERSION = 1                              # raised when the script draws differently, so old pictures are drawn again
THUMBNAIL_TIMEOUT_SECONDS = 240                           # one batch, every scene of it
KEY_PATTERN_CHARS = 32                                    # a picture's name is this many characters of its hash
FPS = 30                                                  # the rate the timeline is compiled at; the still seeks by time
DRAW_LOCK = threading.Lock()                              # one browser draws at a time: this machine's memory is shared


def _make_key(timeline: dict,
              style: dict,
              second: float) -> str:
    """The picture's name: a hash of what the tool's page is given to draw it (its timeline, the look's colours and the
    second), and of the page itself, so a fix made to a page draws its pictures again."""

    fingerprint = preview_video_service.find_template_fingerprint(template=timeline["template"])
    text = json.dumps([timeline, style, second, fingerprint, THUMBNAIL_SCRIPT_VERSION], sort_keys=True, ensure_ascii=False)

    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:KEY_PATTERN_CHARS]


def _find_picture_dir(item: dict,
                      projects_dir: Path) -> Path | None:
    """The folder of the pictures the item's project keeps, which a `resource:` name in its scene draws; None when the
    item names no project. A name that is not one folder's name is no project."""

    template_name = str(item.get("sceneTemplate") or "")        # a ready-made scene keeps its files in its own folder
    if template_name and Path(template_name).name == template_name and template_name not in (".", ".."):
        return scene_template_service.TEMPLATES_FOLDER / template_name
    style_name = str(item.get("videoTemplate") or "")           # a video style's template, or its taste's, keeps its pictures in its own folder
    if style_name:
        taste_name = str(item.get("videoTemplateTaste") or "")
        return video_template_store.find_template_dir(style_name=style_name, taste_name=taste_name) / scene_preview_service.MEDIA_DIR_NAME
    folder_name = str(item.get("folder") or "")
    if not folder_name or Path(folder_name).name != folder_name or folder_name in (".", ".."):
        return None

    return projects_dir.resolve() / folder_name / scene_preview_service.MEDIA_DIR_NAME


def _build_job(item: dict,
               projects_dir: Path) -> tuple[str, dict | None, str]:
    """Give me one scene's picture name and the job that draws it (None when the scene cannot be drawn yet) with the
    reason it cannot."""

    scene = item["scene"]
    resolution = [int(side) for side in item["resolution"]]
    style = scene_preview_service.find_style(style_name=str(item.get("style") or "dark"), colours=item.get("colours") or {})
    timing = scene_preview_service.estimate_timing(scene=scene)
    timeline, finding_list = scene_preview_service.compile_scene_timeline(
        scene=scene, timing=timing, resolution=(resolution[0], resolution[1]), style_name=style["NAME"], fps=FPS,
        picture_dir=_find_picture_dir(item=item, projects_dir=projects_dir), is_live_view=True)
    if timeline is None:
        return "", None, finding_list[0]["detail"] if finding_list else "the scene cannot be drawn yet"
    first_animation_end = timing["animations"][0]["end"] if timing["animations"] else 0.0
    key = _make_key(timeline=timeline, style=style, second=first_animation_end)

    return key, {"timeline": timeline, "style": style, "second": first_animation_end}, ""


def _draw_stills(job_list: list[dict],
                 work_dir: Path) -> dict[str, str]:
    """Draw every job in one browser; give me each picture's path and what went wrong with it ("" when nothing)."""

    jobs_path = work_dir / "jobs.json"
    jobs_path.write_text(json.dumps(job_list), encoding="utf-8")
    completed = subprocess.run(["node", str(THUMBNAIL_SCRIPT), "--jobs", str(jobs_path), "--templates-dir",
                                str(repo_paths.TEMPLATES_DIR)], capture_output=True, text=True,
                               timeout=THUMBNAIL_TIMEOUT_SECONDS, cwd=repo_paths.REPO_ROOT)
    if completed.returncode != 0:
        tail = "\n".join((completed.stdout + completed.stderr).strip().splitlines()[-4:])
        raise StudioRequestError(f"the pictures could not be drawn: {tail}")
    result_dict = {}
    for line in completed.stdout.splitlines():
        if line.startswith("{"):
            answer = json.loads(line)
            result_dict[answer["output"]] = "" if answer["ok"] else answer["error"]

    return result_dict


def make_thumbnails(item_list: list[dict],
                    projects_dir: Path) -> list[dict]:
    """Give me, for each item {scene, resolution, style, colours, folder?}, {"key": the picture's name} once its file exists, or
    {"error": why it cannot be drawn}. A picture already made is not drawn again."""

    thumbnail_dir = projects_dir.resolve() / THUMBNAIL_DIR_NAME     # the drawing program runs from the repository's root
    answer_list: list[dict] = [{} for _ in item_list]
    job_list: list[dict] = []
    job_index_dict: dict[str, list[int]] = {}
    for index, item in enumerate(item_list):
        try:
            key, job, reason = _build_job(item=item, projects_dir=projects_dir)
        except (KeyError, TypeError, ValueError, StudioRequestError) as error:    # one scene that cannot be built never sinks the others' pictures
            detail = f"it holds no {error}" if isinstance(error, KeyError) else str(error)
            key, job, reason = "", None, f"the scene cannot be drawn: {detail}"
        if job is None:
            answer_list[index] = {"error": reason}
        elif (thumbnail_dir / f"{key}.jpg").is_file():
            answer_list[index] = {"key": key}
        elif key in job_index_dict:
            job_index_dict[key].append(index)
        else:
            job_index_dict[key] = [index]
            job_list.append({**job, "output": str(thumbnail_dir / f"{key}.partial.jpg")})
    if not job_list:
        return answer_list
    thumbnail_dir.mkdir(parents=True, exist_ok=True)
    with DRAW_LOCK:
        result_dict = _draw_stills(job_list=job_list, work_dir=thumbnail_dir)
    for job in job_list:
        key = Path(job["output"]).name.removesuffix(".partial.jpg")
        problem = result_dict.get(job["output"], "the picture was not drawn")
        if problem:
            answer = {"error": problem}
        else:
            Path(job["output"]).replace(thumbnail_dir / f"{key}.jpg")
            answer = {"key": key}
        for index in job_index_dict[key]:
            answer_list[index] = answer

    return answer_list


def read_thumbnail(key: str,
                   projects_dir: Path) -> bytes:
    """Give me a picture's bytes by its name; a name that is not one of ours is refused."""

    if len(key) != KEY_PATTERN_CHARS or not all(char in "0123456789abcdef" for char in key):
        raise StudioRequestError(f"{key!r} is not the name of a picture")
    picture_path = projects_dir / THUMBNAIL_DIR_NAME / f"{key}.jpg"
    if not picture_path.is_file():
        raise StudioRequestError(f"no picture named {key!r}")

    return picture_path.read_bytes()
