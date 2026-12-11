"""The harness host: a role whose model is `harness:` is answered by an agent outside d2v (a harness such as Claude
Code), not by a model. d2v writes the request where the agent reads it, waits for the answer on a pipe, and treats the
answer exactly as a model's reply."""

import argparse
import contextlib
import json
import logging
import os
import socket
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

from langchain_core.messages import HumanMessage, SystemMessage

from support import harness
from support import pipeline_fakes

import config
from cli import answer_command
from models.harness_errors import HarnessAnswerMissing, HarnessNotWaiting
from services import chain_dispatch_service
from services import chat_model_service
from services import harness_chat_client
from services import harness_pipe_service

PNG_BYTES = bytes.fromhex("89504e470d0a1a0a")                 # a PNG's signature; enough for a file the agent opens
INSTRUCTIONS_DIR = Path(__file__).resolve().parents[2] / "agent-context" / "instructions"


def _answer_when_waiting(request_dir: Path,
                         answer_text: str) -> harness_chat_client.HarnessChatModel:
    """A harness model whose request, the moment the run waits, is answered from another thread, as the `answer`
    command would."""

    def answer(request_path: Path) -> None:
        threading.Thread(target=harness_pipe_service.send_answer,
                         args=(harness_pipe_service.build_pipe_path(request_dir), answer_text)).start()

    return harness_chat_client.HarnessChatModel(request_dir=request_dir, deadline_s=30.0, notify=answer)


def test_a_request_is_written_for_the_agent_and_its_answer_comes_back_as_the_reply():
    request_dir = Path(tempfile.mkdtemp())
    model = _answer_when_waiting(request_dir, json.dumps({"title": "A latte"}))
    reply = model.invoke([SystemMessage(content="You plan a short video."), HumanMessage(content="Plan it.")])
    request = (request_dir / harness_chat_client.REQUEST_FILE).read_text(encoding="utf-8")
    harness.check("the reply is the agent's answer, word for word", json.loads(reply.content) == {"title": "A latte"},
                  str(reply.content))
    harness.check("the request holds the instruction and the message, each under its own heading",
                  "You plan a short video." in request and "Plan it." in request
                  and request.index("# Instruction") < request.index("# Message"), request[:300])


def test_an_image_in_the_request_is_saved_as_a_file_the_agent_can_open():
    request_dir = Path(tempfile.mkdtemp())
    model = _answer_when_waiting(request_dir, "{}")
    url = "data:image/png;base64," + __import__("base64").b64encode(PNG_BYTES).decode("ascii")
    model.invoke([SystemMessage(content="You check pictures."),
                  HumanMessage(content=[{"type": "text", "text": "Animation 1."},
                                        {"type": "image_url", "image_url": {"url": url}}])])
    request = (request_dir / harness_chat_client.REQUEST_FILE).read_text(encoding="utf-8")
    images = sorted(request_dir.glob("image-*.png"))
    harness.check("the still is written as a PNG file", len(images) == 1 and images[0].read_bytes() == PNG_BYTES,
                  str(images))
    harness.check("and the request names that file where the image was", images and str(images[0]) in request,
                  request[:400])


def test_a_jpeg_place_picture_reaches_the_agent_as_the_picture_defect():
    # Defect: a scene designer was shown an earlier scene's place (a hallway drawn as JPEG) to stand people on its floor,
    # but the request file held noise: only a PNG header was stripped, so the JPEG's header was decoded with the picture.
    # Fix: any image header is stripped and the file keeps its own ending.
    request_dir = Path(tempfile.mkdtemp())
    model = _answer_when_waiting(request_dir, "{}")
    jpeg_bytes = b"\xff\xd8\xff\xe0" + b"a hallway" * 20
    url = "data:image/jpeg;base64," + __import__("base64").b64encode(jpeg_bytes).decode("ascii")
    model.invoke([SystemMessage(content="You design a scene."),
                  HumanMessage(content=[{"type": "text", "text": "The place:"},
                                        {"type": "image_url", "image_url": {"url": url}}])])
    images = sorted(request_dir.glob("image-*.*"))
    harness.check("the place's picture is written whole, as a JPEG file",
                  len(images) == 1 and images[0].suffix == ".jpg" and images[0].read_bytes() == jpeg_bytes,
                  str(images))


