"""`main.py make-presenter-clip --face F --audio A --output O`: make the presenter speaking one scene's narration on this
machine, for another machine of the network that cannot make it now (`presenter_service` calls it over SSH), and print
the clip made. No other machine is asked in turn."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from services import machine_host_service
from services import presenter_service

NOT_MADE_EXIT = 3                                # the caller reads it as "not made here now", the reason on the last line


def add_presenter_clip_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--face", type=Path, required=True, help="the face's picture, front on, head and shoulders")
    parser.add_argument("--audio", type=Path, required=True, help="the scene's narration, a WAV file")
    parser.add_argument("--output", type=Path, required=True, help="the MP4 to write the clip to")
    parser.add_argument("--free-gpu", dest="may_free_gpu", action="store_true",
                        help="the language model this machine's LM Studio holds is the caller's: it may be unloaded for "
                             "the clip and loaded again after it, while nothing else here uses it")


def cmd_make_presenter_clip(args: argparse.Namespace) -> int:
    """Make the clip, print `clip: {"path": ...}` and exit 0; print why and exit 3 when it cannot be made on this
    machine now."""

    # a run of this machine's own may load its language model at its next call, beside FlashHead's 8 GB: never then
    run_reason = machine_host_service.find_run_on_this_machine()
    if run_reason:
        print(f"not made: {run_reason}", flush=True)
        return NOT_MADE_EXIT
    keep_reason = machine_host_service.find_reason_to_keep_gpu() if args.may_free_gpu else None
    if keep_reason:
        print(f"  gpu: left loaded: {keep_reason}", flush=True)
    output_path = args.output.resolve()
    if not output_path.is_file():
        output_path.parent.mkdir(parents=True, exist_ok=True)
        try:
            presenter_service.make_clip_here(face_path=args.face.resolve(),
                                             audio_path=args.audio.resolve(),
                                             clip_path=output_path,
                                             may_free_gpu=args.may_free_gpu and keep_reason is None)
        except presenter_service.PresenterNotMade as refused:
            print(f"not made: {refused}", flush=True)
            return NOT_MADE_EXIT
    print(presenter_service.RESULT_PREFIX + json.dumps({"path": str(output_path)}), flush=True)

    return 0
