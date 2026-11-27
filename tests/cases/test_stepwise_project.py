"""A project made step by step: `step new` asks the author for the book, `change` makes the current step again with
the owner's words, `approve` drafts the next step from the existing commands (`run --request --to 2`, `run --from 3
--to 4`, `run --item`, `run --item --reason`), `back` returns to an earlier step, and a change marks only the later
steps to redo. A new session goes on from `project.json` alone.

The model is faked. The project is a silent video, so phase 3 times the animations by reading and speaks nothing.
"""

from __future__ import annotations

import io
import json
import logging
import tempfile
from pathlib import Path

from support import harness
from support import pipeline_fakes

import cli
from cli import step_command
from models import request_sections
from prompts import content_messages
from schemas import content_record
from services import content_writer_service
from services import request_folder_service
from services import run_input_service
from services import stepwise_project_service as project_service

TOPIC = "How a coffee order flows"
CONTEXT = "For new café staff. The customer is a nurse after a night shift."
CONTENT_CHANGE = "name the customer Ada"
PLAN_CHANGE = "make the order line scene shorter"
SCENE_CHANGE = "show the subtitle with the title"
FIRST_SCENE = "s01-intro"


def _write_answers() -> Path:
    """The rehearsal's answers, with a repair of the first scene that keeps its spec as it is, for a scene's change."""

    answers = json.loads(pipeline_fakes.ANSWERS_FILE.read_text(encoding="utf-8"))
    first_animation = answers["visuals"][FIRST_SCENE]["animations"][0]
    answers["repair"][FIRST_SCENE] = {"edits": [{"op": "replace_animation", "animation": 1, "events": first_animation["events"]}]}
    answers_file = Path(tempfile.mkdtemp()) / "answers.json"
    answers_file.write_text(json.dumps(answers), encoding="utf-8")

    return answers_file


MODEL = pipeline_fakes.build_pipeline_model(_write_answers())
ROOT = Path(tempfile.mkdtemp())
FOLDER = ROOT / "coffee-steps"
OUTPUT = ROOT / "out" / "coffee-steps.mp4"


def _step(*words: str) -> tuple[int, str, list[str]]:
    """One `mvs step ...` line answered by the fake: its exit code, what it printed, and the kinds it asked."""

    args = cli.build_parser().parse_args(["step", *words])
    stream = io.StringIO()
    logger = logging.getLogger(f"stepwise-{id(stream)}")
    logger.addHandler(logging.StreamHandler(stream))
    logger.setLevel(logging.INFO)
    logger.propagate = False
    args.logger = logger
    before = len(MODEL.calls)
    code = step_command.cmd_step(args, model=MODEL)

    return code, stream.getvalue(), [call["kind"] for call in MODEL.calls[before:]]


def _calls_of(kind: str) -> list[dict]:
    return [call for call in MODEL.calls if call["kind"] == kind]


def _project() -> dict:
    return project_service.read_project(FOLDER)


def _sections() -> dict:
    return request_folder_service.read_request(FOLDER)["sections"]


# 1. the content, then a change of it
NEW_CODE, NEW_PRINTED, NEW_KINDS = _step("new", str(FOLDER), "--topic", TOPIC, "--context", CONTEXT, "--kind", "silent",
                                         "--about-duration", "58", "--output", str(OUTPUT))
NEW_PROJECT = _project()
FIRST_CONTENT = (FOLDER / request_sections.CONTENT_FILE).read_text(encoding="utf-8")
CHANGE_CODE, _, CHANGE_KINDS = _step("change", str(FOLDER), CONTENT_CHANGE)
# 2. the plan, then a change of it
PLAN_CODE, PLAN_PRINTED, PLAN_KINDS = _step("approve", str(FOLDER))
RUN_INPUT = run_input_service.read_run_input(OUTPUT.with_suffix(""))
PLANNER_TEXT = _sections()["planner"]
PLAN_CHANGE_CODE, _, PLAN_CHANGE_KINDS = _step("change", str(FOLDER), PLAN_CHANGE)
PLAN_CHANGE_MESSAGES = (_calls_of("outline")[-1]["human"], _calls_of("script")[-1]["human"])
# 3. the direction; back to the plan, made again from the owner's edit, and on to the direction again
DIRECTION_CODE, _, DIRECTION_KINDS = _step("approve", str(FOLDER))
DIRECTION_PROJECT = _project()
DIRECTOR_TEXT = _sections()["director"]
BACK_CODE, BACK_PRINTED, BACK_KINDS = _step("back", str(FOLDER), "plan")
REPLAN_CODE, _, REPLAN_KINDS = _step("change", str(FOLDER))
REPLAN_PROJECT = _project()
REDIRECT_CODE, _, REDIRECT_KINDS = _step("approve", str(FOLDER))
# 4. the first scene, then a change of it
SCENE_CODE, SCENE_PRINTED, SCENE_KINDS = _step("approve", str(FOLDER))
SCENE_PROJECT = _project()
SCENE_CHANGE_CODE, _, SCENE_CHANGE_KINDS = _step("change", str(FOLDER), SCENE_CHANGE, "--scene", "1")
# 5. a new session reads where it stopped
STATUS_CODE, STATUS_PRINTED, STATUS_KINDS = _step("status", str(FOLDER))


