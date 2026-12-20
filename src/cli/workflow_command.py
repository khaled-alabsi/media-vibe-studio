"""`mvs workflow --style NAME [--taste NAME]`: the workflow a video in this concept, style and taste is made by, built
from the step packet and each level's changes, printed as JSON or written to a file."""

from __future__ import annotations

import argparse
from pathlib import Path

import config
from models.workflow_errors import WorkflowRefused
from services import workflow_compile_service


def add_workflow_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--concept", default="", help="the concept (agent-context/concepts/NAME.md); read from the "
                                                      "style's Concept line when a style is given")
    parser.add_argument("--style", default="", help="the style (agent-context/styles/NAME.md)")
    parser.add_argument("--taste", default="", help="the taste of the style (agent-context/tastes/STYLE/NAME.md); "
                                                    "left out, the style's default taste, as a new video takes it")
    parser.add_argument("--out", type=Path, default=None, help="write the workflow to this file instead of printing it")


def cmd_workflow(args: argparse.Namespace) -> int:
    """Print or write the compiled workflow; exit 1 with the reason when it cannot be built."""

    taste = args.taste or workflow_compile_service.find_default_taste(context_dir=config.AGENT_CONTEXT_DIR, style=args.style)
    try:
        workflow = workflow_compile_service.compile_workflow(context_dir=config.AGENT_CONTEXT_DIR,
                                                             concept=args.concept,
                                                             style=args.style,
                                                             taste=taste)
    except WorkflowRefused as refusal:
        print(f"the workflow cannot be built: {refusal}")
        return 1
    workflow_json = workflow.model_dump_json(by_alias=True, indent=2)
    if args.out is None:
        print(workflow_json)
        return 0
    args.out.write_text(f"{workflow_json}\n", encoding="utf-8")
    print(f"wrote {args.out}: {' -> '.join(step.id for step in workflow.steps)}")

    return 0
