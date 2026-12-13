#!/usr/bin/env python3
"""Checks the links between concepts, styles and tastes in agent-context/ and prints every broken one, and every
concept, style and taste whose workflow cannot be built from the step packet (`agent-context/steps/`).

Usage: python scripts/check_concepts.py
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
    concept_texts = {path.stem: path.read_text(encoding="utf-8") for path in (CONTEXT / "concepts").glob("*.md")
                     if path.stem != "README"}
    style_texts = {path.stem: path.read_text(encoding="utf-8") for path in (CONTEXT / "styles").glob("*.md")}
    for name, text in style_texts.items():
        concept_line = re.search(r"^Concept: `([a-z-]+)`", text, re.M)
        if not concept_line:
            problems.append(f"styles/{name}.md has no `Concept:` line")
            continue
        concept = concept_line.group(1)
        if concept not in concept_texts:
            problems.append(f"styles/{name}.md names the concept `{concept}`, which has no file")
        elif f"`{name}`" not in concept_texts[concept]:
            problems.append(f"concepts/{concept}.md does not list the style `{name}`")
        listed = re.search(r"Tastes: (.*?)\n\n", text, re.S)
        for taste_path in sorted((CONTEXT / "tastes" / name).glob("*.md")) if (CONTEXT / "tastes" / name).is_dir() else []:
            if f"`{taste_path.stem}`" not in (listed.group(1) if listed else ""):
                problems.append(f"styles/{name}.md does not list its taste `{taste_path.stem}`")
    for taste_dir in (CONTEXT / "tastes").iterdir():
        if taste_dir.name not in style_texts:
            problems.append(f"tastes/{taste_dir.name}/ has no style of that name")
            continue
        style_headings = headings(style_texts[taste_dir.name])
        for taste_path in taste_dir.glob("*.md"):
            taste = taste_path.read_text(encoding="utf-8")
            if not re.search(rf"^Style: `{re.escape(taste_dir.name)}`", taste, re.M):
                problems.append(f"{taste_path.relative_to(CONTEXT)} has no `Style: `{taste_dir.name}`` line")
            if not re.search(r"^Changes: ", taste, re.M):
                problems.append(f"{taste_path.relative_to(CONTEXT)} has no `Changes:` line")
            for part in sorted(headings(taste) - style_headings):
                problems.append(f"{taste_path.relative_to(CONTEXT)} changes the part `{part}`, which its style does not have")
    problems.extend(workflow_compile_service.find_workflow_problems(context_dir=CONTEXT))
    return problems


if __name__ == "__main__":
    found = find_problems()
    for line in found:
        print(line)
    sys.exit(1 if found else 0)
