"""The kinds of video "Draft for me" can plan in: the program's video styles (`agent-context/styles/<name>.md`), each with
the line that says what it fits and what its workflow tells the planner and the scriptwriter. A paused style is left
out."""

from __future__ import annotations

import re
import sys

import repo_paths

sys.path.insert(0, str(repo_paths.D2V_DIR / "src"))
from services import workflow_compile_service  # noqa: E402  (found through the program's `src/` folder added just above)

CONTEXT_DIR = repo_paths.D2V_DIR / "agent-context"         # the concepts, styles, tastes and steps a workflow is built from
STYLES_DIR = CONTEXT_DIR / "styles"
PLAN_STEP_IDS = ["enumerate", "script"]                    # the steps whose text shapes the scenes and their words


def _read_fits(text: str) -> str:
    """Give me the style's "Fits:" sentence, joined onto one line, in the words a person reads: a style's file name in
    brackets ("(`large-language-model`)") is left out, or "" when it has none."""

    match = re.search(r"^Fits: (.+?)(?:\n\n|\Z)", text, re.MULTILINE | re.DOTALL)
    if not match:
        return ""
    fits = re.sub(r"\s*\(`[^`]*`\)", "", " ".join(match.group(1).split()))
    return fits.replace("`", "")


def list_video_styles() -> list[dict]:
    """Give me every style a video can be planned in, as {name, fits}, by name; a style marked "Paused:" is left out."""

    style_list = []
    for style_file in sorted(STYLES_DIR.glob("*.md")):
        text = style_file.read_text(encoding="utf-8")
        if not text.startswith("# Style:") or re.search(r"^Paused:", text, re.MULTILINE):
            continue
        style_list.append({"name": style_file.stem, "fits": _read_fits(text=text)})

    return style_list


def read_plan_guidance(name: str) -> str:
    """Give me what the style's workflow tells the planner and the scriptwriter: the concept's and the style's parts for
    every step, then their planner and scriptwriter parts; "" for no style. An unknown or paused style is a
    `ValueError`."""

    if not name:
        return ""
    if name not in {style["name"] for style in list_video_styles()}:
        raise ValueError(f"There is no kind of video named {name!r}.")
    workflow = workflow_compile_service.compile_workflow(context_dir=CONTEXT_DIR, style=name)

    return workflow_compile_service.render_guidance_for_steps(workflow=workflow, step_id_list=PLAN_STEP_IDS)
