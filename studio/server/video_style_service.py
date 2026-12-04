"""The kinds of video "Draft for me" can plan in: the program's video styles (`agent-context/styles/<name>.md`), each with
the line that says what it fits and the parts of it the planner and the scriptwriter follow. A paused style is left out."""

from __future__ import annotations

import re

import repo_paths

STYLES_DIR = repo_paths.D2V_DIR / "agent-context" / "styles"
PLAN_SECTION_NAMES = ("For every worker", "Planner", "Scriptwriter")   # the parts that shape the scenes and their words
MAX_GUIDANCE_CHARS = 6000                                  # the style's parts sent to the model, cut after this
SECTION_HEAD = re.compile(r"^## (.+?)\s*$", re.MULTILINE)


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
    """Give me what the style tells the planner and the scriptwriter (its parts for every worker, the planner and the
    scriptwriter), cut to `MAX_GUIDANCE_CHARS`; "" for no style. An unknown or paused style is a `ValueError`."""

    if not name:
        return ""
    if name not in {style["name"] for style in list_video_styles()}:
        raise ValueError(f"There is no kind of video named {name!r}.")
    text = (STYLES_DIR / f"{name}.md").read_text(encoding="utf-8")
    head_list = list(SECTION_HEAD.finditer(text))
    part_list = []
    for index, head in enumerate(head_list):
        if head.group(1) in PLAN_SECTION_NAMES:
            end = head_list[index + 1].start() if index + 1 < len(head_list) else len(text)
            part_list.append(text[head.start():end].strip())

    return "\n\n".join(part_list)[:MAX_GUIDANCE_CHARS]
