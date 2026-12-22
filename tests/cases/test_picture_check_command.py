"""`mvs check-pictures`: one scene of a built video sent as pairs, each sentence with the picture on screen as it ends,
to a picture-reading model, whose descriptions a second model then judges. The language host is a stand-in on this
machine that answers each of the two models with a fixed text and keeps the requests it got; the video is three
seconds of plain colour written by the test."""

import argparse
import json
import re
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import cv2
import numpy as np

from support import harness

from cli import picture_check_command
from models.picture_check_errors import PictureCheckAnswerError, PictureCheckInputError
from services import picture_still_service
from steps import picture_check_service

READER_MODEL = "the-picture-reader"                       # the stand-in answers this model with DESCRIPTIONS
JUDGE_MODEL = "the-judge"                                 # and this one with JUDGEMENT
DESCRIPTIONS = {"pictures": [[1, "a stone castle on a hill", "the year 1220"],
                             [2, "a smiling man holding a bird", ""],
                             [3, "a smiling man holding a bird", ""]]}
JUDGEMENT = {"rows": [[1, "the castle being built", "the finished castle", "fits"],
                      [2, "an army around the castle", "a man with a bird, no castle", "fault"],
                      [3, "a duke buying the castle", "the same man with a bird", "fits"]],
             "issues": [{"sentence": 2, "kind": "other_subject", "severity": "minor",
                         "detail": "A man with a bird stands under a sentence about a siege."}]}
TIMING = {"schemaVersion": 1, "language": "en", "totalSeconds": 3.0,     # the shape of a build's 03_timing.json
          "scenes": [{"slug": "s01-opening", "duration": 1.0, "sampleRate": 24000, "audio": "03_audio/s01/scene.wav",
                      "animations": [{"index": 1, "start": 0.0, "end": 1.0, "text": "Welcome."}]},
                     {"slug": "s02-the-castle", "duration": 2.0, "sampleRate": 24000, "audio": "03_audio/s02/scene.wav",
                      "animations": [{"index": 1, "start": 0.0, "end": 0.6, "text": "The castle was built in 1220."},
                                     {"index": 2, "start": 0.6, "end": 1.2, "text": "An army laid siege to it."},
                                     {"index": 3, "start": 1.2, "end": 2.0, "text": "A duke bought it."}]}]}
FRAMES_PER_SECOND = 10                                    # the test video's frame rate
FRAME_SIZE = (320, 180)                                   # its width and height in pixels


class _StandInHost(BaseHTTPRequestHandler):
    """Answers the picture reader with DESCRIPTIONS and the judge with JUDGEMENT, and keeps every request body."""

    request_list: list[dict] = []

    def do_POST(self) -> None:
        request = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        _StandInHost.request_list.append(request)
        reading = DESCRIPTIONS if request.get("model") == READER_MODEL else JUDGEMENT
        body = json.dumps({"choices": [{"message": {"content": json.dumps(reading)}}]}).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *_args) -> None:
        pass


def _write_run(folder: Path) -> tuple[Path, Path]:
    """Give me a run folder with its timing file and a three-second video beside it, written into `folder`."""

    run_folder = folder / "video-1"
    run_folder.mkdir()
    (run_folder / "03_timing.json").write_text(json.dumps(TIMING), encoding="utf-8")
    video_file = folder / "video-1.mp4"
    writer = cv2.VideoWriter(str(video_file), cv2.VideoWriter_fourcc(*"mp4v"), FRAMES_PER_SECOND, FRAME_SIZE)
    for frame_number in range(3 * FRAMES_PER_SECOND):
        frame = np.full(shape=(FRAME_SIZE[1], FRAME_SIZE[0], 3), fill_value=frame_number * 8, dtype=np.uint8)
        writer.write(frame)
    writer.release()

    return run_folder, video_file


