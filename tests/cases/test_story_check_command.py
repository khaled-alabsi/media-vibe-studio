"""`mvs check-story`: a script's or a Studio project's words read by the story critic on a language host. The host is a
stand-in on this machine that answers with a fixed reading and keeps the request it got."""

import argparse
import json
import re
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from support import harness

from cli import story_check_command
from models.story_check_errors import StoryCheckAnswerError, StoryCheckInputError
from services import story_check_service
from services import studio_project_service

READING = {"links": [[1, 2, "the castle named before", "goes_on", ""],
                     [2, 1, "only a time", "nothing", "Two centuries later, a duke bought it."]],
           "issues": [{"scene": 3, "animation": 0, "kind": "list_scene", "severity": "minor", "detail": "sizes in a row",
                       "fix": ""}],
           "viewer": "I would stop at scene 3."}
SCRIPT = {"scenes": [{"id": "s1", "title": "The castle", "lines": [{"words": "Here is the castle."}, {"words": "It was built in 1220."}]},
                     {"id": "s2", "title": "Owners", "lines": [{"words": "A duke bought it in 1400."}]},
                     {"id": "s3", "title": "Size", "lines": [{"words": "It is forty metres high."}]}]}
PROJECT = {"project": {"scenes": [{"title": "The castle", "animations": [{"words": "Here is the castle."}]}]}}
SCRIPT_WITH_SETTINGS = {"video": "the-castle",                       # a script that keeps its project's settings beside its scenes
                        "project": {"style": "black", "concept": "who-is", "voiceSpeed": 1.1},
                        "scenes": SCRIPT["scenes"]}


class _StandInHost(BaseHTTPRequestHandler):
    """Answers every chat request with READING and keeps the request body."""

    request_list: list[dict] = []

    def do_POST(self) -> None:
        _StandInHost.request_list.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
        body = json.dumps({"choices": [{"message": {"content": json.dumps(READING)}}]}).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *_args) -> None:
        pass


def _run_command(data: dict,
                 model: str) -> tuple[int, dict]:
    """Give me the command's exit code and the request the stand-in host got, for `data` written to a file."""

    _StandInHost.request_list = []
    server = HTTPServer(("127.0.0.1", 0), _StandInHost)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / "words.json"
            file.write_text(json.dumps(data), encoding="utf-8")
            args = argparse.Namespace(file=file, url=f"http://127.0.0.1:{server.server_port}/v1", model=model, json=False)
            exit_code = story_check_command.cmd_check_story(args)
    finally:
        server.shutdown()
        server.server_close()

    return exit_code, (_StandInHost.request_list[0] if _StandInHost.request_list else {})


def test_a_scripts_words_go_to_the_named_model_and_a_major_fault_exits_1():
    exit_code, request = _run_command(data=SCRIPT, model="the-critic")

    harness.check("a reading with a thrown fact and a list scene exits 1", exit_code == 1, f"exit {exit_code}")
    harness.check("the request names the model given", request.get("model") == "the-critic", str(request.get("model")))
    user_text = request["messages"][1]["content"]
    harness.check("the script's scenes reach the critic numbered, with their titles",
                  "Scene 1: The castle\n  1. Here is the castle.\n  2. It was built in 1220." in user_text, user_text[:300])
    harness.check("the critic's instruction is the story check's",
                  request["messages"][0]["content"].startswith("# Your job\n\nYou judge the spoken words"), "")


def test_a_studio_projects_animations_are_read_as_its_words():
    exit_code, request = _run_command(data=PROJECT, model="the-critic")

    harness.check("a project's animation words reach the critic",
                  "Scene 1: The castle\n  1. Here is the castle." in request["messages"][1]["content"], "")


def test_a_script_that_keeps_its_projects_settings_beside_its_scenes_has_its_words_read_defect():
    # The defect: a script file with a "project" block of settings beside its "scenes" was answered with "The video
    # has no spoken words yet", though it held every line.
    # The fix: only a "project" that holds the scenes itself, the Studio's own form, is taken as the project.
    exit_code, request = _run_command(data=SCRIPT_WITH_SETTINGS, model="the-critic")

    user_text = request["messages"][1]["content"] if request else ""
    harness.check("the script's words reach the critic, its settings block beside them",
                  "Scene 1: The castle\n  1. Here is the castle.\n  2. It was built in 1220." in user_text,
                  f"exit {exit_code}, sent: {user_text[:200]!r}")


def test_every_kind_of_fault_the_instruction_names_can_be_written_in_the_answer():
    exit_code, request = _run_command(data=SCRIPT, model="the-critic")

    kind_list = re.findall(r"^- `(\w+)`:", request["messages"][0]["content"], flags=re.MULTILINE)
    answer_shape_text = json.dumps(request.get("response_format"))
    missing_list = [kind for kind in kind_list if f'"{kind}"' not in answer_shape_text]
    harness.check("the instruction names its kinds of fault as a list", "unclear_sentence" in kind_list, str(kind_list))
    harness.check("the answer the host is held to takes every kind the instruction names", missing_list == [],
                  f"exit {exit_code}, not in the answer's shape: {missing_list}")


