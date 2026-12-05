"""Way A, export for the agent: the project written as the request folder the vibe2video skill (and `mvs run
--request`) makes a video from, so the agent follows the owner's scenes, tools, words, moods, actions and avatar."""

from __future__ import annotations

import io
import json
import re
import shutil
import zipfile
from pathlib import Path

import animation_timing_service
import project_store

EXPORT_DIR_NAME = "request"                               # under the project's folder: the request folder
REQUEST_FILE = "request.md"                               # d2v's name for the owner's markdown
RESOURCES_DIR = "resources"                               # d2v's name for the owner's pictures, beside the request
PROJECT_COPY_FILE = "studio-project.json"                 # the whole project, kept beside the request for the agent;
                                                          # not `project.json`: d2v reads that name as a step-by-step project
RESOURCE_PREFIX = "resource:"                             # how a request names a picture of the owner's
OPENING = ("# Video request\n\n"
           "Made by Media Vibe Studio from the scenes the owner built. Every choice below is the owner's: keep the scenes\n"
           "in this order, with these tools, these words and these actions, and fill in only what is left empty.\n\n"
           "Make the video, from the repository's root folder, with the agent playing the workers (the vibe2video skill), or with a\n"
           "model:\n\n"
           "    mvs run --request <this folder> --output output/{folder}.mp4\n\n")
STYLE_NAMES_NOTE = "dark, whiteboard, chalkboard, blueprint, neon or arcade"
AVATAR_WORDS = {"circle": "in a circle"}


def _find_resource_names(value: object) -> list[str]:
    """Every picture of the owner's a scene's data names, as `resource:<file name>`, in the order met."""

    if isinstance(value, str):
        return [value[len(RESOURCE_PREFIX):]] if value.startswith(RESOURCE_PREFIX) else []
    if isinstance(value, dict):
        return [name for item in value.values() for name in _find_resource_names(value=item)]
    if isinstance(value, list):
        return [name for item in value for name in _find_resource_names(value=item)]

    return []


def _say_event(event: dict) -> str:
    """One action of an animation in plain words: its name, what it acts on, and any other setting it carries."""

    target_list = [str(target) for target in event.get("targets", [])]
    other_list = [f"{key} {json.dumps(value, ensure_ascii=False)}" for key, value in event.items()
                  if key not in ("action", "targets", "animation")]
    words = f"{event.get('action', '')} {', '.join(target_list)}".strip()

    return f"{words} ({'; '.join(other_list)})" if other_list else words


def _say_animation_actions(animation: dict) -> str:
    return "; ".join(_say_event(event=event) for event in animation.get("events", [])) or "nothing happens on screen"


def _say_avatar(avatar: dict | None) -> str:
    """The scene's avatar in words: no avatar, or its shape, corner, size and face."""

    shape = (avatar or {}).get("shape", "none")
    if shape == "none":
        return "no avatar"
    face = avatar.get("face")

    return (f"{AVATAR_WORDS.get(shape, shape)}, {avatar.get('corner', 'a corner')}, {avatar.get('size', 'small')}"
            + (f", face {face}" if face else ""))


def _build_scene_seconds(scene: dict) -> float:
    timing = animation_timing_service.estimate_scene_timing(slug=scene["id"],
                                                       animation_text_list=[animation.get("words", "") for animation in scene["animations"]])

    return timing["duration"]


def _build_video_section(project: dict,
                         total_seconds: int) -> str:
    title_list = ", ".join(f"\"{scene['title']}\"" for scene in project["scenes"])

    return (f"Idea: {project['name']}: a video of {len(project['scenes'])} scenes the owner built by hand ({title_list})\n"
            f"Length in seconds: {total_seconds}\n"
            f"Language: {project.get('language', 'en')}")


def _build_planner_section(project: dict) -> str:
    line_list = ["The owner built these scenes in the editor, in this order. Do not add, remove, merge or reorder "
                 "scenes; each one's title, tool and length are the owner's.", "", "The scenes, in this order:"]
    for number, scene in enumerate(project["scenes"], start=1):
        line_list.append(f"{number}. \"{scene['title']}\" (about {round(_build_scene_seconds(scene=scene))} s), tool "
                         f"{scene['template']}: the viewer sees what the scene's content and actions below show.")

    return "\n".join(line_list)


def _build_scriptwriter_section(project: dict) -> str:
    line_list = ["The owner wrote every scene's words, one numbered line per animation; after `[said ...]`, how it is said; "
                 "after `screen:`, what the screen shows while it is said. Keep each sentence as written. Write only "
                 "an animation whose words are empty."]
    for number, scene in enumerate(project["scenes"], start=1):
        line_list += ["", f"### Scene {number}: {scene['title']}", ""]
        for animation_number, animation in enumerate(scene["animations"], start=1):
            words = animation.get("words", "").strip() or "(no words yet: write one sentence for this animation)"
            line_list.append(f"{animation_number}. {words} [said {animation.get('mood') or 'calm'}] "
                             f"(screen: {_say_animation_actions(animation=animation)})")

    return "\n".join(line_list)