def test_an_answer_for_another_worker_is_named_before_it_is_sent_defect():
    # Defect: a casting answer was sent while a repair step waited; the run took it as the repair and the scene lost a
    # try. Fix: `answer` reads the waiting request's schema and names the fields the answer lacks.
    schema = {"properties": {"edits": {"type": "array"}}, "required": ["edits"], "type": "object"}
    request = "Worker: enhancer s03-salt\n\n# Instruction\n...\n" + json.dumps(schema)
    mismatch = harness_pipe_service.find_answer_mismatch(request, {"looks": []})
    harness.check("a casting answer to a waiting repair is named with what is missing",
                  mismatch is not None and "enhancer s03-salt" in mismatch and "edits" in mismatch, str(mismatch))
    harness.check("the right answer passes", harness_pipe_service.find_answer_mismatch(request, {"edits": []}) is None)
    harness.check("a request with no schema line checks nothing",
                  harness_pipe_service.find_answer_mismatch("Worker: x\n\ntext", {"a": 1}) is None)


def test_a_run_ends_cleanly_on_a_system_with_no_named_pipes_defect():
    # Defect: on Windows every run, a dry run too, ended in a traceback and exit code 1: its end-of-run notice to a
    # listening harness opened a named pipe with `os.O_NONBLOCK`, which Windows lacks. Fix: with no named pipes on the
    # system, nobody can listen, and the notice goes nowhere.
    request_dir = Path(tempfile.mkdtemp())
    system = harness_pipe_service.os
    removed = {name: getattr(system, name) for name in ("mkfifo", "O_NONBLOCK") if hasattr(system, name)}
    for name in removed:                                    # the os module as Windows has it
        delattr(system, name)
    try:
        harness_pipe_service.send_notice(request_dir, "run ended; its console says how")
        failure = ""
    except AttributeError as failed:
        failure = str(failed)
    finally:
        for name, value in removed.items():
            setattr(system, name, value)
    harness.check("the notice is sent to nobody, with no error", failure == "", failure)


@contextlib.contextmanager
def _without_named_pipes():
    """The os module as Windows has it: no named pipes."""

    system = harness_pipe_service.os
    removed = {name: getattr(system, name) for name in ("mkfifo", "O_NONBLOCK") if hasattr(system, name)}
    for name in removed:
        delattr(system, name)
    try:
        yield
    finally:
        for name, value in removed.items():
            setattr(system, name, value)


def test_a_run_without_named_pipes_takes_its_answer_on_a_local_port_defect():
    # Defect: on Windows the skill's `mvs answer` could never reach a waiting run: the run waited on a named pipe,
    # and `os.mkfifo` does not exist there, so every request ended in an AttributeError and no video could be made
    # through the skill. Fix: with no named pipes the run listens on a free port of its own machine, writes the port
    # into `answer.pipe`, and `answer` sends the line to that port.
    request_dir = Path(tempfile.mkdtemp())
    with _without_named_pipes():
        model = _answer_when_waiting(request_dir, '{"title": "Over the port"}')
        reply = model.invoke([HumanMessage(content="Plan it.")])
        port_file_left = harness_pipe_service.build_pipe_path(request_dir).exists()
    harness.check("the answer sent to the port comes back as the reply", reply.content == '{"title": "Over the port"}',
                  str(reply.content))
    harness.check("the port is removed once the run has its answer, so nobody is thought to wait",
                  not port_file_left)


def test_a_process_of_its_own_answers_a_waiting_run_on_a_system_without_named_pipes_defect():
    # Defect: the same as above, seen from the `answer` command, which is a separate process from the run.
    # Fix: the sender reads the port from `answer.pipe` and connects to it from any process.
    request_dir = Path(tempfile.mkdtemp())
    sender_code = ("import os, sys\n"
                   "from pathlib import Path\n"
                   "if hasattr(os, 'mkfifo'):\n"
                   "    del os.mkfifo\n"
                   "from services import harness_pipe_service\n"
                   "harness_pipe_service.send_answer(harness_pipe_service.build_pipe_path(Path(sys.argv[1])), "
                   "'{\"from\": \"another process\"}')\n")

    def answer_from_another_process(request_path: Path) -> None:
        subprocess.run([sys.executable, "-c", sender_code, str(request_dir)], cwd=str(config.PLAYBOOK_ROOT / "src"),
                       check=True)

    with _without_named_pipes():
        model = harness_chat_client.HarnessChatModel(request_dir=request_dir, deadline_s=60.0,
                                                     notify=lambda request_path: threading.Thread(
                                                         target=answer_from_another_process,
                                                         args=(request_path,)).start())
        reply = model.invoke([HumanMessage(content="Plan it.")])
    harness.check("an answer from another process reaches the waiting run", reply.content == '{"from": "another process"}',
                  str(reply.content))


