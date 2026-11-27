"""A project made step by step: the video's five steps (content, plan, direction, scenes, finish), each one's state, and
each scene's, kept in the project folder's `project.json`, so a session that has never seen the project goes on where
it stopped.

A step is `todo` (never drafted), `draft` (drafted, waiting for the owner), `approved`, or `redo` (an earlier step
changed after it was drafted, so it is drafted again when its turn comes). Plain code: the drafting is the run's.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

from models import request_sections
from utils import json_store_utils

CONTENT = "content"
PLAN = "plan"
DIRECTION = "direction"
SCENES = "scenes"
FINISH = "finish"
STEP_ORDER = (CONTENT, PLAN, DIRECTION, SCENES, FINISH)
TODO = "todo"                                                 # never drafted
DRAFT = "draft"                                               # drafted, waiting for the owner
APPROVED = "approved"                                         # the owner approved it
REDO = "redo"                                                 # an earlier step changed after it was drafted
# what the owner reads and edits at each step, as a file of the project folder
STEP_FILES = {CONTENT: request_sections.CONTENT_FILE, PLAN: request_sections.REQUEST_FILE,
              DIRECTION: request_sections.REQUEST_FILE, SCENES: request_sections.REQUEST_FILE,
              FINISH: request_sections.REQUEST_FILE}
# the sections of `request.md` each step writes there for the owner to edit
STEP_SECTIONS = {PLAN: (request_sections.VIDEO, request_sections.PLANNER, request_sections.SCRIPTWRITER),
                 DIRECTION: (request_sections.DIRECTOR, request_sections.SCENE_DESIGNER)}

__all__ = ["STEP_ORDER", "CONTENT", "PLAN", "DIRECTION", "SCENES", "FINISH", "TODO", "DRAFT", "APPROVED", "REDO",
           "STEP_FILES", "STEP_SECTIONS", "build_project", "read_project", "write_project", "is_project",
           "mark_changed", "find_next_step", "find_next_scene", "set_scene_list", "calculate_text_hash"]


def build_project(topic: str,
                  language: str,
                  about_duration_s: float,
                  output_file: Path,
                  run_flags: dict) -> dict:
    """Give me a new project: every step to do, the run's output file and the flags its runs carry (`kind`, `format`,
    `presenter`, each None when the run's own default holds)."""

    return {"schemaVersion": 1, "topic": topic, "language": language, "aboutDurationS": about_duration_s,
            "output": str(output_file), "runFlags": run_flags, "current": CONTENT,
            "steps": {step: TODO for step in STEP_ORDER}, "scenes": {}, "draftedHashes": {}}


def is_project(folder: Path) -> bool:
    """Tell me whether the folder holds a project made step by step."""

    return (folder / request_sections.PROJECT_FILE).is_file()


def read_project(folder: Path) -> dict:
    """Give me the folder's `project.json`."""

    return json_store_utils.read_json(folder / request_sections.PROJECT_FILE)


def write_project(folder: Path,
                  project: dict) -> Path:
    """Write the project to the folder's `project.json`, and give me its path."""

    path = folder / request_sections.PROJECT_FILE
    json_store_utils.write_json(path, project)

    return path


def calculate_text_hash(text: str) -> str:
    """Give me a short fingerprint of a step's text as the program drafted it, so `status` can say it was edited."""

    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def mark_changed(project: dict,
                 step: str) -> dict:
    """Give me the project with `step` drafted again and every later step that was drafted or approved marked `redo`;
    a change of the plan or an earlier step marks every scene `redo` as well. A step never drafted stays `todo`."""

    later_list = STEP_ORDER[STEP_ORDER.index(step) + 1:]
    project["steps"][step] = DRAFT
    for later in later_list:
        if project["steps"][later] != TODO:
            project["steps"][later] = REDO
    if SCENES in later_list:
        project["scenes"] = {slug: REDO if state != TODO else TODO for slug, state in project["scenes"].items()}
    project["current"] = step

    return project


def set_scene_list(project: dict,
                   slug_list: list[str]) -> dict:
    """Give me the project with its scenes as the plan now lists them: a scene the plan kept keeps its state, a new one
    is `todo`, and one the plan dropped is gone."""

    project["scenes"] = {slug: project["scenes"].get(slug, TODO) for slug in slug_list}

    return project


def find_next_step(project: dict) -> str | None:
    """Give me the first step, in order, that is not approved; None when every step is."""

    return next((step for step in STEP_ORDER if project["steps"][step] != APPROVED), None)


def find_next_scene(project: dict) -> str | None:
    """Give me the first scene, in the plan's order, that is not approved; None when every scene is."""

    return next((slug for slug, state in project["scenes"].items() if state != APPROVED), None)