def _build_director_section(project: dict) -> str:
    line_list = [f"Look: {project.get('style') or 'dark'} (one of {STYLE_NAMES_NOTE})",
                 f"Format: {'tall 1080 x 1920' if project['kind'] == 'short' else 'wide 1920 x 1080'}",
                 f"Presenter face for the avatar: {project.get('face') or project_store.DEFAULT_FACE}",
                 "", "The template of each scene, chosen by the owner:"]
    for number, scene in enumerate(project["scenes"], start=1):
        look = f", look {scene['style']}" if scene.get("style") else ""
        line_list.append(f"{number}. {scene['title']}: {scene['template']}{look}")
    line_list += ["", "The avatar of each scene:"]
    for number, scene in enumerate(project["scenes"], start=1):
        line_list.append(f"{number}. {scene['title']}: {_say_avatar(avatar=scene.get('avatar'))}")

    return "\n".join(line_list)


def _build_scene_designer_section(project: dict) -> str:
    line_list = ["Each scene's content is the data its tool takes, exactly as the owner filled it in; use it as it is. "
                 "Each animation's actions are the events on that animation, in the tool's own action names."]
    for number, scene in enumerate(project["scenes"], start=1):
        event_list = [{"animation": animation_number, **event} for animation_number, animation in enumerate(scene["animations"], start=1)
                      for event in animation.get("events", [])]
        line_list += ["", f"### Scene {number}: {scene['title']} ({scene['template']})", "",
                      "Content:", "", "```json", json.dumps(scene.get("data", {}), indent=1, ensure_ascii=False),
                      "```", "", "Actions, one numbered line per animation:", ""]
        for animation_number, animation in enumerate(scene["animations"], start=1):
            line_list.append(f"{animation_number}. {_say_animation_actions(animation=animation)}")
        line_list += ["", "Actions as events:", "", "```json", json.dumps(event_list, indent=1, ensure_ascii=False),
                      "```"]

    return "\n".join(line_list)


def _build_notes_section() -> str:
    return (f"Follow the editor's project: the whole of it is in `{PROJECT_COPY_FILE}` beside this file, and where it "
            f"and a section above differ, the project file is right. The scenes, tools, words, moods, actions and "
            f"avatars are the owner's decisions and are never rewritten.")


def build_request_markdown(project: dict) -> str:
    """Give me `request.md` for the project: a section per worker, filled from the owner's scenes."""

    total_seconds = round(sum(_build_scene_seconds(scene=scene) for scene in project["scenes"]))
    section_list = [("The video", _build_video_section(project=project, total_seconds=total_seconds)),
                    ("Planner", _build_planner_section(project=project)),
                    ("Scriptwriter", _build_scriptwriter_section(project=project)),
                    ("Director", _build_director_section(project=project)),
                    ("Scene designer", _build_scene_designer_section(project=project)),
                    ("Notes", _build_notes_section())]
    body = "".join(f"## {heading}\n\n{text}\n\n" for heading, text in section_list)

    return OPENING.format(folder=project["folder"]) + body.rstrip() + "\n"


def export_project(projects_dir: Path,
                   project: dict) -> dict:
    """Write the project's request folder (`<project folder>/request/`) afresh and tell what it holds: its path, its
    files, the scene count, the pictures it names that are missing, and the command that makes the video from it."""

    folder = projects_dir / project["folder"] / EXPORT_DIR_NAME
    if folder.exists():
        shutil.rmtree(folder)
    resources_dir = folder / RESOURCES_DIR
    resources_dir.mkdir(parents=True)
    (folder / REQUEST_FILE).write_text(build_request_markdown(project=project), encoding="utf-8")
    (folder / PROJECT_COPY_FILE).write_text(json.dumps(project, indent=1, ensure_ascii=False), encoding="utf-8")
    missing_list = []
    for name in sorted({name for scene in project["scenes"] for name in _find_resource_names(value=scene.get("data"))}):
        source = projects_dir / project["folder"] / RESOURCES_DIR / re.sub(r"[^A-Za-z0-9._-]", "_", name)
        if source.is_file():
            shutil.copy2(source, resources_dir / source.name)
        else:
            missing_list.append(name)
    file_list = sorted(path.relative_to(folder).as_posix() for path in folder.rglob("*") if path.is_file())

    return {"path": str(folder), "files": file_list, "sceneCount": len(project["scenes"]), "missingPictures": missing_list,
            "command": f"mvs run --request {folder} --output output/{project['folder']}.mp4"}


def build_export_zip(projects_dir: Path,
                     project: dict) -> bytes:
    """Give me the request folder as one zip, for the owner who opens the studio on another machine than the agent."""

    export_project(projects_dir=projects_dir, project=project)
    folder = projects_dir / project["folder"] / EXPORT_DIR_NAME
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(folder.rglob("*")):
            if path.is_file():
                archive.write(path, f"{project['folder']}/{path.relative_to(folder).as_posix()}")

    return buffer.getvalue()
