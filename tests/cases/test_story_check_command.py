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


def test_with_no_model_named_nothing_is_sent_and_it_exits_2():
    exit_code, request = _run_command(data=SCRIPT, model="")

    harness.check("no model named exits 2 and sends nothing", exit_code == 2 and request == {}, f"exit {exit_code}")