def _run_command(reader_model: str,
                 first: int = 1,
                 last: int = 0,
                 is_kept: bool = False) -> tuple[int, list[dict], dict[str, str]]:
    """Give me the command's exit code, the requests the stand-in host got, and the kept folder's text files by name."""

    _StandInHost.request_list = []
    server = HTTPServer(("127.0.0.1", 0), _StandInHost)
    thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True)
    thread.start()
    kept_dict = {}
    try:
        with tempfile.TemporaryDirectory() as folder:
            run_folder, video_file = _write_run(folder=Path(folder))
            keep_folder = Path(folder) / "kept"
            args = argparse.Namespace(run_folder=run_folder, video=video_file, scene=2, first=first, last=last,
                                      url=f"http://127.0.0.1:{server.server_port}/v1", reader_model=reader_model,
                                      model=JUDGE_MODEL, keep=keep_folder if is_kept else None, json=False)
            exit_code = picture_check_command.cmd_check_pictures(args)
            if is_kept:
                kept_dict = {file.name: (file.read_text(encoding="utf-8") if file.suffix != ".jpg" else "")
                             for file in sorted(keep_folder.iterdir())}
    finally:
        server.shutdown()
        server.server_close()

    return exit_code, list(_StandInHost.request_list), kept_dict


def test_each_sentence_goes_to_the_reader_with_its_picture_and_the_descriptions_to_the_judge():
    exit_code, request_list, _ = _run_command(reader_model=READER_MODEL)

    harness.check("the reader is asked first, then the judge",
                  [request.get("model") for request in request_list] == [READER_MODEL, JUDGE_MODEL],
                  str([request.get("model") for request in request_list]))
    reader_part_list = request_list[0]["messages"][1]["content"]
    picture_list = [part for part in reader_part_list if part.get("type") == "image_url"]
    text = "\n".join(part.get("text", "") for part in reader_part_list)
    harness.check("the scene's three sentences reach the reader, numbered, and no other scene's",
                  "Sentence 2: An army laid siege to it." in text and "Welcome." not in text, text[:300])
    harness.check("one picture follows each sentence", len(picture_list) == 3, f"{len(picture_list)} pictures")
    harness.check("each picture is a JPEG sent inside the request",
                  all(part["image_url"]["url"].startswith("data:image/jpeg;base64,/9j/") for part in picture_list), "")
    judge_text = request_list[1]["messages"][1]["content"]
    harness.check("the judge gets no picture, only the sentences and what the reader saw",
                  isinstance(judge_text, str) and "a smiling man holding a bird" in judge_text
                  and "Sentence 3: A duke bought it." in judge_text, str(judge_text)[:300])
    harness.check("a picture of another subject is a major fault whatever the judge marked, so the command exits 1",
                  exit_code == 1, f"exit {exit_code}")


def test_first_and_last_send_only_those_sentences():
    exit_code, request_list, _ = _run_command(reader_model=READER_MODEL, first=2, last=2)

    reader_part_list = request_list[0]["messages"][1]["content"]
    text = "\n".join(part.get("text", "") for part in reader_part_list)
    harness.check("only sentence 2 is sent",
                  "Sentence 2:" in text and "Sentence 1:" not in text and "Sentence 3:" not in text, text[:300])


def test_the_kept_folder_holds_every_still_request_and_answer():
    exit_code, request_list, kept_dict = _run_command(reader_model=READER_MODEL, is_kept=True)

    harness.check("the three stills, both requests' words and both answers are kept",
                  sorted(kept_dict) == ["judge-answer.json", "judge-input.md", "reader-answer.json", "reader-input.md",
                                        "sentence-01.jpg", "sentence-02.jpg", "sentence-03.jpg"], str(sorted(kept_dict)))
    harness.check("the reader's kept input names each still beside its sentence",
                  "Sentence 2: An army laid siege to it.\nPicture 2: sentence-02.jpg" in kept_dict.get("reader-input.md", ""),
                  kept_dict.get("reader-input.md", "")[:300])
    harness.check("the reader's kept answer is what it wrote",
                  json.loads(kept_dict.get("reader-answer.json") or "{}") == DESCRIPTIONS, "")


def test_the_judge_is_told_what_can_be_read_on_a_picture():
    description_list = picture_check_service.read_description_list(answer_text=json.dumps(DESCRIPTIONS))
    sentence_list = [{"number": 1, "words": "The castle was built in 1220."}]
    body = picture_check_service.build_critic_request(sentence_list=sentence_list, description_list=description_list[:1],
                                                      model=JUDGE_MODEL)

    harness.check("the words on a picture reach the judge beside what the picture shows",
                  "Picture 1: a stone castle on a hill; on it one can read: the year 1220" in body["messages"][1]["content"],
                  body["messages"][1]["content"][:300])


