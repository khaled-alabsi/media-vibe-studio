"""`mvs check-tall FILE...`: whether each video or picture is really tall, read from its pixels, never from what a run
says it made."""

from __future__ import annotations

import argparse
from pathlib import Path

from services import tall_check_service


def add_tall_check_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("paths", nargs="+", type=Path, help="a video (.mp4) or a picture (.png, .jpg) to check")


def cmd_check_tall(args: argparse.Namespace) -> int:
    """Print each file's tall check; exit 0 when every file is tall, 1 when one is not, 2 when one is missing."""

    exit_code = 0
    for path in args.paths:
        if not path.is_file():
            print(f"MISSING: {path}")
            exit_code = 2
            continue
        result = tall_check_service.check_file(path)
        print(result.render_report())
        if not result.is_tall and exit_code == 0:
            exit_code = 1

    return exit_code
