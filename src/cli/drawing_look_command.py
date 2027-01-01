"""`mvs pick-drawing-look PROJECT` and `mvs paint-drawings PICTURE...`: the look of a video's drawings, chosen at random once for
the video, and the painting of flat drawings in that look."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image

from models.drawing_look_errors import DrawingLookError, UnpaintablePictureError
from services import drawing_look_service
from services import hand_painting_service
from services import studio_project_service
from utils import retired_names_utils


def add_pick_look_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("project_file", type=Path, metavar="PROJECT", help="the Studio project, such as output/<name>/project.json")
    parser.add_argument("--look", dest="asked_name", default="", metavar="NAME",
                        help="take this look in place of a random one: the user asked for it, or the drawings already have it")


def add_paint_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("picture_files", type=Path, nargs="+", metavar="PICTURE",
                        help="flat drawings made by code: natural colours, thin outlines, hard edges")
    parser.add_argument("--look", dest="look_name", required=True, metavar="NAME", help="the look to paint, such as watercolour")
    parser.add_argument("--out", dest="out_dir", type=Path, required=True, metavar="FOLDER", help="where the painted pictures go")
    parser.add_argument("--seed", type=int, default=1, help="another number paints the same drawing another way (default: %(default)s)")


def cmd_pick_drawing_look(args: argparse.Namespace) -> int:
    """Choose the look, write it into the project and print it; exit 2 when the project has none to choose."""

    if not args.project_file.is_file():
        print(f"MISSING: {args.project_file}")
        return 2
    project = retired_names_utils.upgrade_retired_names(json.loads(args.project_file.read_text(encoding="utf-8-sig")))
    kept_name = project.get(drawing_look_service.LOOK_KEY)
    try:
        look = drawing_look_service.pick_drawing_look(project=project,
                                                      name_list=studio_project_service.list_drawing_look_names(project),
                                                      asked_name=args.asked_name)
    except DrawingLookError as refused:
        print(f"REFUSED: {refused}")
        return 2
    if look.name == kept_name:
        print(f"the video already has the look {look.name}, and keeps it")
    else:
        args.project_file.write_text(json.dumps(project, indent=1, ensure_ascii=False), encoding="utf-8")
        print(f"the drawings of this video are made in the look {look.name}")
    print(f"look sentence: {look.sentence}")
    if look.paint:
        print(f"drawings made by code: draw them flat, then `mvs paint-drawings <pictures> --look {look.name} --out <folder>`")

    return 0


def cmd_paint_drawings(args: argparse.Namespace) -> int:
    """Paint each picture into the folder under its own name; exit 2 when a picture or the look cannot be painted."""

    look = drawing_look_service.load_drawing_looks().get(args.look_name)
    if look is None or not look.paint:
        print(f"REFUSED: the look {args.look_name!r} is not painted over a flat drawing")
        return 2
    missing_list = [str(picture_file) for picture_file in args.picture_files if not picture_file.is_file()]
    if missing_list:
        print(f"MISSING: {', '.join(missing_list)}")
        return 2
    args.out_dir.mkdir(parents=True, exist_ok=True)
    for number, picture_file in enumerate(args.picture_files):
        out_file = args.out_dir / f"{picture_file.stem}.png"
        if out_file.resolve() == picture_file.resolve():
            print(f"REFUSED: {picture_file} would be painted over itself: name another folder with --out")
            return 2
        flat = np.asarray(Image.open(picture_file).convert("RGB"))
        try:
            painted = hand_painting_service.draw_by_hand(flat=flat, paint_name=look.paint, seed=args.seed + number)
        except UnpaintablePictureError as refused:
            print(f"REFUSED: {picture_file}: {refused}")
            return 2
        Image.fromarray(painted).save(out_file)
        print(f"painted {out_file}", flush=True)

    return 0