def test_notices_reach_an_answer_that_waits_on_a_system_without_named_pipes_defect():
    # Defect: `answer --wait` opened a named pipe to hear which request the run asks for next, which Windows lacks.
    # Fix: it listens on a port of its own, and the run's notice goes to that port.
    request_dir = Path(tempfile.mkdtemp())
    with _without_named_pipes():
        handles = harness_pipe_service.open_notice_handles(request_dir)
        harness.check("no notice before the deadline is None, not a hang",
                      harness_pipe_service.wait_for_notice(handles, 0.2) is None)
        handles = harness_pipe_service.open_notice_handles(request_dir)
        harness_pipe_service.send_notice(request_dir, "waiting: reviewer s03-order-line · request: request.md")
        notice = harness_pipe_service.wait_for_notice(handles, 5.0)
        notice_file_left = (request_dir / harness_pipe_service.NOTICE_PIPE_FILE).exists()
        harness_pipe_service.send_notice(request_dir, "run ended; its console says how")
    harness.check("the run's notice reaches the listener", notice == "waiting: reviewer s03-order-line · request: request.md",
                  str(notice))
    harness.check("nothing is left to send to once the listener has closed", not notice_file_left)


def test_an_answer_sent_to_a_port_nobody_listens_on_is_refused_by_name_defect():
    # Defect: a run that ended left its port number in `answer.pipe`, and an answer sent later was a refused connection
    # shown as a traceback. Fix: a port nobody listens on counts as no run waiting, like a missing file.
    request_dir = Path(tempfile.mkdtemp())
    unused = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    unused.bind((harness_pipe_service.LOCAL_ADDRESS, 0))
    port = unused.getsockname()[1]
    unused.close()
    port_file = harness_pipe_service.build_pipe_path(request_dir)
    port_file.write_text(str(port), encoding="utf-8")
    with _without_named_pipes():
        try:
            harness_pipe_service.send_answer(port_file, "{}")
            harness.check("sending to a stale port raises", False)
        except HarnessNotWaiting as nobody:
            harness.check("sending to a stale port raises, saying no run waits", "no run" in str(nobody), str(nobody))
        try:
            harness_pipe_service.send_answer(harness_pipe_service.build_pipe_path(Path(tempfile.mkdtemp())), "{}")
            harness.check("sending with no port file raises", False)
        except HarnessNotWaiting as nobody:
            harness.check("sending with no port file raises, saying no run waits", "no run" in str(nobody), str(nobody))


def test_no_answer_before_the_deadline_is_named_not_waited_on_forever():
    request_dir = Path(tempfile.mkdtemp())
    model = harness_chat_client.HarnessChatModel(request_dir=request_dir, deadline_s=0.05, notify=None)
    try:
        model.invoke([HumanMessage(content="Plan it.")])
        harness.check("a missing answer raises", False)
    except HarnessAnswerMissing as missing:
        harness.check("a missing answer raises, naming the request", "request.md" in str(missing), str(missing))


def test_a_role_on_the_harness_host_gets_the_harness_model_with_its_deadline_and_the_prompted_method():
    settings = config.ModelSettings(spec="harness:agent", request_timeout_s=1234, sampling={"top_k": 20})
    model = chat_model_service._build(settings)
    harness.check("the role is answered by the harness, sampling left aside",
                  isinstance(model, harness_chat_client.HarnessChatModel), type(model).__name__)
    harness.check("its request waits in d2v's harness folder, as long as the role's timeout",
                  model.request_dir == config.HARNESS_DIR and model.deadline_s == 1234, str(model.request_dir))
    harness.check("the answer is read as prompted JSON",
                  chat_model_service._STRUCTURED_DEFAULT["harness"] == "prompted")


