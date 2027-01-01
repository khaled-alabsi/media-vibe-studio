#!/usr/bin/env python3
"""Checks the links between playbooks, styles and types in agent-context/ and prints every broken one, and every
playbook, style and type whose workflow cannot be built from the step packet (`agent-context/steps/`).

Usage: python scripts/check_playbooks.py
Prints one line per problem and nothing when all is well; the exit code is 1 when there is a problem.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

CONTEXT = Path(__file__).resolve().parent.parent / "agent-context"
sys.path.insert(0, str(CONTEXT.parent / "src"))  # the program's own modules, for the workflow compiler

from services import workflow_compile_service  # noqa: E402  (found through the program's `src/` folder added above)


def headings(text: str) -> set[str]:
    return {line[3:].strip().removesuffix(workflow_compile_service.REPLACES_MARK) for line in text.splitlines()
            if line.startswith("## ")}


def find_problems() -> list[str]:
    problems: list[str] = []
    playbook_texts = {path.stem: path.read_text(encoding="utf-8") for path in (CONTEXT / "playbooks").glob("*.md")
                     if path.stem != "README"}
    style_texts = {path.stem: path.read_text(encoding="utf-8") for path in (CONTEXT / "styles").glob("*.md")}
    for name, text in style_texts.items():
        playbook_line = re.search(r"^Playbook: `([a-z-]+)`", text, re.M)
        if not playbook_line:
            problems.append(f"styles/{name}.md has no `Playbook:` line")
            continue
        playbook = playbook_line.group(1)
        if playbook not in playbook_texts:
            problems.append(f"styles/{name}.md names the playbook `{playbook}`, which has no file")
        elif f"`{name}`" not in playbook_texts[playbook]:
            problems.append(f"playbooks/{playbook}.md does not list the style `{name}`")
        listed = re.search(r"Types:(.*?)\n\n", text, re.S)
        for type_path in sorted((CONTEXT / "types" / name).glob("*.md")) if (CONTEXT / "types" / name).is_dir() else []:
            if f"`{type_path.stem}`" not in (listed.group(1) if listed else ""):
                problems.append(f"styles/{name}.md does not list its type `{type_path.stem}`")
    for type_dir in (CONTEXT / "types").iterdir():
        if type_dir.name not in style_texts:
            problems.append(f"types/{type_dir.name}/ has no style of that name")
            continue
        style_headings = headings(style_texts[type_dir.name])
        for type_path in type_dir.glob("*.md"):
            type_text = type_path.read_text(encoding="utf-8")
            if not re.search(rf"^Style: `{re.escape(type_dir.name)}`", type_text, re.M):
                problems.append(f"{type_path.relative_to(CONTEXT)} has no `Style: `{type_dir.name}`` line")
            if not re.search(r"^Changes: ", type_text, re.M):
                problems.append(f"{type_path.relative_to(CONTEXT)} has no `Changes:` line")
            for part in sorted(headings(type_text) - style_headings):
                problems.append(f"{type_path.relative_to(CONTEXT)} changes the part `{part}`, which its style does not have")
    problems.extend(workflow_compile_service.find_workflow_problems(context_dir=CONTEXT))
    return problems


if __name__ == "__main__":
    found = find_problems()
    for line in found:
        print(line)
    sys.exit(1 if found else 0)
