"""A quotation video whose maker skipped a step of the workflow is refused before the build: each step leaves its file beside the
project, and the words check ends on no broken rule."""

import tempfile
from pathlib import Path

from support import harness

import cli
from services import studio_project_service

PROJECT = {"concept": "who-is", "videoStyle": "quotation"}
STEPS_BEFORE_THE_VOICE = ("quote-hunt", "select-quotation", "timeline-research", "rank-events", "research-enhancement", "write-story",
                          "script", "validate-script", "words-rule-check")
STEPS_BEFORE_THE_DRAWING = ("scene-plan", "words-against-plan", "draw-sketches")


def _write_step_files(step_list: tuple[str, ...],
                      words_check: str = "Rules broken: 0") -> Path:
    """Give me a project folder that holds a file of each named step."""

    project_dir = Path(tempfile.mkdtemp())
    (project_dir / "flow").mkdir()
    for step in step_list:
        text = words_check if step == "words-rule-check" else "done"
        (project_dir / "flow" / f"{step}.md").write_text(text, encoding="utf-8")

    return project_dir


def _list_refusals(project_dir: Path,
                   is_voice_only: bool = False,
                   project: dict = PROJECT) -> list[str]:
    return studio_project_service.list_step_file_refusals(project=project, project_dir=project_dir, is_voice_only=is_voice_only)


def test_a_skipped_step_is_refused_by_name_defect():
    # Defect: a quotation video went to the owner with four steps skipped (the event scores, the story, the scene plan and its
    # check), and nothing in the project showed it. Fix: each step leaves its file, and the build refuses a missing one.
    refusal_list = _list_refusals(_write_step_files(("quote-hunt", "script")))
    harness.check("one refusal names every skipped step", len(refusal_list) == 1 and "rank-events" in refusal_list[0]
                  and "write-story" in refusal_list[0] and "words-against-plan" in refusal_list[0], str(refusal_list))
    harness.check("a step that was done is not named", "quote-hunt" not in refusal_list[0], str(refusal_list))


def test_a_video_with_every_step_passes():
    refusal_list = _list_refusals(_write_step_files(STEPS_BEFORE_THE_VOICE + STEPS_BEFORE_THE_DRAWING))
    harness.check("nothing is refused", refusal_list == [], str(refusal_list))


def test_the_voice_needs_only_the_steps_before_it():
    project_dir = _write_step_files(STEPS_BEFORE_THE_VOICE)
    harness.check("the voice may be made before the scene plan", _list_refusals(project_dir, is_voice_only=True) == [])
    drawing_list = _list_refusals(project_dir)
    harness.check("the drawing may not", len(drawing_list) == 1 and "scene-plan" in drawing_list[0], str(drawing_list))


def test_a_words_check_with_a_broken_rule_stops_the_voice_defect():
    # Defect: the last words check of a video found 5 broken rules; they were mended and the voice was made with no new check.
    broken_list = _list_refusals(_write_step_files(STEPS_BEFORE_THE_VOICE, "Round 1. Rules broken: 0\nRules broken: 5 (2 major)"),
                                 is_voice_only=True)
    harness.check("the last count is the one that holds", len(broken_list) == 1 and "5 broken" in broken_list[0], str(broken_list))
    silent_list = _list_refusals(_write_step_files(STEPS_BEFORE_THE_VOICE, "all good"), is_voice_only=True)
    harness.check("a check with no count is refused", len(silent_list) == 1 and "Rules broken" in silent_list[0], str(silent_list))


def test_an_empty_file_is_a_skipped_step():
    project_dir = _write_step_files(STEPS_BEFORE_THE_VOICE)
    (project_dir / "flow" / "rank-events.md").write_text(" \n", encoding="utf-8")
    refusal_list = _list_refusals(project_dir, is_voice_only=True)
    harness.check("the empty file's step is named", len(refusal_list) == 1 and "rank-events" in refusal_list[0], str(refusal_list))


def test_other_styles_and_the_page_ask_for_no_step_files():
    empty_dir = Path(tempfile.mkdtemp())
    harness.check("a style that keeps none passes", _list_refusals(empty_dir, project={**PROJECT, "videoStyle": "who-is-actor"}) == [])
    harness.check("a project with no concept passes", _list_refusals(empty_dir, project={}) == [])
    parser = cli.build_parser()
    harness.check("the page's build says so", parser.parse_args(["build", "--project", "p.json", "--from-page"]).is_from_page is True)
    harness.check("an agent's build does not", parser.parse_args(["build", "--project", "p.json"]).is_from_page is False)
