"""`mvs check-script FILE`: the faults of a finished script a program can count, so the checker who reads it looks only for the
others."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import config
from services import script_check_service, sentence_share_service, studio_project_service, workflow_compile_service

JSON_SCRIPT = ".json"                                         # a script of video-playbooks, whose own check reads all the rest
STYLE_IN_TITLE = re.compile(r"^# Script\b.*\bstyle `(?P<style>[\w-]+)`", re.M)   # `# Script: Mara, part 1 of 2 (style `star-trek`), draft 1`


def add_script_check_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("script_file", type=Path, metavar="FILE",
                        help="the script, such as script.md; a script.json is checked only for sentences other finished videos say")
    parser.add_argument("--seconds", dest="narration_seconds", type=float, default=script_check_service.SHORT_NARRATION_S,
                        metavar="N", help="the longest the whole narration may last (default: %(default).0f, a Short)")


def find_script_demands(script_text: str) -> tuple[float, bool, bool]:
    """Give me what the style in the script's title asks of its words: the least seconds they last (0 for none), whether they
    introduce and tell a character of a film or a series, and whether they introduce the real person they are about. A title with no
    known style asks for none of them."""

    title = STYLE_IN_TITLE.search(script_text)
    style = title.group("style") if title else ""
    playbook = workflow_compile_service.find_style_playbook(context_dir=config.AGENT_CONTEXT_DIR, style=style)
    if not playbook:
        return 0.0, False, False
    project = {"playbook": playbook, "videoStyle": style}
    shortest_seconds = studio_project_service.find_shortest_seconds(project)
    is_character_told = studio_project_service.is_character_told(project)
    is_person_introduced = studio_project_service.is_person_introduced(project)

    return shortest_seconds, is_character_told, is_person_introduced


def cmd_check_script(args: argparse.Namespace) -> int:
    """Print each fault of the script; exit 0 when there is none, 1 when there is one, 2 when there is no such file."""

    if not args.script_file.is_file():
        print(f"MISSING: {args.script_file}")
        return 2
    script_text = args.script_file.read_text(encoding="utf-8")
    if args.script_file.suffix == JSON_SCRIPT:
        fault_list = []
        line_list = sentence_share_service.list_narrator_lines(json.loads(script_text))
    else:
        shortest_seconds, is_character_told, is_person_introduced = find_script_demands(script_text)
        fault_list = script_check_service.find_script_faults(script_text=script_text,
                                                             narration_seconds=args.narration_seconds,
                                                             shortest_seconds=shortest_seconds,
                                                             is_character_told=is_character_told,
                                                             is_person_introduced=is_person_introduced)
        line_list = script_check_service.list_spoken_lines(script_text)
    fault_list += sentence_share_service.find_shared_sentences(line_list=line_list,
                                                               sample_folder=studio_project_service.FINISHED_VIDEO_DIR)
    for fault in fault_list:
        print(f"- {fault}")
    print(f"{len(fault_list)} faults" if fault_list else "The program finds no fault in the script.")

    return 1 if fault_list else 0