def test_words_that_point_back_without_saying_at_what_are_found_by_the_program_defect():
    # Defect: a long video said "the second bomb, Baker, the one you saw at the start", and the owner: "Which start,
    # start of what?" The critic's instruction asked for such words, and the model, given those very words, named none.
    # Fix: the program searches the words itself and adds each such sentence to the reading as a major fault.
    scene_list = [{"title": "The opening", "words": ["A bomb threw the lagoon into the sky."]},
                  {"title": "Baker", "words": ["Then came the second bomb, the one you saw at the start. It went off under water.",
                                               "At the start of the war the islands were quiet.",
                                               "It is the bomb that opened this video, the one you saw at the start of this video."]}]
    fault_list = story_check_service.list_pointing_back_faults(scene_list=scene_list)
    harness.check("only the sentence that says no start of what is found",
                  [(fault["scene"], fault["animation"]) for fault in fault_list] == [(2, 1)], str(fault_list))
    harness.check("the fault is an unclear sentence, major, and quotes the words and what a listener asks",
                  fault_list and fault_list[0]["kind"] == "unclear_sentence" and fault_list[0]["severity"] == "major"
                  and "at the start" in fault_list[0]["detail"], str(fault_list))
    result = story_check_service.read_result(answer_text='{"links": [], "issues": [], "viewer": ""}', scene_list=scene_list)
    harness.check("a reading whose model named no fault still carries it",
                  [issue["kind"] for issue in result["issues"]] == ["unclear_sentence"], str(result["issues"]))
    named_answer = json.dumps({"links": [], "viewer": "",
                               "issues": [{"scene": 2, "animation": 1, "kind": "unclear_sentence", "severity": "major",
                                           "detail": "the start of what?", "fix": "say the start of this video"}]})
    harness.check("a fault the model already named for that sentence is listed once",
                  len(story_check_service.read_result(answer_text=named_answer, scene_list=scene_list)["issues"]) == 1, "")


def test_scenes_with_no_spoken_words_and_an_answer_with_no_reading_are_refused_by_name():
    try:
        story_check_service.build_request_body(scene_list=[{"title": "The castle", "words": ["", "  "]}], model="the-critic")
        refusal = ""
    except StoryCheckInputError as error:
        refusal = str(error)
    harness.check("scenes of titles alone are refused: there is nothing to read", "no spoken words" in refusal, refusal)
    try:
        story_check_service.read_result(answer_text="I could not read it.", scene_list=[])
        refusal = ""
    except StoryCheckAnswerError as error:
        refusal = str(error)
    harness.check("an answer that holds no reading is refused, so the caller asks again", "Try again" in refusal, refusal)


def test_with_no_model_named_nothing_is_sent_and_it_exits_2():
    exit_code, request = _run_command(data=SCRIPT, model="")

    harness.check("no model named exits 2 and sends nothing", exit_code == 2 and request == {}, f"exit {exit_code}")


def test_the_first_spoken_sentence_after_a_scene_with_no_words_is_no_thrown_fact_defect():
    # The defect: a video that opens on a scene with no words got its first spoken sentence counted as a thrown fact,
    # since the critic wrote `nothing` before it, and no wording could ever pass.
    # The fix: the program never counts the video's first spoken sentence as thrown.
    scene_list = [{"title": "Roles", "words": [""]}, {"title": "Opening", "words": ["Here is the actor.", "He was shy."]}]
    answer = json.dumps({"links": [[2, 1, "first sentence", "nothing", ""], [2, 2, "only a new fact", "nothing", "fix"]],
                         "issues": [], "viewer": ""})
    result = story_check_service.read_result(answer_text=answer, scene_list=scene_list)

    harness.check("only the second spoken sentence is a thrown fact",
                  result["thrownFacts"] == 1 and result["issues"][0]["animation"] == 2, str(result["issues"]))


def test_a_who_is_build_refuses_words_read_as_a_viewer_by_nobody_defect():
    # The defect: an actor Short's words, written into a Studio project and changed after its critics, went to the voice
    # with no "Read as a viewer"; the owner sent the video back as facts thrown with no transition.
    # The fix: the reading is kept beside the project, and a who-is build refuses words it has not passed as they are.
    project = {"concept": "who-is", "videoStyle": "who-is-actor", "kind": "short",
               "scenes": [{"id": "s1", "title": "The opening", "animations": [{"words": "Here is the actor."}]}]}
    scene_list = story_check_service.list_project_scenes(project)
    clean_reading = {"issues": [{"severity": "major", "kind": "no_thread"}], "thrownFacts": 0}   # a whole-video fault guides, never refuses
    with tempfile.TemporaryDirectory() as folder:
        project_dir = Path(folder)
        unread_refusals = studio_project_service.list_story_check_refusals(project=project, project_dir=project_dir)
        story_check_service.write_record(project_dir=project_dir, result=clean_reading, scene_list=scene_list)
        passed_refusals = studio_project_service.list_story_check_refusals(project=project, project_dir=project_dir)
        project["scenes"][0]["animations"][0]["words"] = "Here is the actor, changed after the reading."
        changed_refusals = studio_project_service.list_story_check_refusals(project=project, project_dir=project_dir)
        faulty_reading = {"issues": [{"severity": "major"}, {"severity": "major"}], "thrownFacts": 2}
        story_check_service.write_record(project_dir=project_dir, result=faulty_reading,
                                         scene_list=story_check_service.list_project_scenes(project))
        faulty_refusals = studio_project_service.list_story_check_refusals(project=project, project_dir=project_dir)
    no_concept_refusals = studio_project_service.list_story_check_refusals(project={"scenes": project["scenes"]},
                                                                           project_dir=Path(folder))

    harness.check("words nobody read are refused", len(unread_refusals) == 1 and "Read as a viewer" in unread_refusals[0],
                  str(unread_refusals))
    harness.check("the words the reading passed build", passed_refusals == [], str(passed_refusals))
    harness.check("words changed after the reading are refused", len(changed_refusals) == 1, str(changed_refusals))
    harness.check("a reading with sentences nothing leads to is refused with their count",
                  len(faulty_refusals) == 1 and "2 sentence(s)" in faulty_refusals[0], str(faulty_refusals))
    harness.check("a project with no concept is not asked for it", no_concept_refusals == [], str(no_concept_refusals))
