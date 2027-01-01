"""The kinds of video "Draft for me" can plan in: the program's video styles (`agent-context/styles/<name>.md`), each with
the line that says what it fits, its types (`agent-context/types/<style>/<type>.md`) with what each changes, and what
its workflow, with a chosen type, tells the planner and the scriptwriter. A paused style is left out."""

from __future__ import annotations

import re
import sys

import repo_paths

sys.path.insert(0, str(repo_paths.D2V_DIR / "src"))
from services import workflow_compile_service  # noqa: E402  (found through the program's `src/` folder added just above)

CONTEXT_DIR = repo_paths.D2V_DIR / "agent-context"         # the playbooks, styles, types and steps a workflow is built from
STYLES_DIR = CONTEXT_DIR / "styles"
PLAN_STEP_IDS = ["enumerate", "script"]                    # the steps whose text shapes the scenes and their words


def _read_fits(text: str) -> str:
    """Give me the style's "Fits:" sentence, joined onto one line, in the words a person reads: a style's file name in
    brackets ("(`large-language-model`)") and its "**Why:**" note with the owner's words are left out, or "" when it
    has none."""

    match = re.search(r"^Fits: (.+?)(?:\n\n|\Z)", text, re.MULTILINE | re.DOTALL)
    if not match:
        return ""
    fits_text = match.group(1).split("**Why:**")[0]
    fits = re.sub(r"\s*\(`[^`]*`\)", "", " ".join(fits_text.split()))
    return fits.replace("`", "")


def list_video_styles() -> list[dict]:
    """Give me every style a video can be planned in, as {name, fits, types, defaultType}, by name, each type as
    {name, changes}, and `defaultType` the type a new video takes, "" for the style as it is; a style marked "Paused:"
    is left out."""

    style_list = []
    for style_file in sorted(STYLES_DIR.glob("*.md")):
        text = style_file.read_text(encoding="utf-8")
        if not text.startswith("# Style:") or re.search(r"^Paused:", text, re.MULTILINE):
            continue
        type_list = workflow_compile_service.list_style_types(context_dir=CONTEXT_DIR, style=style_file.stem)
        default_type = workflow_compile_service.find_default_type(context_dir=CONTEXT_DIR, style=style_file.stem)
        style_list.append({"name": style_file.stem, "fits": _read_fits(text=text), "types": type_list,
                           "defaultType": default_type})

    return style_list


def read_plan_guidance(name: str,
                       video_type: str = "") -> str:
    """Give me what the style's workflow, with its type when one is chosen, tells the planner and the scriptwriter: the
    playbook's, the style's and the type's parts for every step, then their planner and scriptwriter parts; "" for no
    style. An unknown or paused style, a type the style does not have and a type with no style are a `ValueError`."""

    if not name:
        if video_type:
            raise ValueError(f"The type {video_type!r} needs its kind of video: choose the kind of video first.")
        return ""
    style = next((style for style in list_video_styles() if style["name"] == name), None)
    if style is None:
        raise ValueError(f"There is no kind of video named {name!r}.")
    type_name_list = [known["name"] for known in style["types"]]
    if video_type and not type_name_list:
        raise ValueError(f"The kind of video {name!r} has no type {video_type!r}: it has no types.")
    if video_type and video_type not in type_name_list:
        raise ValueError(f"The kind of video {name!r} has no type {video_type!r}: its types are {', '.join(type_name_list)}.")
    workflow = workflow_compile_service.compile_workflow(context_dir=CONTEXT_DIR, style=name, video_type=video_type)

    return workflow_compile_service.render_guidance_for_steps(workflow=workflow, step_id_list=PLAN_STEP_IDS)
