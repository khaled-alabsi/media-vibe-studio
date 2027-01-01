"""`mvs pick-design STYLE`: the designs of the style with the stories each one fits, and the one you choose for a new video."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import config
from models.video_design_errors import VideoDesignError
from services import video_design_service
from utils import retired_names_utils


def add_pick_design_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("style_name", metavar="STYLE", help="the video's style, such as who-is-singer")
    parser.add_argument("--project", dest="project_file", type=Path, default=None, metavar="PROJECT",
                        help="write the chosen design and its reason into this Studio project")
    parser.add_argument("--design", dest="asked_name", default="", metavar="NAME",
                        help="the design you chose; without it the command only lists the designs")
    parser.add_argument("--why", dest="reason", default="", metavar="REASON",
                        help="why it fits this video's story, in at least "
                             f"{video_design_service.SMALLEST_REASON_WORDS} words; needed with --design")


def _print_design_list(style_name: str,
                       design_name_list: list[str]) -> None:
    """Print every design with its description, and how to take one."""

    for design_name in design_name_list:
        theme_dict = video_design_service.load_design_themes(context_dir=config.AGENT_CONTEXT_DIR,
                                                             style=style_name,
                                                             design_name=design_name)
        print(f"{design_name}\n" + "".join(f"  {name.replace('_', ' ')}: {text}\n" for name, text in theme_dict.items()))
    print("choose the one that fits the video's main character or main topic and the feeling of its story, then run this command again with "
          "--project <project.json> --design <name> --why \"<what of the character or the topic it fits>\"")


def cmd_pick_design(args: argparse.Namespace) -> int:
    """List the designs, or write the chosen one into the project when one is given; exit 2 when the choice is refused."""

    if args.project_file is not None and not args.project_file.is_file():
        print(f"MISSING: {args.project_file}")
        return 2
    saved_project = json.loads(args.project_file.read_text(encoding="utf-8-sig")) if args.project_file is not None else {}
    project = retired_names_utils.upgrade_retired_names(saved_project)
    kept_name = str(project.get(video_design_service.TYPE_KEY) or "")
    try:
        design_name_list = video_design_service.list_design_names(context_dir=config.AGENT_CONTEXT_DIR, style=args.style_name)
        if not args.asked_name:
            if kept_name:
                print(f"the video has the design {kept_name}\n")
            _print_design_list(style_name=args.style_name, design_name_list=design_name_list)
            return 0
        video_design_service.check_design_choice(design_name_list=design_name_list,
                                                 asked_name=args.asked_name,
                                                 reason=args.reason)
    except VideoDesignError as refused:
        print(f"REFUSED: {refused}")
        return 2
    print(f"the design of this video is {args.asked_name}: {args.reason}")
    if args.project_file is not None:
        project[video_design_service.TYPE_KEY] = args.asked_name
        project[video_design_service.REASON_KEY] = args.reason
        args.project_file.write_text(json.dumps(project, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"read it to its last line: {config.AGENT_CONTEXT_DIR / 'types' / args.style_name / f'{args.asked_name}.md'}")
    template_file = video_design_service.find_template_project(context_dir=config.AGENT_CONTEXT_DIR,
                                                               style=args.style_name,
                                                               design_name=args.asked_name)
    if template_file is not None:
        print(f"start the project as a copy of its template: {template_file.parent}")

    return 0
