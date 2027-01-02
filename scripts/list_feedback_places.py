#!/usr/bin/env python3
"""List every place that can speak of a remark on a video, so that none of them goes on teaching the old way.

Usage: python scripts/list_feedback_places.py <playbook> <word> [<word> ...] [--also <file or folder> ...]

Give it the words the instructions use for the thing of the remark (for an opening: opening introduction title "first sentence").
It prints one line for each part of the playbook, its steps, its styles, their types, templates and examples, the files every video
reads, each finished video of the playbook, and each file named with --also. The places that hold one of the words come first, with
their line numbers; the others follow, since a place can say the same thing in other words. It changes nothing.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO_MARKER = "main.py"                                   # only the repository's root holds the program's entry file
TEXT_SUFFIX_LIST = [".md", ".json"]
MOST_LINES_SHOWN = 12                                     # a place with more hits is read whole anyway


def _find_repository() -> Path:
    """Give me the repository's root: the first folder above this file that holds the program's entry file."""

    for folder in Path(__file__).resolve().parents:
        if (folder / REPO_MARKER).is_file():
            return folder
    raise FileNotFoundError(f"no folder above {__file__} holds {REPO_MARKER}")


REPOSITORY = _find_repository()
sys.path.insert(0, str(REPOSITORY / "src"))               # the program's own modules, for the workflow compiler

from services import workflow_compile_service  # noqa: E402  (found through the program's `src/` folder added above)


def _find_hit_lines(line_list: list[str],
                    word_list: list[str],
                    first_number: int = 1) -> list[int]:
    """Give me the numbers of the lines that hold one of the words, in capitals or not."""

    lowered_word_list = [word.lower() for word in word_list]

    return [number for number, line in enumerate(line_list, start=first_number)
            if any(word in line.lower() for word in lowered_word_list)]


def _list_file_places(path: Path,
                      root: Path,
                      word_list: list[str]) -> list[tuple[str, list[int]]]:
    """Give me the places of one file with their hits: each `## ` part of a text, or the whole file when it has none."""

    name = path.relative_to(root).as_posix() if path.is_relative_to(root) else str(path)
    line_list = path.read_text(encoding="utf-8").splitlines()
    start_list = [index for index, line in enumerate(line_list) if line.startswith("## ")] if path.suffix == ".md" else []
    if not start_list:
        return [(name, _find_hit_lines(line_list=line_list, word_list=word_list))]
    place_list = [(f"{name}, its top", _find_hit_lines(line_list=line_list[:start_list[0]], word_list=word_list))]
    for start, end in zip(start_list, [*start_list[1:], len(line_list)]):
        hit_list = _find_hit_lines(line_list=line_list[start:end], word_list=word_list, first_number=start + 1)
        place_list.append((f"{name}, \"{line_list[start][3:].strip()}\"", hit_list))

    return place_list


def _list_text_files(path: Path) -> list[Path]:
    """Give me the file itself, or every text file in the folder."""

    if path.is_file():
        return [path]
    if not path.is_dir():
        raise FileNotFoundError(f"{path} does not exist: name a file or a folder with --also")

    return sorted(found for found in path.rglob("*") if found.suffix in TEXT_SUFFIX_LIST)


def _list_finished_videos(root: Path,
                          style_list: list[str]) -> list[str]:
    """Give me the folder of each project of these styles that has a finished video."""

    name_list = []
    for project_path in sorted((root / "output").glob("*/project.json")):
        style = json.loads(project_path.read_text(encoding="utf-8")).get("videoStyle", "")
        if style in style_list and any((project_path.parent / "full").glob("*.mp4")):
            name_list.append(project_path.parent.relative_to(root).as_posix())

    return name_list


def list_places(root: Path,
                playbook: str,
                word_list: list[str],
                also_list: list[Path]) -> tuple[list[tuple[str, list[int]]], list[str]]:
    """Give me every place of the playbook with the lines that hold one of the words, and its finished videos."""

    context_dir = root / "agent-context"
    playbook_path = context_dir / "playbooks" / f"{playbook}.md"
    if not playbook_path.is_file():
        raise FileNotFoundError(f"there is no playbook {playbook!r}: {playbook_path} does not exist")

    # 1. The playbook, and the files of its steps in any of its styles
    style_list = workflow_compile_service.list_playbook_styles(context_dir=context_dir, playbook=playbook)
    workflow_list = [workflow_compile_service.compile_workflow(context_dir=context_dir, playbook=playbook)]
    workflow_list += [workflow_compile_service.compile_workflow(context_dir=context_dir, style=style) for style in style_list]
    step_id_list = list(dict.fromkeys(step.id for workflow in workflow_list for step in workflow.steps))
    path_list = [playbook_path, *(context_dir / "steps" / step_id / "step.json" for step_id in step_id_list)]

    # 2. Its styles, their types, templates and examples
    for style in style_list:
        path_list.append(context_dir / "styles" / f"{style}.md")
        for folder in (context_dir / "types" / style, context_dir / "styles" / "examples" / style):
            path_list += _list_text_files(path=folder) if folder.is_dir() else []

    # 3. What every video reads, and what the caller names
    path_list += sorted((context_dir / "base").glob("*.md"))
    for also in also_list:
        path_list += _list_text_files(path=also)
    place_list = [place for path in dict.fromkeys(path_list) for place in _list_file_places(path=path, root=root, word_list=word_list)]

    return place_list, _list_finished_videos(root=root, style_list=style_list)


def render_places(place_list: list[tuple[str, list[int]]],
                  video_list: list[str]) -> str:
    """Give me the list as text: the places that hold a word first, then the others, then the finished videos."""

    line_list = ["Places that hold one of the words:"]
    for name, hit_list in place_list:
        if hit_list:
            shown = ", ".join(str(number) for number in hit_list[:MOST_LINES_SHOWN])
            more = f" and {len(hit_list) - MOST_LINES_SHOWN} more" if len(hit_list) > MOST_LINES_SHOWN else ""
            line_list.append(f"[ ] {name}: line {shown}{more}")
    line_list.append("Places that hold none of them:")
    line_list += [f"[ ] {name}" for name, hit_list in place_list if not hit_list]
    line_list.append("Finished videos of this playbook:")
    line_list += [f"[ ] {name}" for name in video_list]

    return "\n".join(line_list)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("playbook", help="the playbook of the video, such as discovery")
    parser.add_argument("words", nargs="+", help="the words the instructions use for the thing of the remark")
    parser.add_argument("--also", nargs="+", type=Path, default=[], help="more files or folders that speak of such videos")
    arguments = parser.parse_args()
    found_place_list, found_video_list = list_places(root=REPOSITORY,
                                                     playbook=arguments.playbook,
                                                     word_list=arguments.words,
                                                     also_list=[path.resolve() for path in arguments.also])
    print(render_places(place_list=found_place_list, video_list=found_video_list))