def test_the_judge_is_told_which_edge_cuts_off_a_head_and_can_name_that_fault_defect():
    # The defect: a photo of two men stood in a video with both heads cut off by the frame's top edge, and the check named
    # no fault: the reader was never asked how the frame cuts a picture, and the judge had no kind of fault for it.
    # The fix: the reader writes a fourth thing, how the frame cuts the picture; it reaches the judge, who has `cut_subject`.
    cut_answer = {"pictures": [[1, "two men standing in a yard", "King Juda", "both heads cut off above the eyes by the top edge"],
                               [2, "a stone castle on a hill", "", "Nothing cut."]]}
    description_list = picture_check_service.read_description_list(answer_text=json.dumps(cut_answer))
    sentence_list = [{"number": 1, "words": "Their leader answered."}, {"number": 2, "words": "The castle stood."}]
    body = picture_check_service.build_critic_request(sentence_list=sentence_list, description_list=description_list,
                                                      model=JUDGE_MODEL)

    user_text = body["messages"][1]["content"]
    harness.check("how the frame cuts a picture reaches the judge",
                  "how the frame cuts it: both heads cut off above the eyes by the top edge" in user_text, user_text[:400])
    harness.check("a picture with nothing cut says nothing of a cut",
                  "Picture 2: a stone castle on a hill\n" in user_text + "\n" and "Nothing cut" not in user_text, user_text[:400])
    kind_list = re.findall(r"^- `(\w+)`:", body["messages"][0]["content"], flags=re.MULTILINE)
    answer_shape_text = json.dumps(body.get("response_format"))
    missing_list = [kind for kind in kind_list if f'"{kind}"' not in answer_shape_text]
    harness.check("the judge's instruction names the cut-off head as a kind of fault", "cut_subject" in kind_list, str(kind_list))
    harness.check("the answer the host is held to takes every kind the instruction names", missing_list == [], str(missing_list))


def test_a_reader_that_describes_no_picture_and_a_scene_with_no_sentence_are_refused_by_name():
    try:
        picture_check_service.read_description_list(answer_text="I cannot see any picture.")
        refusal = ""
    except PictureCheckAnswerError as error:
        refusal = str(error)
    harness.check("an answer with no descriptions is refused", "what the pictures show" in refusal, refusal)
    try:
        picture_check_service.build_reader_request(sentence_list=[], picture_list=[], model=READER_MODEL)
        refusal = ""
    except PictureCheckInputError as error:
        refusal = str(error)
    harness.check("a range with no sentence is refused", "no sentence in that range" in refusal, refusal)


def test_a_scenes_pairs_count_its_seconds_from_the_videos_start_and_a_missing_scene_is_refused():
    with tempfile.TemporaryDirectory() as folder:
        run_folder, video_file = _write_run(folder=Path(folder))
        sentence_list = picture_still_service.list_scene_sentences(run_folder=run_folder,
                                                                   scene_number=2,
                                                                   first=1,
                                                                   last=0)
        picture_list = picture_still_service.list_sentence_pictures(video_file=video_file, sentence_list=sentence_list)
        try:
            picture_still_service.list_scene_sentences(run_folder=run_folder, scene_number=3, first=1, last=0)
            refusal = ""
        except PictureCheckInputError as error:
            refusal = str(error)

    end_list = [round(sentence["end"], 1) for sentence in sentence_list]
    harness.check("scene 2's sentences end at seconds 1.6, 2.2 and 3.0 of the video, after scene 1's one second",
                  end_list == [1.6, 2.2, 3.0], f"{end_list}")
    harness.check("each sentence has its own JPEG",
                  len(picture_list) == 3 and all(picture.startswith(b"\xff\xd8") for picture in picture_list),
                  f"{len(picture_list)} pictures")
    harness.check("a scene the video does not have is refused by its number",
                  refusal == "The video has 2 scenes; there is no scene 3.", refusal)


def test_with_no_picture_reader_named_nothing_is_sent_and_it_exits_2():
    exit_code, request_list, _ = _run_command(reader_model="")

    harness.check("no picture reader named exits 2 and sends nothing", exit_code == 2 and request_list == [],
                  f"exit {exit_code}, {len(request_list)} requests")
