"""The command line of a chain pipeline: a file target, an output folder, and which phases to run.

Replaces the seed's entry-point case, which pins a repository target and the chat and tool commands
this profile does not ship. What it pinned that still applies is pinned here: every command has a
handler, every handler is reachable, and a run line with no target cannot be typed.
"""

import contextlib
import io

from support import harness

import cli
from cli import run_command
from models import output_contract
from models.phase_request import PhaseRequest
from models.run_errors import BadTarget

TARGET_FLAG = "--document"
LAST = max(output_contract.PHASE_FILES)


def _parse(*line: str):
    return cli.build_parser().parse_args(["run", TARGET_FLAG, "in.md", "--output", "out.mp4", *line])


def _is_refused(*line: str) -> bool:
    with contextlib.redirect_stderr(io.StringIO()):
        try:
            cli.build_parser().parse_args(list(line))
        except SystemExit as exc:
            return exc.code == 2

    return False


def test_every_command_is_reachable_from_both_the_parser_and_the_table():
    subparsers = next(action for action in cli.build_parser()._actions if action.dest == "command")
    harness.check("every command the parser accepts has a handler",
                  set(subparsers.choices) == set(cli.HANDLERS), f"{set(subparsers.choices)} vs {set(cli.HANDLERS)}")


def test_a_run_with_no_output_or_two_subjects_is_refused_rather_than_defaulted():
    harness.check("a run line with no output video is refused", _is_refused("run", "--topic", "queues"))
    harness.check("a topic and a document together are refused",
                  _is_refused("run", "--topic", "queues", TARGET_FLAG, "in.md", "--output", "out.mp4"))
    harness.check("a topic line parses", not _is_refused("run", "--topic", "queues", "--output", "out.mp4"))
    harness.check("an output alone parses, to continue a folder", not _is_refused("run", "--output", "out.mp4"))


def test_a_line_opening_with_topic_is_a_run_line():
    words = ["--topic", "queues", "--output", "out.mp4"]
    parsed = cli.build_parser().parse_args(["run", *words])
    harness.check("the shorthand list holds --topic, --document and --request",
                  cli.RUN_SHORTHAND_FLAGS == ("--topic", "--document", "--request"), str(cli.RUN_SHORTHAND_FLAGS))
    harness.check("the run line carries the topic", parsed.topic_text == "queues", str(parsed))


def test_an_output_that_is_not_an_mp4_is_refused_by_name():
    args = cli.build_parser().parse_args(["run", "--topic", "queues", "--output", "out/folder"])
    try:
        run_command.resolve_paths(args)
        harness.check("a folder as --output is refused", False, "it was accepted")
    except BadTarget as refused:
        harness.check("a folder as --output is refused, naming the MP4 form", "MP4" in str(refused), str(refused))


def test_the_run_folder_is_the_output_without_its_suffix():
    args = cli.build_parser().parse_args(["run", "--topic", "queues", "--output", "/tmp/videos/queues.mp4"])
    paths = run_command.resolve_paths(args)
    # compared by its parts: on Windows the folder is written C:\tmp\videos\queues, with backslashes
    harness.check("the run folder", paths.output_root.parts[-2:] == ("videos", "queues"), str(paths.output_root))


def test_no_phase_flag_selects_every_phase():
    selection = run_command.build_phase_request(_parse())
    harness.check("every phase is selected by default", selection == PhaseRequest(first=1, last=LAST),
                  str(selection))


def test_phase_runs_exactly_one_phase():
    selection = run_command.build_phase_request(_parse("--phase", "2"))
    harness.check("`--phase 2` runs phase 2 and stops", (selection.first, selection.last) == (2, 2), str(selection))


def test_from_and_to_bound_the_range():
    selection = run_command.build_phase_request(_parse("--from", "2"))
    harness.check("`--from 2` runs 2 onward", (selection.first, selection.last) == (2, LAST), str(selection))
    selection = run_command.build_phase_request(_parse("--to", "2"))
    harness.check("`--to 2` stops after 2", (selection.first, selection.last) == (1, 2), str(selection))


def test_a_selection_that_contradicts_itself_is_refused_by_name():
    for line, word in ((("--phase", "2", "--from", "1"), "--phase"),
                       (("--from", "3", "--to", "2"), "--from"),
                       (("--phase", "99"), "99")):
        try:
            run_command.build_phase_request(_parse(*line))
        except BadTarget as exc:
            harness.check(f"`{' '.join(line)}` is refused naming {word}", word in str(exc), str(exc))
        else:
            harness.check(f"`{' '.join(line)}` is refused", False)


def test_one_item_is_selected_by_its_slug_and_only_runs_the_work_phase():
    args = _parse("--item", "item-005")
    selection = run_command.build_phase_request(args)
    harness.check("`--item` selects that slug", selection.selected_slugs == ("item-005",), str(selection))
    harness.check("and runs the item phase alone",
                  selection.first == selection.last == run_command.ITEM_PHASE_NUMBER, str(selection))
