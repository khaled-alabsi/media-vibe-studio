"""`mvs pick-design STYLE`: the design of a new video, drawn at random from those its style has, once for the video."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import config
from models.video_design_errors import VideoDesignError
from services import video_design_service


def add_pick_design_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("style_name", metavar="STYLE", help="the video's style, such as who-is-singer")
    parser.add_argument("--project", dest="project_file", type=Path, default=None, metavar="PROJECT",
                        help="write the design into this Studio project; a project that has one keeps it")
    parser.add_argument("--design", dest="asked_name", default="", metavar="NAME",
                        help="take this design in place of a random one: the user asked for it")


def cmd_pick_design(args: argparse.Namespace) -> int:
    """Choose the design, write it into the project when one is given, and print it; exit 2 when there is none to choose."""

    if args.project_file is not None and not args.project_file.is_file():
        print(f"MISSING: {args.project_file}")
        return 2
    project = json.loads(args.project_file.read_text(encoding="utf-8-sig")) if args.project_file is not None else {}
    kept_name = str(project.get(video_design_service.TASTE_KEY) or "")
    try:
        design_name_list = video_design_service.list_design_names(context_dir=config.AGENT_CONTEXT_DIR, style=args.style_name)
        design_name = video_design_service.pick_video_design(design_name_list=design_name_list,
                                                             asked_name=args.asked_name,
                                                             kept_name=kept_name)
    except VideoDesignError as refused:
        print(f"REFUSED: {refused}")
        return 2
    if design_name == kept_name:
        print(f"the video already has the design {design_name}, and keeps it")
    else:
        print(f"the design of this video is {design_name} (one of {len(design_name_list)}: {', '.join(design_name_list)})")
    if args.project_file is not None and design_name != kept_name:
        project[video_design_service.TASTE_KEY] = design_name
        args.project_file.write_text(json.dumps(project, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"read it to its last line: {config.AGENT_CONTEXT_DIR / 'tastes' / args.style_name / f'{design_name}.md'}")
    template_file = video_design_service.find_template_project(context_dir=config.AGENT_CONTEXT_DIR,
                                                               style=args.style_name,
                                                               design_name=design_name)
    if template_file is not None:
        print(f"start the project as a copy of its template: {template_file.parent}")

    return 0
