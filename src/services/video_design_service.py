"""The design of a video: the tastes of its style that are designs of one kind of video, and the one drawn at random for it."""

from __future__ import annotations

import random
from pathlib import Path

from models.video_design_errors import VideoDesignError
from services import workflow_compile_service

DESIGNS_SETTING = "random_designs"                            # a style's design setting: the tastes its videos draw one from
TASTE_KEY = "taste"                                           # the design of a video, in its project
TEMPLATE_PROJECT = "styles/examples/{style}/tastes/{design}/template/project.json"   # a design's template, under `agent-context/`


def list_design_names(context_dir: Path,
                      style: str) -> list[str]:
    """Give me the designs a new video of the style draws one from."""

    if workflow_compile_service.find_style_concept(context_dir=context_dir, style=style) is None:
        raise VideoDesignError(f"there is no style {style!r}")
    workflow = workflow_compile_service.compile_workflow(context_dir=context_dir, style=style)
    design_name_list = list(workflow.design.get(DESIGNS_SETTING) or [])
    if not design_name_list:
        raise VideoDesignError(f"the style {style} names no designs to draw from (`{DESIGNS_SETTING}` in styles/{style}.workflow.json)")
    known_name_list = [taste["name"] for taste in workflow_compile_service.list_style_tastes(context_dir=context_dir, style=style)]
    missing_list = [name for name in design_name_list if name not in known_name_list]
    if missing_list:
        raise VideoDesignError(f"the style {style} names the designs {', '.join(missing_list)}, which have no file in tastes/{style}/")

    return design_name_list


def pick_video_design(design_name_list: list[str],
                      asked_name: str = "",
                      kept_name: str = "",
                      chance: random.Random | None = None) -> str:
    """Give me the design of this video: the one asked for, else the one it already has, else one drawn at random."""

    if asked_name and asked_name not in design_name_list:
        raise VideoDesignError(f"there is no design {asked_name!r} for this video: its designs are {', '.join(design_name_list)}")
    if asked_name:
        return asked_name
    if kept_name:                                             # a second call must not give a half-made video another design
        return kept_name

    return (chance or random.SystemRandom()).choice(design_name_list)


def find_template_project(context_dir: Path,
                          style: str,
                          design_name: str) -> Path | None:
    """Give me the project a video of this design starts as a copy of; None when the design has no template."""

    template_file = context_dir / TEMPLATE_PROJECT.format(style=style, design=design_name)

    return template_file if template_file.is_file() else None
