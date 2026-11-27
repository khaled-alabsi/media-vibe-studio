"""`mvs reset-to N --output <run folder>`: every phase after N removed from a run folder, its files and its
progress, as if it had never run. Without `--yes` it only lists what it would remove."""

from __future__ import annotations

import argparse
from pathlib import Path

from services import run_operations_service

__all__ = ["add_reset_arguments", "cmd_reset_to"]


def add_reset_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("phase", type=int, metavar="N",
                        help="the last phase to keep; every phase after it is removed. 0 removes every phase")
    parser.add_argument("--output", dest="output_root", type=Path, required=True,
                        help="the run folder to reset, as `run --output` names it")
    parser.add_argument("--yes", dest="is_confirmed", action="store_true",
                        help="remove them; without it the command only lists what it would remove")


def cmd_reset_to(args: argparse.Namespace) -> int:
    """0 on a reset or a listing, 2 when the line cannot be carried out. The work and its words are
    `run_operations_service.reset_run_to_phase`'s, which the control plane's page calls too."""

    result = run_operations_service.reset_run_to_phase(args.output_root.expanduser().resolve(), args.phase,
                                                      args.is_confirmed)
    if result.lines:
        (args.logger.info if result.exit_code == 0 else args.logger.error)(result.output)

    return result.exit_code