def test_new_writes_the_project_folder_and_asks_only_the_author_for_the_content():
    harness.check("new succeeds", NEW_CODE == 0, NEW_PRINTED[-600:])
    harness.check("only the author is asked", NEW_KINDS == ["content"], str(NEW_KINDS))
    harness.check("the folder is a request folder with the owner's context",
                  (FOLDER / request_sections.REQUEST_FILE).is_file()
                  and (FOLDER / request_sections.CONTEXT_FILE).read_text(encoding="utf-8").strip() == CONTEXT)
    harness.check("the author was told the topic, the context and the length",
                  all(text in _calls_of("content")[0]["human"] for text in (TOPIC, CONTEXT, "about 58 seconds")),
                  _calls_of("content")[0]["human"])
    book = pipeline_fakes.DEFAULT_ANSWERS["content"]
    harness.check("content.md holds the book: title, story, people, every paragraph",
                  FIRST_CONTENT.startswith(f"# {book['title']}") and book["story"] in FIRST_CONTENT
                  and "- Mia: a customer in a hurry" in FIRST_CONTENT
                  and all(paragraph in FIRST_CONTENT for section in book["sections"]
                          for paragraph in section["paragraphs"]), FIRST_CONTENT)
    harness.check("the content is drafted, every other step to do",
                  NEW_PROJECT["steps"] == {"content": "draft", "plan": "todo", "direction": "todo", "scenes": "todo",
                                           "finish": "todo"} and NEW_PROJECT["current"] == "content",
                  str(NEW_PROJECT["steps"]))
    harness.check("the idea and the length are in the Video section",
                  request_folder_service.read_request(FOLDER)["idea"] == TOPIC)


def test_a_change_of_the_content_sends_the_author_the_content_as_it_stands_and_the_owners_words():
    revision = _calls_of("content")[1]["human"]
    harness.check("the change is asked of the author alone", (CHANGE_CODE, CHANGE_KINDS) == (0, ["content"]),
                  str(CHANGE_KINDS))
    harness.check("its message holds the content as it stands and the change",
                  "THE CONTENT AS IT STANDS" in revision and FIRST_CONTENT.strip() in revision
                  and CONTENT_CHANGE in revision, revision[-600:])


def test_approving_the_content_plans_from_it_as_the_document_the_video_teaches():
    harness.check("the plan is drafted", PLAN_CODE == 0, PLAN_PRINTED[-800:])
    harness.check("the planner, the scriptwriter and its critic are asked, nobody else",
                  set(PLAN_KINDS) == {"outline", "script", "fact-check"}, str(PLAN_KINDS))
    harness.check("the run's document is content.md", RUN_INPUT["document"] == str((FOLDER / "content.md").resolve()),
                  RUN_INPUT["document"])
    planner_message = _calls_of("outline")[0]["human"]
    harness.check("the planner reads the book paragraph by paragraph",
                  "The document, paragraph by paragraph" in planner_message
                  and "The till prints a ticket for the barista." in planner_message, planner_message[:1500])
    harness.check("the Planner section holds the plan's scenes", "\"The order's path\"" in PLANNER_TEXT, PLANNER_TEXT)


def test_a_change_of_the_plan_reaches_the_planner_and_the_scriptwriter_and_the_plan_is_written_again():
    harness.check("the plan is made again", PLAN_CHANGE_CODE == 0 and "outline" in PLAN_CHANGE_KINDS,
                  str(PLAN_CHANGE_KINDS))
    planner_message, script_message = PLAN_CHANGE_MESSAGES
    harness.check("both read the owner's words", PLAN_CHANGE in planner_message and PLAN_CHANGE in script_message,
                  planner_message[-800:])
    harness.check("the sections show the new plan, not the words", PLAN_CHANGE not in _sections()["planner"])


def test_approving_the_plan_drafts_the_direction_and_lists_the_scenes():
    harness.check("the director and casting are asked", DIRECTION_CODE == 0 and "direct" in DIRECTION_KINDS
                  and set(DIRECTION_KINDS) <= {"direct", "casting"}, str(DIRECTION_KINDS))
    harness.check("the Director section holds the look and the templates", "Look:" in DIRECTOR_TEXT, DIRECTOR_TEXT)
    harness.check("every scene of the plan is to do", list(DIRECTION_PROJECT["scenes"].values()) == ["todo"] * 5
                  and list(DIRECTION_PROJECT["scenes"])[0] == FIRST_SCENE, str(DIRECTION_PROJECT["scenes"]))


