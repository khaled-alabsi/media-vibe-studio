"""`mvs draw` draws a video's list of pictures on a model server, each from its words, its look sentence and a real
photo of its person, and starts the server when nobody answers. A stand-in server answers here; no model runs."""

import argparse
import base64
import contextlib
import io
import json
import tempfile
import threading
from http.server import BaseHTTPRequestHandler
from http.server import ThreadingHTTPServer
from pathlib import Path

from PIL import Image

from support import harness

import config
from cli import draw_command
from models.drawing_job import DrawingJobSpec
from services import drawing_list_service
from services import model_server_process_service

LOOK = "A clear picture in natural colours, no text."


def _make_png_bytes() -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", (16, 16), (200, 120, 40)).save(buffer, format="PNG")

    return buffer.getvalue()


class _StandInHandler(BaseHTTPRequestHandler):
    """Answers `/v1/models` and `/v1/images/edits` as the model server does, and keeps each edits body it got."""

    body_list: list[bytes] = []

    def log_message(self, format, *args) -> None:  # the stand-in prints nothing
        return

    def do_GET(self) -> None:
        self._answer(payload={"data": [{"id": "klein"}]})

    def do_POST(self) -> None:
        type(self).body_list.append(self.rfile.read(int(self.headers["Content-Length"])))
        self._answer(payload={"data": [{"b64_json": base64.b64encode(_make_png_bytes()).decode("ascii")}]})

    def _answer(self, payload: dict) -> None:
        content = json.dumps(payload).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)


def _start_stand_in(port: int) -> ThreadingHTTPServer:
    server = ThreadingHTTPServer(("127.0.0.1", port), _StandInHandler)
    threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True).start()

    return server


def _stop_stand_in(server: ThreadingHTTPServer) -> None:
    server.shutdown()
    server.server_close()


@contextlib.contextmanager
def _serve_stand_in():
    _StandInHandler.body_list = []
    server = _start_stand_in(port=0)
    try:
        yield f"http://127.0.0.1:{server.server_address[1]}/v1"
    finally:
        _stop_stand_in(server=server)


def _write_list(folder: Path) -> Path:
    (folder / "refs").mkdir()
    (folder / "refs" / "actor-2008.jpg").write_bytes(_make_png_bytes())
    list_path = folder / "draw-jobs.json"
    list_path.write_text(json.dumps({"ref_dir": str(folder / "refs"), "strip_look": LOOK,
                                     "jobs": [{"id": "strip-1", "look": "strip", "ref": "actor-2008.jpg", "seed": 7,
                                               "prompt": "A captain seen from behind on a bridge."},
                                              {"id": "strip-2", "look": "strip", "ref": "actor-2008.jpg", "seed": 8,
                                               "prompt": "A surgeon seen from behind."}]}), encoding="utf-8")

    return list_path


def _parse(*argument_list: str) -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    draw_command.add_draw_arguments(parser)

    return parser.parse_args(list(argument_list))


def test_each_picture_of_the_list_is_drawn_from_its_words_its_look_and_the_persons_photo():
    with tempfile.TemporaryDirectory() as folder, _serve_stand_in() as server_url:
        list_path = _write_list(folder=Path(folder))
        printed = io.StringIO()
        with contextlib.redirect_stdout(printed):
            exit_code = draw_command.cmd_draw(_parse(str(list_path), "--only", "strip-2", "--suffix=-c",
                                                     "--server", server_url))
        picture_path = Path(folder) / "drawings" / "strip-2-c.png"
        harness.check("the command ends well", exit_code == 0, printed.getvalue())
        harness.check("the one asked for is drawn under its name with the suffix, and the other is not",
                      picture_path.is_file() and not (Path(folder) / "drawings" / "strip-1-c.png").exists(),
                      str(list(Path(folder).rglob("*.png"))))
        harness.check("it prints the seconds the picture took", "strip-2 drawn in" in printed.getvalue(),
                      printed.getvalue())
        body = _StandInHandler.body_list[0] if _StandInHandler.body_list else b""
        harness.check("the model reads the look sentence first, then the prompt",
                      f"{LOOK} A surgeon seen from behind.".encode("utf-8") in body, body[:400].decode("utf-8", "replace"))
        harness.check("the person's photo goes as the reference picture with the job's seed",
                      b'name="image[]"; filename="actor-2008.jpg"' in body and b'name="seed"\r\n\r\n8' in body,
                      body[:400].decode("utf-8", "replace"))