def test_the_harness_profile_puts_every_role_on_the_harness_host():
    overrides = config.read_settings_files(config.DEFAULT_CONFIG_FILE, config.build_profile_path("harness"))
    profiled = config.Settings(**overrides)
    specs = {role: profiled.resolve_model_for(role).spec for role in config.ROLES}
    harness.check("every role's model is the harness", all(spec.startswith("harness:") for spec in specs.values()),
                  str(specs))


def test_an_outline_call_answered_through_the_harness_parses_like_a_model_reply():
    request_dir = Path(tempfile.mkdtemp())
    outline = json.loads(pipeline_fakes.ANSWERS_FILE.read_text(encoding="utf-8"))["outline"]
    model = _answer_when_waiting(request_dir, json.dumps(outline, indent=2))
    messages = [SystemMessage(content="You plan a short narrated educational video."), HumanMessage(content="Plan it.")]
    result = chain_dispatch_service.invoke_chain(model, "planner", "outline", messages)
    request = (request_dir / harness_chat_client.REQUEST_FILE).read_text(encoding="utf-8")
    harness.check("the answer parses into the outline", result.parsed is not None
                  and result.parsed["title"] == outline["title"], str(result.parsing_error or result.detail)[:300])
    harness.check("the request ends with the schema the answer must match", '"scenes"' in request[-3000:],
                  request[-300:])


def test_the_answer_command_refuses_a_file_that_is_not_one_json_object_before_it_reaches_the_run():
    request_dir = Path(tempfile.mkdtemp())
    broken = request_dir / "answer.json"
    broken.write_text('{"title": "A latte"', encoding="utf-8")
    args = argparse.Namespace(answer_file=str(broken), logger=logging.getLogger("test"))
    harness.check("a half-written answer exits 2 and is not sent", answer_command.cmd_answer(args) == 2)
    listed = request_dir / "list.json"
    listed.write_text("[1, 2]", encoding="utf-8")
    harness.check("a JSON list is not one object, and exits 2",
                  answer_command.cmd_answer(argparse.Namespace(answer_file=str(listed), logger=args.logger)) == 2)


def test_the_worker_and_its_scene_are_named_from_the_instruction_and_the_message():
    review = [SystemMessage(content="# Your job\n\nYou check the pictures of one scene of a video."),
              HumanMessage(content=[{"type": "text", "text": "Scene s03-order-line, animation 1."}])]
    direct = [SystemMessage(content="You plan the pictures of a whole narrated educational video."),
              HumanMessage(content="Scenes: s01-intro, s02-order-path")]
    harness.check("a reviewer is named with its scene", harness_chat_client.name_worker(review) == "reviewer s03-order-line",
                  harness_chat_client.name_worker(review))
    harness.check("the director plans the whole video, so no scene is named",
                  harness_chat_client.name_worker(direct) == "director", harness_chat_client.name_worker(direct))
    # Defect: the picture critic, shown the whole video before its picture, was always named after the first scene
    critique = [SystemMessage(content="You judge the description an image model will draw."),
                HumanMessage(content="Scene s01-intro: ...\nScene s03-day: ...\nThe picture belongs to scene s03-day.")]
    harness.check("the picture critic is named with its picture's scene",
                  harness_chat_client.name_worker(critique).endswith("s03-day"), harness_chat_client.name_worker(critique))
    harness.check("an instruction no marker knows is a plain worker", harness_chat_client.name_worker(
        [SystemMessage(content="Do something."), HumanMessage(content="s01-intro")]) == "worker s01-intro")
    for instruction in sorted(INSTRUCTIONS_DIR.glob("*.md")):
        text = instruction.read_text(encoding="utf-8")
        harness.check(f"{instruction.name} opens with a sentence that names its worker",
                      any(marker in text for marker in harness_chat_client.WORKER_MARKERS), instruction.name)


