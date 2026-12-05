"""`answer` hands the request a run is waiting on its answer: the JSON object a harness agent wrote for it."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import config
from models.harness_errors import HarnessNotWaiting
from services import harness_pipe_service

__all__ = ["cmd_answer", "add_answer_arguments"]

WAIT_DEFAULT_S = 3600.0                                       # a render and a review take minutes; a run's end comes too


def add_answer_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--file", dest="answer_file", required=True,
                        help="the answer: one JSON object matching the schema at the end of the request")
    parser.add_argument("--wait", dest="wait_s", type=float, nargs="?", const=WAIT_DEFAULT_S, default=None,
                        help="after sending, wait until the run asks its next request or ends, and print which "
                             f"(up to this many seconds, {WAIT_DEFAULT_S:.0f} when no number is given)")


def _wait_for_next(args: argparse.Namespace,
                   handles: harness_pipe_service.NoticeHandles) -> int:
    """Print what the run does next: the worker it waits for, or that it ended. 3 when it says nothing in time."""

    notice = harness_pipe_service.wait_for_notice(handles, args.wait_s)
    if notice is None:
        args.logger.error(f"the run asked nothing and did not end within {args.wait_s:.0f} s; read its console")
        return 3
    args.logger.info(notice)

    return 0


def cmd_answer(args: argparse.Namespace) -> int:
    """Send the answer to the waiting run: 0 when it took it, 2 for an answer that is not one JSON object, 1 when no
    run waits. With `--wait`, then print the next request's worker or the run's end; 3 when neither comes in time."""

    try:
        answer_text = Path(args.answer_file).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as unreadable:
        args.logger.error(f"{args.answer_file} cannot be read ({unreadable}); nothing was sent")
        return 2
    try:
        answer = json.loads(answer_text)
    except json.JSONDecodeError as broken:
        args.logger.error(f"{args.answer_file} is not JSON ({broken}); nothing was sent")
        return 2
    if not isinstance(answer, dict):
        args.logger.error(f"{args.answer_file} holds a JSON {type(answer).__name__}, not one object; nothing was sent")
        return 2
    request_path = config.HARNESS_DIR / "request.md"
    mismatch = (harness_pipe_service.find_answer_mismatch(request_path.read_text(encoding="utf-8"), answer)
                if request_path.is_file() else None)
    if mismatch:
        args.logger.error(f"{mismatch}; nothing was sent")
        return 2
    # the listener opens before the answer goes out, so the run's next notice cannot come before anyone reads it
    handles = harness_pipe_service.open_notice_handles(config.HARNESS_DIR) if args.wait_s is not None else None
    try:
        harness_pipe_service.send_answer(harness_pipe_service.build_pipe_path(config.HARNESS_DIR), answer_text)
    except HarnessNotWaiting as nobody:
        if handles is not None:
            harness_pipe_service.wait_for_notice(handles, 0.0)  # closes the listening ends
        args.logger.error(str(nobody))
        return 1
    args.logger.info(f"answer sent: {args.answer_file}")

    return _wait_for_next(args, handles) if handles is not None else 0
