"""The design of a video: the tastes of its style that are designs of the whole video, chosen by its main character or its main topic
(constitution rule 44)."""

from __future__ import annotations

import re
from pathlib import Path

from models.video_design_errors import VideoDesignError
from services import workflow_compile_service

DESIGNS_SETTING = "video_designs"                             # a style's design setting: the tastes that are designs of its whole video
TASTE_KEY = "taste"                                           # the design of a video, in its project
REASON_KEY = "tasteReason"                                    # why the design fits the video's story, in its project
OPENING_KEY = "openingMeaning"                                # what a fresh reader said of the opening's picture, in its project
SMALLEST_REASON_WORDS = 8                                     # "it fits" is no reason: it names something of the story and of the design
TEMPLATE_PROJECT = "styles/examples/{style}/tastes/{design}/template/project.json"   # a design's template, under `agent-context/`
THEME_LINES = {"atmosphere": re.compile(r"^Atmosphere: (.+?)(?:\n\n|\Z)", re.M | re.S),   # each up to the blank line after it
               "feeling": re.compile(r"^Feeling: (.+?)(?:\n\n|\Z)", re.M | re.S),
               "look": re.compile(r"^Look: (.+?)(?:\n\n|\Z)", re.M | re.S),
               "themes": re.compile(r"^Themes: (.+?)(?:\n\n|\Z)", re.M | re.S),
               "not_for": re.compile(r"^Not for: (.+?)(?:\n\n|\Z)", re.M | re.S)}


def _find_reason_fault(reason: str) -> str:
    """Tell me what is missing in the reason a design was chosen for; empty when nothing is."""

    if len(reason.split()) >= SMALLEST_REASON_WORDS:
        return ""

    return (f"say in at least {SMALLEST_REASON_WORDS} words why the design fits this story: name something of the story, "
            "and what in the design's atmosphere or themes it matches")


def list_design_names(context_dir: Path,
                      style: str) -> list[str]:
    """Give me the designs the worker of a new video of the style chooses one from."""

    if workflow_compile_service.find_style_concept(context_dir=context_dir, style=style) is None:
        raise VideoDesignError(f"there is no style {style!r}")
    workflow = workflow_compile_service.compile_workflow(context_dir=context_dir, style=style)
    design_name_list = list(workflow.design.get(DESIGNS_SETTING) or [])
    if not design_name_list:
        raise VideoDesignError(f"the style {style} names no designs to choose from (`{DESIGNS_SETTING}` in styles/{style}.workflow.json)")
    known_name_list = [taste["name"] for taste in workflow_compile_service.list_style_tastes(context_dir=context_dir, style=style)]
    missing_list = [name for name in design_name_list if name not in known_name_list]
    if missing_list:
        raise VideoDesignError(f"the style {style} names the designs {', '.join(missing_list)}, which have no file in tastes/{style}/")

    return design_name_list


def load_design_themes(context_dir: Path,
                       style: str,
                       design_name: str) -> dict[str, str]:
    """Give me the design's description: the place one feels to be in (`atmosphere`), what it leaves in the viewer (`feeling`), its colours,
    materials and movement (`look`), the characters and topics it fits (`themes`) and those it does not (`not_for`)."""

    design_text = (context_dir / "tastes" / style / f"{design_name}.md").read_text(encoding="utf-8")
    theme_dict = {}
    for name, line in THEME_LINES.items():
        found = line.search(design_text)
        if found is None:
            line_name = name.replace("_", " ").capitalize()
            raise VideoDesignError(f"the design {design_name} has no line `{line_name}: ...`: write it into tastes/{style}/{design_name}.md")
        theme_dict[name] = " ".join(found.group(1).split())

    return theme_dict


def check_design_choice(design_name_list: list[str],
                        asked_name: str,
                        reason: str) -> None:
    """Refuse a design the style does not have, and a choice that does not say why it fits the story."""

    if asked_name not in design_name_list:
        raise VideoDesignError(f"there is no design {asked_name!r} for this video: its designs are {', '.join(design_name_list)}")
    reason_fault = _find_reason_fault(reason)
    if reason_fault:
        raise VideoDesignError(reason_fault)


def find_template_project(context_dir: Path,
                          style: str,
                          design_name: str) -> Path | None:
    """Give me the project a video of this design starts as a copy of; None when the design has no template."""

    template_file = context_dir / TEMPLATE_PROJECT.format(style=style, design=design_name)

    return template_file if template_file.is_file() else None


def list_refusals(project: dict,
                  design_name_list: list[str]) -> list[str]:
    """Give me what a new video's project lacks about its design, when its style has several, one sentence each."""

    command = f"`mvs pick-design {project.get('videoStyle')}` lists each design with its atmosphere, feeling, look and themes"
    design_name = str(project.get(TASTE_KEY) or "")
    if design_name not in design_name_list:
        return [f"nobody chose a design for this video: its style has {', '.join(design_name_list)}, and {command}; "
                "take the one that fits the story"]
    reason_fault = _find_reason_fault(str(project.get(REASON_KEY) or ""))
    if reason_fault:
        return [f"the project does not say why the design {design_name} was chosen (`{REASON_KEY}`): {reason_fault}; {command}"]
    if len(str(project.get(OPENING_KEY) or "").split()) < SMALLEST_REASON_WORDS:
        return [f"nobody tested what the opening's picture means (`{OPENING_KEY}`): show a fresh reader the first scene's still with the words "
                "spoken in it and nothing else, and ask why the design's thing stands there and what it has to do with these words. Write "
                f"the answer into the project in at least {SMALLEST_REASON_WORDS} words; when the reader has none, let the person's photo fill "
                "the screen and bring the design in at the sentence that tells of its thing (constitution rule 44, step 3)"]

    return []
