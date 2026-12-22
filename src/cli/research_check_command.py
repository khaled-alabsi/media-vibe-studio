"""`mvs check-research FOLDER`: whether a finished research can be used by a worker that has only its files: every event with its
sources and its media, every file with its row, its description and its words."""

from __future__ import annotations

import argparse
from pathlib import Path

from services import research_check_service


def add_research_check_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("folder", type=Path, help="the folder that holds research-note.md and media/")


def cmd_check_research(args: argparse.Namespace) -> int:
    """Print what the research is missing; exit 0 when nothing is, 1 when something is, 2 when there is no such folder."""

    if not args.folder.is_dir():
        print(f"MISSING: {args.folder}")
        return 2
    fault_list = research_check_service.find_research_faults(research_folder=args.folder)
    for fault in fault_list:
        print(f"- {fault}")
    print(f"{len(fault_list)} faults" if fault_list else "The research is whole.")

    return 1 if fault_list else 0