def test_back_asks_nothing_and_a_change_there_marks_the_later_steps_to_redo():
    harness.check("back asks no worker", (BACK_CODE, BACK_KINDS) == (0, []), str(BACK_KINDS))
    harness.check("status names the plan as now", "plan: the scenes and every animation's words: approved  <- now"
                  in BACK_PRINTED, BACK_PRINTED)
    harness.check("a change with no words makes the plan again", REPLAN_CODE == 0 and "outline" in REPLAN_KINDS,
                  str(REPLAN_KINDS))
    harness.check("the direction is to redo, the content stays approved",
                  (REPLAN_PROJECT["steps"]["content"], REPLAN_PROJECT["steps"]["direction"]) == ("approved", "redo"),
                  str(REPLAN_PROJECT["steps"]))
    harness.check("approving the plan again drafts the direction again", REDIRECT_CODE == 0
                  and "direct" in REDIRECT_KINDS, str(REDIRECT_KINDS))


def test_approving_the_direction_draws_the_first_scene_alone_and_shows_its_clip():
    harness.check("the scene is drawn", SCENE_CODE == 0, SCENE_PRINTED[-800:])
    designed = [call["slug"] for call in MODEL.calls if call["kind"] == "visualize"]
    harness.check("only the first scene is designed", set(designed) == {FIRST_SCENE}, str(designed))
    harness.check("the console names its clip", f"scene {FIRST_SCENE}: watch" in SCENE_PRINTED, SCENE_PRINTED[-400:])
    harness.check("it is the scene now, drafted",
                  (SCENE_PROJECT["current"], SCENE_PROJECT["currentScene"], SCENE_PROJECT["scenes"][FIRST_SCENE])
                  == ("scenes", FIRST_SCENE, "draft"), str(SCENE_PROJECT))


def test_a_change_of_a_drawn_scene_repairs_it_with_the_owners_words():
    harness.check("the enhancer is asked", SCENE_CHANGE_CODE == 0 and "enhance" in SCENE_CHANGE_KINDS,
                  str(SCENE_CHANGE_KINDS))
    repair = _calls_of("enhance")[-1]["human"]
    harness.check("with the words as the redo request", "REDO_REQUEST" in repair and SCENE_CHANGE in repair,
                  repair[-800:])


def test_a_new_session_reads_where_the_project_stopped():
    harness.check("status asks no worker", (STATUS_CODE, STATUS_KINDS) == (0, []), str(STATUS_KINDS))
    harness.check("it names the scene now and its clip", f"1. {FIRST_SCENE}: draft  <- now" in STATUS_PRINTED
                  and f"{FIRST_SCENE}/video.mp4" in STATUS_PRINTED, STATUS_PRINTED)


def test_the_authors_answer_is_checked_by_its_schema_and_written_as_markdown_paragraphs():
    book = content_record.ContentRecord.model_validate(pipeline_fakes.DEFAULT_ANSWERS["content"]).model_dump()
    text = content_writer_service.render_content(book)
    harness.check("each section is a heading followed by its paragraphs, a blank line apart",
                  "## The order\n\nThe cashier types the order into the till.\n\nThe till prints" in text, text)
    try:
        content_record.ContentRecord.model_validate({**book, "sections": []})
        is_refused = False
    except ValueError:
        is_refused = True
    harness.check("a book with no section is refused by its schema", is_refused)
    harness.check("the author's instruction is the content phase's", content_messages.PHASE == "content")


def test_a_change_marks_only_the_later_steps_that_were_drafted():
    project = project_service.build_project(topic="t", language="en", about_duration_s=60, output_file=Path("x.mp4"),
                                            run_flags={})
    project["steps"].update({"content": "approved", "plan": "approved", "direction": "draft"})
    project["scenes"] = {"s01": "approved", "s02": "todo"}
    changed = project_service.mark_changed(project, "plan")
    harness.check("the plan is drafted again, the direction to redo, the finish still to do",
                  changed["steps"] == {"content": "approved", "plan": "draft", "direction": "redo", "scenes": "todo",
                                       "finish": "todo"}, str(changed["steps"]))
    harness.check("an approved scene is to redo, one never drawn stays to do",
                  changed["scenes"] == {"s01": "redo", "s02": "todo"}, str(changed["scenes"]))
    kept = project_service.set_scene_list(changed, ["s02", "s03"])
    harness.check("a new plan keeps the scenes it kept, adds new ones, drops the others",
                  kept["scenes"] == {"s02": "todo", "s03": "todo"}, str(kept["scenes"]))
