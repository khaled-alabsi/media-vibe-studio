"""The look of a video's drawn pictures: which looks there are, and the one drawn at random for each video."""

from __future__ import annotations

import json
import random

import config
from models.drawing_look_errors import DrawingLookError
from models.drawing_look_spec import DrawingLookSpec

LOOKS_FILE = "base/drawing-looks.json"                        # every look there is, under `agent-context/`
LOOKS_SETTING = "drawing_looks"                               # a style's design setting: the looks its videos choose from
LOOK_KEY = "drawingLook"                                      # the look drawn for a video, in its project


def load_drawing_looks() -> dict[str, DrawingLookSpec]:
    """Give me every look there is, by its name."""

    look_list = json.loads((config.AGENT_CONTEXT_DIR / LOOKS_FILE).read_text(encoding="utf-8-sig"))["looks"]

    return {look["name"]: DrawingLookSpec(name=look["name"], sentence=look["sentence"], paint=look["paint"]) for look in look_list}


def pick_drawing_look(project: dict,
                      name_list: list[str],
                      asked_name: str = "",
                      chance: random.Random | None = None) -> DrawingLookSpec:
    """Give me the look of this video's drawings and write it into the project: the one asked for, else the one it already
    has, else one of `name_list` drawn at random."""

    look_dict = load_drawing_looks()
    if not name_list:
        raise DrawingLookError(f"the style and the taste of this project name no looks to choose from (`{LOOKS_SETTING}` in their design settings)")
    unknown_list = [name for name in name_list if name not in look_dict]
    if unknown_list:
        raise DrawingLookError(f"the style names the looks {', '.join(unknown_list)}, which {LOOKS_FILE} does not hold")
    if asked_name and asked_name not in name_list:
        raise DrawingLookError(f"there is no look {asked_name!r} for this video: its looks are {', '.join(name_list)}")
    kept_name = str(project.get(LOOK_KEY) or "")
    if not asked_name and kept_name in name_list:             # a second call must not give half the pictures another look
        return look_dict[kept_name]
    project[LOOK_KEY] = asked_name or (chance or random.SystemRandom()).choice(name_list)

    return look_dict[project[LOOK_KEY]]


def list_refusals(project: dict,
                  name_list: list[str]) -> list[str]:
    """Give me why the video has no look for its drawings, in one sentence; empty when it has one of `name_list`."""

    look_name = str(project.get(LOOK_KEY) or "")
    if look_name in name_list:
        return []
    fault = f"names the look {look_name!r} for its drawings" if look_name else "does not name the look of its drawings"

    return [f"the project {fault}, while every video of its style takes one of {', '.join(name_list)} at random: run `mvs pick-drawing-look "
            f"<project.json>` and make the drawings in the look it names; for drawings that exist already, name theirs with `--look`"]
