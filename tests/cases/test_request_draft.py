"""A drafted request folder: `new-request FOLDER --draft --topic ...` plans the video (outline, script, direction)
without speaking or drawing, writes the plan into `request.md`'s sections, copies the cast's library pictures into
`resources/`, and `run --request` reads the drafted folder as it reads any request folder.

The model is faked. The draft is made in two lives: the first one's director is refused every time, so the draft stops
with its working run folder kept; the second goes on from there, asks nothing again that was accepted, and finishes.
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
from cli import request_command
from cli import run_command
from models import output_kind
from models import request_sections
from services import picture_source_service
from services import request_draft_service
from services import request_folder_service

TOPIC = "How a coffee order flows"
DRAFT_RUN_DIR = request_sections.DRAFT_RUN_NAME              # the working run folder inside the request folder
PERSON_MEMBER = "line"                                        # the fake cast member given a 3D person's picture
PERSON_LOOK = "object:man office worker light skin"           # a 3D person of the object library


def _parse(*words: str) -> tuple:
    """A command line parsed as `mvs` parses it, with what it prints kept for the test."""

    args = cli.build_parser().parse_args(list(words))
    stream = io.StringIO()
    logger = logging.getLogger(f"request-draft-{id(stream)}")
    logger.addHandler(logging.StreamHandler(stream))
    logger.setLevel(logging.INFO)
    logger.propagate = False
    args.logger = logger

    return args, stream


def _write_answers(is_direction_refused: bool) -> Path:
    """The rehearsal's answers, with one cast member drawn as a 3D person of the object library; the director's plan is
    one no check accepts when `is_direction_refused`."""

    answers = json.loads(pipeline_fakes.ANSWERS_FILE.read_text(encoding="utf-8"))
    for member in answers["direction"]["cast"]:
        if member["id"] == PERSON_MEMBER:
            member["stands_for"] = PERSON_LOOK
    if is_direction_refused:
        answers["direction"] = {"cast": [], "scenes": []}
    answers_file = Path(tempfile.mkdtemp()) / "answers.json"
    answers_file.write_text(json.dumps(answers), encoding="utf-8")

    return answers_file


def _draft(folder: Path,
           is_direction_refused: bool) -> tuple[int, pipeline_fakes.PipelineChatModel, str]:
    """One life of `new-request FOLDER --draft`, answered by the fake: its exit code, its model and what it printed."""

    args, stream = _parse("new-request", str(folder), "--draft", "--topic", TOPIC, "--about-duration", "58",
                          "--format", "shorts", "--presenter", "man")
    model = pipeline_fakes.build_pipeline_model(_write_answers(is_direction_refused))
    code = request_command.cmd_new_request(args, model=model)

    return code, model, stream.getvalue()


FOLDER = Path(tempfile.mkdtemp()) / "coffee-draft"
FIRST_CODE, FIRST_MODEL, FIRST_PRINTED = _draft(FOLDER, is_direction_refused=True)
FIRST_TIMING = json.loads((FOLDER / DRAFT_RUN_DIR / "03_timing.json").read_text(encoding="utf-8"))
IS_AUDIO_MADE = (FOLDER / DRAFT_RUN_DIR / "03_audio").exists()
SECOND_CODE, SECOND_MODEL, SECOND_PRINTED = _draft(FOLDER, is_direction_refused=False)
REQUEST = request_folder_service.read_request(FOLDER)
SECTIONS = REQUEST["sections"]
REQUEST_TEXT = (FOLDER / request_sections.REQUEST_FILE).read_text(encoding="utf-8")
ANSWERS = json.loads(pipeline_fakes.ANSWERS_FILE.read_text(encoding="utf-8"))


def test_a_refused_direction_stops_the_draft_and_keeps_its_working_run():
    harness.check("the first life ends as a refused run does", FIRST_CODE == 1, FIRST_PRINTED[-600:])
    harness.check("it says the same command goes on", "the same command goes on from there" in FIRST_PRINTED,
                  FIRST_PRINTED[-400:])
    kinds = {call["kind"] for call in FIRST_MODEL.calls}
    harness.check("the planner, the scriptwriter, its critic and the director were asked, nobody else",
                  kinds == {"outline", "script", "fact-check", "direct"}, str(kinds))


def test_phase_3_times_the_animations_by_reading_and_speaks_nothing():
    harness.check("the timing has no voice", FIRST_TIMING["voice"] == output_kind.NO_VOICE, str(FIRST_TIMING)[:200])
    harness.check("each animation is timed by its reading time", FIRST_TIMING["timedBy"] == "reading time",
                  FIRST_TIMING["timedBy"])
    harness.check("every scene of the script is timed", [scene["slug"] for scene in FIRST_TIMING["scenes"]]
                  == [scene["id"] for scene in ANSWERS["script"]["scenes"]], str(FIRST_TIMING["scenes"])[:300])
    harness.check("no audio was made", not IS_AUDIO_MADE)


def test_the_second_life_goes_on_at_the_direction_and_asks_nothing_again():
    harness.check("it finishes", SECOND_CODE == 0, SECOND_PRINTED[-800:])
    kinds = [call["kind"] for call in SECOND_MODEL.calls]
    harness.check("only the director and the casting worker are asked: the outline and the script stand",
                  set(kinds) <= {"direct", "casting"} and "direct" in kinds, str(kinds))
    harness.check("no scene is designed or reviewed", not {"visualize", "review", "final-review"} & set(kinds),
                  str(kinds))
    harness.check("the working run folder is removed once request.md is written",
                  not (FOLDER / DRAFT_RUN_DIR).exists())
    harness.check("the console says what to do next", "then: mvs run --request" in SECOND_PRINTED,
                  SECOND_PRINTED[-400:])


def test_the_video_section_holds_the_idea_the_audience_the_length_and_the_language():
    harness.check("the idea is the topic", REQUEST["idea"] == TOPIC, REQUEST["idea"])
    harness.check("the length is the one asked, the language the default",
                  (REQUEST["durationSeconds"], REQUEST["language"]) == (58.0, "en"),
                  f"{REQUEST['durationSeconds']} {REQUEST['language']}")
    harness.check("the audience is the planner's", f"Audience: {ANSWERS['outline']['audience']}" in SECTIONS["video"],
                  SECTIONS["video"])


def test_the_planner_section_lists_every_scene_in_order_with_its_length_and_goal():
    planner = SECTIONS["planner"]
    harness.check("the title", f"Title: {ANSWERS['outline']['title']}" in planner, planner[:300])
    position_list = [planner.find(f"\"{scene['title']}\" (about {scene['target_seconds']:.0f} s): {scene['goal']}")
                     for scene in ANSWERS["outline"]["scenes"]]
    harness.check("every scene with its length and goal, in the outline's order",
                  -1 not in position_list and position_list == sorted(position_list), f"{position_list}\n{planner}")
    harness.check("the introduction and the agenda are named as such, with the opening question and the stops",
                  "1. Introduction, \"From counter to cup\"" in planner and "2. Agenda," in planner
                  and ANSWERS["outline"]["introduction"]["question"] in planner
                  and "The order's path (scene 3)" in planner, planner)


def test_the_scriptwriter_section_holds_every_animation_of_every_scene():
    script = SECTIONS["scriptwriter"]
    animation_list = [animation["text"] for scene in ANSWERS["script"]["scenes"] for animation in scene["animations"]]
    missing = [text for text in animation_list if text not in script]
    harness.check("every animation's words", missing == [], str(missing))
    harness.check("each scene under its own heading, with what the screen shows",
                  "### Scene 1: From counter to cup" in script and "(screen: the title appears)" in script, script[:600])


def test_the_director_section_holds_the_look_the_cast_and_each_scenes_template():
    director = SECTIONS["director"]
    direction = ANSWERS["direction"]
    harness.check("the look", f"Look: {direction['style']}" in director, director[:200])
    harness.check("every cast member by its name", all(f"- {member['label']}" in director
                                                       for member in direction["cast"]), director)
    template_list = [f"{number}. {item['title']}: {scene['template']}" for number, (item, scene)
                     in enumerate(zip(ANSWERS["outline"]["scenes"], direction["scenes"]), start=1)]
    harness.check("each scene's template", all(line in director for line in template_list), director)
    harness.check("the library person is named as its copy in resources/",
                  f"its picture resource:{PERSON_MEMBER}.png" in director, director)


def test_the_cast_members_library_picture_is_copied_and_credited():
    harness.check("the 3D person's picture is in resources/ under the member's id",
                  REQUEST["resources"] == [f"{PERSON_MEMBER}.png"], str(REQUEST["resources"]))
    harness.check("resources/ keeps its note for the owner",
                  (FOLDER / request_sections.RESOURCES_DIR / request_sections.RESOURCES_NOTE_FILE).is_file())


def test_the_scene_designer_section_says_what_each_animation_shows():
    designer = SECTIONS["sceneDesigner"]
    action_list = [shot["action"] for scene in ANSWERS["direction"]["scenes"] for shot in scene["shots"]]
    missing = [action for action in action_list if action not in designer]
    harness.check("every shot's action", missing == [], str(missing))
    harness.check("the cast on screen by its name", "on screen: Cashier" in designer, designer[:800])
    harness.check("each scene under its heading with its template", "### Scene 3: The order's path (diagram)" in designer,
                  designer[:800])


def test_the_run_line_at_the_top_carries_the_format_and_the_presenter():
    harness.check("the run line", f"run --request {FOLDER} --format shorts --presenter man --output" in REQUEST_TEXT,
                  REQUEST_TEXT[:900])
    missing = [key for key, hint in request_sections.SECTION_HINTS.items() if f"<!-- {hint} -->" not in REQUEST_TEXT]
    harness.check("every section keeps its hint for the owner", missing == [], str(missing))


def test_a_draft_with_no_format_or_presenter_takes_the_run_defaults_and_its_run_line_names_only_flags_given():
    # The owner asked that every video be tall with the presenter `young-woman` by default; a draft plans with those
    # defaults, and its run line leaves them out so `run --request` gets them too, while an opt-out reaches the line.
    folder = Path(tempfile.mkdtemp()) / "defaults"
    plain, _stream = _parse("new-request", str(folder), "--draft", "--topic", TOPIC)
    draft_args = request_command.build_draft_run_args(args=plain,
                                                      output_file=folder / "draft.mp4",
                                                      is_resuming=False,
                                                      last_phase=request_command.DRAFT_SCRIPT_PHASE)
    run_input, _ = run_command._resolve_run_input(run_command.resolve_paths(draft_args), draft_args)
    harness.check("the draft plans a tall video with young-woman",
                  (run_input["videoFormat"], run_input["presenter"]) == ("shorts", "young-woman"), str(run_input))
    harness.check("a draft given neither flag writes neither on its run line",
                  request_command._build_run_flags(plain) == "", request_command._build_run_flags(plain))
    opted, _stream = _parse("new-request", str(folder), "--draft", "--format", "landscape", "--presenter", "none")
    harness.check("the opt-outs reach the run line", request_command._build_run_flags(opted)
                  == " --format landscape --presenter none", request_command._build_run_flags(opted))


def test_run_request_reads_the_drafted_folder_and_hands_each_worker_its_section():
    output_file = Path(tempfile.mkdtemp()) / "coffee.mp4"
    args, stream = _parse("run", "--request", str(FOLDER), "--output", str(output_file))
    run_input, _ = run_command._resolve_run_input(run_command.resolve_paths(args), args)
    harness.check("the run's sections are the draft's", run_input["request"]["sections"] == SECTIONS,
                  json.dumps(run_input["request"]["sections"])[:400])
    harness.check("the copied picture is the owner's picture now", run_input["request"]["resources"]
                  == [f"{PERSON_MEMBER}.png"], str(run_input["request"]["resources"]))
    dry_output = Path(tempfile.mkdtemp()) / "coffee.mp4"
    code = cli.main(["run", "--request", str(FOLDER), "--output", str(dry_output), "--dry-run", "--to", "1"])
    harness.check("a dry run of the drafted folder renders the planner's request", code == 0, str(code))


def test_a_draft_with_no_topic_plans_from_the_request_md_already_there():
    folder = Path(tempfile.mkdtemp()) / "from-request"
    request_folder_service.write_request_template(folder)
    args, _ = _parse("new-request", str(folder), "--draft")
    run_args = request_command.build_draft_run_args(args=args,
                                                    output_file=folder / "x.mp4",
                                                    is_resuming=False,
                                                    last_phase=request_command.DRAFT_SCRIPT_PHASE)
    harness.check("the draft's run reads the folder as its request", run_args.request_folder == folder
                  and run_args.topic_text is None, str(vars(run_args)))
    empty = Path(tempfile.mkdtemp()) / "empty"
    args, stream = _parse("new-request", str(empty), "--draft")
    harness.check("with neither a topic nor a request.md, it says what it needs", request_command.cmd_new_request(args)
                  == 2 and "--draft needs a subject" in stream.getvalue(), stream.getvalue())


def test_the_drafts_run_line_has_every_option_a_run_line_has():
    args, _ = _parse("new-request", "folder", "--draft", "--topic", TOPIC)
    run_args = request_command.build_draft_run_args(args=args,
                                                    output_file=Path("x.mp4"),
                                                    is_resuming=False,
                                                    last_phase=request_command.DRAFT_SCRIPT_PHASE)
    parsed, _ = _parse("run", "--topic", TOPIC, "--output", "x.mp4")
    missing = set(vars(parsed)) - set(vars(run_args)) - {"command", "is_verbose", "profile_name"}
    harness.check("every option `run` reads is set", missing == set(), str(missing))


def test_only_library_pictures_are_copied_and_a_file_already_there_is_kept():
    resources_dir = Path(tempfile.mkdtemp())
    (resources_dir / "kept.png").write_bytes(b"the owner's own picture")
    cast_list = [{"id": "grandpa", "stands_for": PERSON_LOOK},
                 {"id": "figure", "stands_for": "person:old-man"},
                 {"id": "money", "stands_for": "a note", "look": "prop:banknote"},
                 {"id": "thing", "stands_for": "a thing", "look": "object:abacus"},
                 {"id": "made", "stands_for": "a thing", "look": "object:zzqx unheard-of gadget"},
                 {"id": "clock", "stands_for": "time", "icon": "clock", "look": "icon:clock"},
                 {"id": "dropped", "stands_for": "object:woman office worker light skin", "look": ""},
                 {"id": "kept", "stands_for": PERSON_LOOK}]
    picture_dict, credit_list = request_draft_service.copy_library_pictures(cast_list=cast_list,
                                                                            resources_dir=resources_dir)
    harness.check("the 3D person, the prop, the library object and the kept file are named; a drawn figure is not",
                  picture_dict == {"grandpa": "grandpa.png", "money": "money.png", "thing": "thing.png",
                                   "kept": "kept.png"}, str(picture_dict))
    harness.check("an object the library lacks, an icon, a drawn figure and a dropped look are not copied",
                  sorted(path.name for path in resources_dir.iterdir()) == ["grandpa.png", "kept.png", "money.png",
                                                                             "thing.png"],
                  str(sorted(path.name for path in resources_dir.iterdir())))
    harness.check("a file already there is the owner's and stays", (resources_dir / "kept.png").read_bytes()
                  == b"the owner's own picture")
    harness.check("the prop's credit is kept for the notes", any("Twemoji" in credit for credit in credit_list),
                  str(credit_list))


def test_an_earlier_request_md_is_kept_under_a_free_name():
    folder = Path(tempfile.mkdtemp())
    (folder / request_sections.REQUEST_FILE).write_text("first", encoding="utf-8")
    first = request_draft_service.keep_earlier_request(folder)
    (folder / request_sections.REQUEST_FILE).write_text("second", encoding="utf-8")
    second = request_draft_service.keep_earlier_request(folder)
    harness.check("both are kept, the second under the next number",
                  (first.name, second.name) == ("request.before-draft.md", "request.before-draft-2.md")
                  and first.read_text(encoding="utf-8") == "first" and second.read_text(encoding="utf-8") == "second", f"{first} {second}")
    harness.check("none to keep", request_draft_service.keep_earlier_request(folder) is None)


def test_a_plain_new_request_says_the_draft_options_need_draft():
    folder = Path(tempfile.mkdtemp()) / "plain"
    args, stream = _parse("new-request", str(folder), "--topic", TOPIC)
    code = request_command.cmd_new_request(args)
    harness.check("the template is written as before, and --topic is named as unused", code == 0
                  and "--topic is used only with --draft" in stream.getvalue()
                  and "Idea:\n" in (folder / request_sections.REQUEST_FILE).read_text(encoding="utf-8"), stream.getvalue())
