"""`mvs find-faces FILE...`: where the faces of each photo stand, for a program that cuts a photo round a face."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from services import photo_face_service


def add_face_find_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("paths", nargs="+", type=Path, help="a photo (.jpg, .png, .webp) to search")


def cmd_find_faces(args: argparse.Namespace) -> int:
    """Print one JSON object: for each photo's path its faces, the largest first, each {x, y, w, h} in shares of the photo;
    exit 0, or 2 when a photo is missing."""

    missing_list = [str(path) for path in args.paths if not path.is_file()]
    if missing_list:
        print(f"MISSING: {', '.join(missing_list)}", file=sys.stderr)
        return 2
    print(json.dumps({str(path): photo_face_service.find_photo_faces(photo=path) for path in args.paths}))

    return 0