def test_a_drawings_words_open_with_the_videos_look_defect():
    # Defect: the look sentence came after a 200-word prompt, and klein drew in colour for a charcoal look and like a
    # photo for a pencil look. Fix: the look sentence opens the words the model reads, before the prompt.
    job = DrawingJobSpec(job_id="strip-1", prompt="A captain seen from behind.", look_sentence=LOOK,
                         reference_path=Path("actor.jpg"), seed=1)
    harness.check("the look sentence comes before the prompt", job.build_full_prompt() == f"{LOOK} A captain seen from behind.",
                  job.build_full_prompt())
    with tempfile.TemporaryDirectory() as folder:
        job_list = drawing_list_service.load_drawing_jobs(list_path=_write_list(folder=Path(folder)))
    harness.check("the list's drawings come in its order, each with its look sentence and seed",
                  [(one.job_id, one.look_sentence, one.seed) for one in job_list] == [("strip-1", LOOK, 7),
                                                                                       ("strip-2", LOOK, 8)],
                  str(job_list))


def test_the_clothes_of_a_reference_photo_are_named_in_every_drawing_made_from_it_defect():
    # Defect: a dancer in a magenta top came back with one black sleeve in three drawings out of three, since their words never named the sleeves' colour.
    # Fix: the list says once what the person on a reference photo wears (`clothes`), and every drawing made from that photo gets these words.
    with tempfile.TemporaryDirectory() as folder:
        list_path = _write_list(folder=Path(folder))
        list_dict = json.loads(list_path.read_text(encoding="utf-8"))
        list_dict["jobs"].append({"id": "flower", "look": "strip", "seed": 9, "prompt": "A flower."})
        clothes = "Both sleeves are bright magenta."
        list_path.write_text(json.dumps({**list_dict, "clothes": {"actor-2008.jpg": clothes}}), encoding="utf-8")
        job_list = drawing_list_service.load_drawing_jobs(list_path=list_path)
        harness.check("the clothes stand between the look and the prompt, only where the photo is used",
                      [job.build_full_prompt() for job in job_list] == [f"{LOOK} {clothes} A captain seen from behind on a bridge.",
                                                                        f"{LOOK} {clothes} A surgeon seen from behind.",
                                                                        f"{LOOK} A flower."],
                      str(job_list))
        list_path.write_text(json.dumps({**list_dict, "clothes": {"actor-2009.jpg": clothes}}), encoding="utf-8")
        refusal = ""
        try:
            drawing_list_service.load_drawing_jobs(list_path=list_path, asked_id_list=["strip-1"])
        except ValueError as error:  # the refusal this check reads
            refusal = str(error)
        harness.check("clothes of a photo no drawing uses are refused by the photo's name", "actor-2009.jpg" in refusal, refusal)


def test_a_drawing_with_no_person_is_drawn_without_a_reference_photo_defect():
    # Defect: every drawing of a list had to name a reference photo, so a drawing of things alone (a song page on a
    # piano) was refused, and with it every other drawing of the list.
    # Fix: a drawing that names no reference photo is drawn from its words alone.
    with tempfile.TemporaryDirectory() as folder, _serve_stand_in() as server_url:
        list_path = Path(folder) / "draw-jobs.json"
        list_path.write_text(json.dumps({"strip_look": LOOK,
                                         "jobs": [{"id": "song-page", "look": "strip", "seed": 9,
                                                   "prompt": "A page of music on a piano."}]}), encoding="utf-8")
        printed = io.StringIO()
        with contextlib.redirect_stdout(printed):
            exit_code = draw_command.cmd_draw(_parse(str(list_path), "--size", "768x1344", "--server", server_url))
        harness.check("the picture is drawn", exit_code == 0 and (Path(folder) / "drawings" / "song-page.png").is_file(),
                      printed.getvalue())
        body = json.loads(_StandInHandler.body_list[0]) if _StandInHandler.body_list else {}
        harness.check("the model gets the look, the words, the size and the seed",
                      (body.get("prompt"), body.get("size"), body.get("seed"), body.get("model"))
                      == (f"{LOOK} A page of music on a piano.", "768x1344", 9, "klein"), str(body))


