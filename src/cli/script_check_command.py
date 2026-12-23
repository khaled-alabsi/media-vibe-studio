"""`mvs check-script FILE`: the faults of a finished script a program can count, so the checker who reads it looks only for the
others."""

from __future__ import annotations

import argparse
from pathlib import Path

from services import script_check_service, sentence_share_service, studio_project_service


def add_script_check_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("script_file", type=Path, metavar="FILE", help="the script, such as script.md")
    parser.add_argument("--seconds", dest="narration_seconds", type=float, default=script_check_service.SHORT_NARRATION_S,
                        metavar="N", help="the longest the whole narration may last (default: %(default).0f, a Short)")


def cmd_check_script(args: argparse.Namespace) -> int:
    """Print each fault of the script; exit 0 when there is none, 1 when there is one, 2 when there is no such file."""

    if not args.script_file.is_file():
        print(f"MISSING: {args.script_file}")
        return 2
    script_text = args.script_file.read_text(encoding="utf-8")
    fault_list = script_check_service.find_script_faults(script_text=script_text, narration_seconds=args.narration_seconds)
    fault_list += sentence_share_service.find_shared_sentences(line_list=script_check_service.list_spoken_lines(script_text),
                                                               sample_folder=studio_project_service.FINISHED_VIDEO_DIR)
    for fault in fault_list:
        print(f"- {fault}")
    print(f"{len(fault_list)} faults" if fault_list else "The program finds no fault in the script.")

    return 1 if fault_list else 0