def test_answer_wait_prints_the_next_worker_the_run_asks_for():
    request_dir = Path(tempfile.mkdtemp())
    waiting = threading.Event()
    model = harness_chat_client.HarnessChatModel(request_dir=request_dir, deadline_s=30.0,
                                                 notify=lambda request_path: waiting.set())
    first = [SystemMessage(content="You plan the pictures of a whole narrated educational video."),
             HumanMessage(content="Plan it.")]
    second = [SystemMessage(content="You check the pictures of one scene."), HumanMessage(content="Scene s03-order-line")]

    def run() -> None:
        model.invoke(first)
        model.invoke(second)

    run_thread = threading.Thread(target=run)
    run_thread.start()
    harness.check("the run waits for its first answer", waiting.wait(30.0))
    answer = request_dir / "answer.json"
    answer.write_text('{"cast": []}', encoding="utf-8")
    lines: list[str] = []
    logger = logging.getLogger("answer-wait-test")
    logger.setLevel(logging.INFO)
    logger.addHandler(type("Keep", (logging.Handler,), {"emit": lambda self, record: lines.append(record.getMessage())})())
    saved_dir, config.HARNESS_DIR = config.HARNESS_DIR, request_dir
    try:
        code = answer_command.cmd_answer(argparse.Namespace(answer_file=str(answer), wait_s=30.0, logger=logger))
    finally:
        config.HARNESS_DIR = saved_dir
    harness_pipe_service.send_answer(harness_pipe_service.build_pipe_path(request_dir), "{}")
    run_thread.join(30.0)
    harness.check("it exits 0 and prints the reviewer and its scene",
                  code == 0 and any("waiting: reviewer s03-order-line" in line for line in lines), str(lines))
    request = (request_dir / harness_chat_client.REQUEST_FILE).read_text(encoding="utf-8")
    harness.check("the request file names its worker on the first line",
                  request.startswith("Worker: reviewer s03-order-line"), request[:80])


def test_answer_wait_says_so_when_the_run_says_nothing_in_time():
    request_dir = Path(tempfile.mkdtemp())
    handles = harness_pipe_service.open_notice_handles(request_dir)
    harness.check("no notice before the deadline is None, not a hang",
                  harness_pipe_service.wait_for_notice(handles, 0.2) is None)
    handles = harness_pipe_service.open_notice_handles(request_dir)
    harness_pipe_service.send_notice(request_dir, "run ended; its console says how")
    harness.check("the run's end reaches the listener",
                  harness_pipe_service.wait_for_notice(handles, 5.0) == "run ended; its console says how")


def test_an_answer_sent_while_no_run_waits_is_refused_by_name():
    request_dir = Path(tempfile.mkdtemp())
    try:
        harness_pipe_service.send_answer(harness_pipe_service.build_pipe_path(request_dir), "{}")
        harness.check("sending with nobody waiting raises", False)
    except HarnessNotWaiting as nobody:
        harness.check("sending with nobody waiting raises, saying no run waits", "no run" in str(nobody), str(nobody))


def test_a_second_skill_mode_run_uses_its_own_request_folder_when_one_is_set():
    own_dir = Path(tempfile.mkdtemp()) / "second-run"
    env_dict = {**os.environ, config.HARNESS_DIR_ENV_VAR: str(own_dir)}
    printed = subprocess.run([sys.executable, "-c", "import config; print(config.HARNESS_DIR)"],
                             cwd=str(config.PLAYBOOK_ROOT / "src"),
                             env=env_dict,
                             capture_output=True,
                             text=True)
    harness.check("the run's request folder is the one the variable names", printed.stdout.strip() == str(own_dir),
                  printed.stdout + printed.stderr)


def test_the_skill_never_starts_a_run_that_waits_for_the_agents_answers_defect():
    # Defect: the skill had the agent start `mvs run --profile harness` and answer the requests the program wrote, so
    # the program decided what the agent read and never gave it the style's example. Fix: the agent drives the steps
    # and calls the program as a tool; the skill names the waiting commands only to forbid them.
    skill_text = (config.PLAYBOOK_ROOT / "skill" / "media-vibe-studio" / "SKILL.md").read_text(encoding="utf-8")
    harness.check("the skill tells the agent to print the video's steps", "mvs workflow --style" in skill_text)
    harness.check("the skill builds the video as a Studio project", "mvs build --project" in skill_text)
    harness.check("the skill names a waiting command only in the line that forbids it",
                  skill_text.count("--profile harness") == 1 and skill_text.count("mvs answer") == 1, skill_text[:200])