def test_a_drawing_whose_reference_photo_is_missing_is_refused_by_name():
    with tempfile.TemporaryDirectory() as folder:
        list_path = _write_list(folder=Path(folder))
        (Path(folder) / "refs" / "actor-2008.jpg").unlink()
        printed = io.StringIO()
        with contextlib.redirect_stdout(printed):
            exit_code = draw_command.cmd_draw(_parse(str(list_path), "--server", "http://127.0.0.1:9/v1"))
        harness.check("the list is refused, naming the drawing and its photo",
                      exit_code == 2 and "strip-1" in printed.getvalue() and "actor-2008.jpg" in printed.getvalue(),
                      printed.getvalue())


def test_a_portrait_is_drawn_before_the_drawings_that_take_it_as_their_reference_defect():
    # Defect: `--only` with the first portrait was refused, since other drawings of the list name that portrait as their
    # reference and it was not drawn yet. Fix: only the drawings asked for must have their reference photo.
    with tempfile.TemporaryDirectory() as folder, _serve_stand_in() as server_url:
        list_path = Path(folder) / "draw-jobs.json"
        list_path.write_text(json.dumps({"ref_dir": folder, "film_look": LOOK,
                                         "jobs": [{"id": "portrait", "look": "film", "seed": 1, "prompt": "A runner."},
                                                  {"id": "sprint", "look": "film", "ref": "portrait.png", "seed": 2,
                                                   "prompt": "The same runner sprints."}]}), encoding="utf-8")
        printed = io.StringIO()
        with contextlib.redirect_stdout(printed):
            portrait_code = draw_command.cmd_draw(_parse(str(list_path), "--only", "portrait", "--server", server_url))
            sprint_code = draw_command.cmd_draw(_parse(str(list_path), "--only", "sprint", "--server", server_url))
            unknown_code = draw_command.cmd_draw(_parse(str(list_path), "--only", "jump", "--server", server_url))
        harness.check("the portrait is drawn", portrait_code == 0 and (Path(folder) / "drawings" / "portrait.png").is_file(),
                      printed.getvalue())
        harness.check("the drawing whose reference is missing is refused by name when it is asked for",
                      sprint_code == 2 and "drawing 'sprint': its reference photo" in printed.getvalue(), printed.getvalue())
        harness.check("a name the list does not hold is still refused",
                      unknown_code == 2 and "the list has no drawing named jump" in printed.getvalue(), printed.getvalue())


def test_a_model_server_that_does_not_answer_is_started_before_the_first_drawing_defect():
    # Defect: the model server died twice with the session that started it, and every drawing loop then failed until a
    # person started it again by hand. Fix: `mvs draw` starts the model server mvs-sp at its address when nobody answers.
    with tempfile.TemporaryDirectory() as folder:
        list_path = _write_list(folder=Path(folder))
        _StandInHandler.body_list = []
        probe = _start_stand_in(port=0)                       # a free port, closed again so nobody answers there
        port = probe.server_address[1]
        _stop_stand_in(server=probe)
        start_list = []
        started_server_list = []

        def start_stand_in(command: list[str], **_) -> None:
            start_list.append(command)
            started_server_list.append(_start_stand_in(port=port))

        (Path(folder) / "main.py").write_text("", encoding="utf-8")
        replaced_settings = config.settings.model_server
        config.settings.model_server = config.ModelServerSettings(directory=folder)
        replaced_starter = model_server_process_service.set_process_starter(start_stand_in)
        replaced_sleeper = draw_command.set_sleeper(lambda seconds: None)
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                exit_code = draw_command.cmd_draw(_parse(str(list_path), "--only", "strip-1",
                                                         "--server", f"http://127.0.0.1:{port}/v1"))
        finally:
            config.settings.model_server = replaced_settings
            model_server_process_service.set_process_starter(replaced_starter)
            draw_command.set_sleeper(replaced_sleeper)
            for server in started_server_list:
                _stop_stand_in(server=server)
        harness.check("the server is started once, at the address the drawings go to",
                      [command[-5:] for command in start_list] == [["serve-models", "--host", "127.0.0.1", "--port", str(port)]],
                      str(start_list))
        harness.check("the picture is then drawn on it", exit_code == 0 and len(_StandInHandler.body_list) == 1
                      and (Path(folder) / "drawings" / "strip-1.png").is_file(),
                      f"{exit_code} {len(_StandInHandler.body_list)}")
