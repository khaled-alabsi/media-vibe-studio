"""`main.py draw-picture --words W --kind scene|cutout --description D`: draw one picture on this machine by the code a
run uses, for another machine of the network that cannot draw it now (`picture_host_service` calls it over SSH), and
print what was made. The description is the one the caller's picture writer and critic agreed, so no worker is asked
here, and no other machine is asked in turn."""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

from models.image_generation_errors import PictureNotMadeError
from services import image_generation_service
from services import machine_host_service
from services import picture_host_service

KIND_LIST = ("scene", "cutout")                  # a whole picture, or one thing cut out of its screen
NOT_DRAWN_EXIT = 3                               # the caller reads it as "not drawn here now", the reason on the last line


def add_draw_picture_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--words", required=True,
                        help="the picture's words, as a scene names it (`scene:<words>`, `make:<words>`)")
    parser.add_argument("--kind", required=True, choices=KIND_LIST,
                        help="scene: a whole picture; cutout: one thing cut out of its screen")
    parser.add_argument("--description", default="",
                        help="the full description the picture writer and critic agreed; the words alone when left out")
    parser.add_argument("--free-gpu", dest="may_free_gpu", action="store_true",
                        help="the language model this machine's LM Studio holds is the caller's: it may be unloaded for "
                             "the drawing and loaded again after it, while nothing else here uses it")
    parser.add_argument("--out", type=Path, default=None, help="also copy the picture to this file")


def cmd_draw_picture(args: argparse.Namespace) -> int:
    """Draw the picture, print `picture: {"path": ..., "credit": ...}` and exit 0; print why and exit 3 when it cannot
    be drawn on this machine now."""

    keep_reason = machine_host_service.find_reason_to_keep_gpu() if args.may_free_gpu else None
    if keep_reason:
        print(f"  gpu: left loaded: {keep_reason}", flush=True)
    may_free_gpu = args.may_free_gpu and keep_reason is None
    description = args.description.strip()
    previous = image_generation_service.set_picture_describer(lambda words, draws: description or None)
    try:
        if args.kind == "scene":
            made = image_generation_service.build_generated_scene(words=args.words,
                                                                  may_free_gpu=may_free_gpu,
                                                                  may_ask_hosts=False)
        else:
            made = image_generation_service.build_generated_cutout(words=args.words,
                                                                   may_free_gpu=may_free_gpu,
                                                                   may_ask_hosts=False)
    except PictureNotMadeError as refused:
        print(f"not drawn: {refused.detail}" + (f" ({keep_reason})" if keep_reason else ""), flush=True)

        return NOT_DRAWN_EXIT
    finally:
        image_generation_service.set_picture_describer(previous)
    if args.out is not None:
        shutil.copyfile(made.path, args.out)
    result = {"path": str(Path(made.path).resolve()), "credit": made.credit}
    print(picture_host_service.RESULT_PREFIX + json.dumps(result), flush=True)

    return 0
