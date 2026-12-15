"""`mvs check-pictures RUN_FOLDER --scene N`: the pictures of one scene of a built video checked against the sentences
they are shown with. RUN_FOLDER is a build's run folder (its `03_timing.json` gives each sentence and the second it
ends at); the pictures are cut from the built video beside it. A picture-reading model says what each picture shows,
then a second model judges those descriptions. The language host and the two models come from `--url`,
`--reader-model` and `--model`, else `MVS_LM_URL`, `MVS_PICTURE_MODEL` and `MVS_CRITIC_MODEL`, else the host of
`playbook.local.json`; no host or model is written in the program."""

from __future__ import annotations

import argparse
import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path

import cv2

import config
from models.picture_check_errors import PictureCheckAnswerError, PictureCheckInputError
from services import picture_check_service

TIMEOUT_S = 1800                                          # a first call may load the model; the pairs test read 22 pictures in 60 s
STILL_WIDTH = 960                                         # the pairs test: a still of this width costs the reader about 580 tokens
BEFORE_END_S = 0.3                                        # a still is cut this long before its sentence ends, so the next picture is not yet coming in
JPEG_QUALITY = 85                                         # the JPEG quality of a still, of 100; chosen, not measured against the reader's reading


def add_picture_check_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("run_folder", type=Path, help="a build's run folder, the one that holds 03_timing.json")
    parser.add_argument("--scene", type=int, required=True, help="the scene's number, from 1")
    parser.add_argument("--video", type=Path, default=None,
                        help="the built video the pictures are cut from; without it, the .mp4 named like the run folder beside it")
    parser.add_argument("--first", type=int, default=1, help="the first sentence of the scene to check")
    parser.add_argument("--last", type=int, default=0, help="the last sentence to check; 0 checks up to the scene's end")
    parser.add_argument("--url", default="", help="the language host, an OpenAI-compatible address ending in /v1")
    parser.add_argument("--reader-model", default="", help="the model on that host that reads the pictures")
    parser.add_argument("--model", default="", help="the model on that host that judges what the reader saw")
    parser.add_argument("--keep", type=Path, default=None,
                        help="a folder that keeps every picture sent, both requests' words and both answers")
    parser.add_argument("--json", action="store_true", help="print the whole judgement as JSON")


def _read_sentence_list(run_folder: Path,
                        scene_number: int,
                        first: int,
                        last: int) -> list[dict]:
    """Give me the scene's sentences from `first` to `last`, each with its number, its words and the second of the video it ends at."""

    timing = json.loads((run_folder / "03_timing.json").read_text(encoding="utf-8"))
    scene_list = timing["scenes"]
    if not 1 <= scene_number <= len(scene_list):
        raise PictureCheckInputError(f"The video has {len(scene_list)} scenes; there is no scene {scene_number}.")
    scene_start = sum(scene["duration"] for scene in scene_list[:scene_number - 1])
    sentence_list = []
    for animation in scene_list[scene_number - 1]["animations"]:
        if first <= animation["index"] <= (last or animation["index"]):
            sentence_list.append({"number": animation["index"], "words": animation["text"],
                                  "end": scene_start + animation["end"]})

    return sentence_list


def _read_still(capture: cv2.VideoCapture,
                second: float) -> bytes:
    """Give me the video's frame at `second` as a JPEG `STILL_WIDTH` pixels wide, or as wide as the video when it is narrower."""

    capture.set(cv2.CAP_PROP_POS_MSEC, max(0.0, second) * 1000)
    is_read, frame = capture.read()
    if not is_read:
        raise PictureCheckInputError(f"The video has no picture at second {second:.1f}.")
    height, width = frame.shape[:2]
    if width > STILL_WIDTH:
        frame = cv2.resize(frame, (STILL_WIDTH, round(height * STILL_WIDTH / width)), interpolation=cv2.INTER_AREA)
    is_encoded, encoded = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, JPEG_QUALITY])
    if not is_encoded:
        raise PictureCheckInputError(f"The picture at second {second:.1f} cannot be written as a JPEG.")

    return encoded.tobytes()


def _read_picture_list(video_file: Path,
                       sentence_list: list[dict]) -> list[bytes]:
    """Give me, for each sentence, the picture on screen just before it ends."""

    capture = cv2.VideoCapture(str(video_file))
    if not capture.isOpened():
        raise PictureCheckInputError(f"The video {video_file} cannot be opened.")
    try:
        picture_list = [_read_still(capture=capture, second=sentence["end"] - BEFORE_END_S) for sentence in sentence_list]
    finally:
        capture.release()

    return picture_list


def _fetch_answer(url: str,
                  body: dict) -> str:
    """Give me the model's answer to the chat request `body`; a cut-off answer is no answer."""

    request = urllib.request.Request(f"{url}/chat/completions", data=json.dumps(body).encode("utf-8"),
                                     headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=TIMEOUT_S) as response:
        answer = json.loads(response.read())
    if answer["choices"][0].get("finish_reason") == "length":
        raise PictureCheckAnswerError(f"The answer of {body['model']} was cut off at its length limit of "
                                      f"{body['max_tokens']} tokens. Check fewer sentences at once with --first and --last.")

    return answer["choices"][0]["message"]["content"] or ""


def _keep_reader_input(keep_folder: Path,
                       sentence_list: list[dict],
                       picture_list: list[bytes]) -> None:
    """Keep each picture sent and a text that names it beside its sentence."""

    keep_folder.mkdir(parents=True, exist_ok=True)
    line_list = []
    for sentence, picture in zip(sentence_list, picture_list, strict=True):
        still_name = f"sentence-{sentence['number']:02d}.jpg"
        (keep_folder / still_name).write_bytes(picture)
        line_list.append(f"Sentence {sentence['number']}: {sentence['words']}\nPicture {sentence['number']}: {still_name} "
                         f"(second {sentence['end'] - BEFORE_END_S:.2f} of the video)")
    (keep_folder / "reader-input.md").write_text("\n".join(line_list), encoding="utf-8")


def _print_judgement(result: dict,
                     description_list: list[dict],
                     seconds: float) -> None:
    fault_count = sum(1 for row in result["rows"] if row["decision"] == "fault")
    print(f"{len(description_list)} pictures read; {fault_count} do not fit their sentence; "
          f"{len(result['issues'])} faults in all; checked in {seconds} s.")
    shows_dict = {description["number"]: description["shows"] for description in description_list}
    for issue in result["issues"]:
        print(f"- sentence {issue.get('sentence')}: {issue.get('kind')} ({issue.get('severity')}). {issue.get('detail') or ''}")
        print(f"  the picture: {shows_dict.get(issue.get('sentence'), 'not described')}")


def cmd_check_pictures(args: argparse.Namespace) -> int:
    """Print which pictures of the scene confuse or bore a viewer; exit 0 with no major fault, 1 with one, 2 when it cannot check."""

    url = (args.url or os.environ.get("MVS_LM_URL") or config.settings.lmstudio_base_url).rstrip("/")
    reader_model = args.reader_model or os.environ.get("MVS_PICTURE_MODEL", "")
    critic_model = args.model or os.environ.get("MVS_CRITIC_MODEL", "")
    if not reader_model or not critic_model:
        print("Name the model that reads the pictures (--reader-model, or the setting MVS_PICTURE_MODEL) "
              "and the model that judges what it saw (--model, or the setting MVS_CRITIC_MODEL).")
        return 2
    video_file = args.video or args.run_folder.with_suffix(".mp4")
    started = time.time()
    try:
        # 1. the scene's sentences and the picture on screen as each one ends
        sentence_list = _read_sentence_list(run_folder=args.run_folder, scene_number=args.scene, first=args.first,
                                            last=args.last)
        picture_list = _read_picture_list(video_file=video_file, sentence_list=sentence_list)
        reader_body = picture_check_service.build_reader_request(sentence_list=sentence_list, picture_list=picture_list,
                                                                 model=reader_model)
        if args.keep:
            _keep_reader_input(keep_folder=args.keep, sentence_list=sentence_list, picture_list=picture_list)

        # 2. the reader says what each picture shows
        reader_answer = _fetch_answer(url=url, body=reader_body)
        if args.keep:
            (args.keep / "reader-answer.json").write_text(reader_answer, encoding="utf-8")
        description_list = picture_check_service.read_description_list(answer_text=reader_answer)

        # 3. the critic judges those descriptions against the sentences
        critic_body = picture_check_service.build_critic_request(sentence_list=sentence_list,
                                                                 description_list=description_list, model=critic_model)
        if args.keep:
            (args.keep / "judge-input.md").write_text(critic_body["messages"][1]["content"], encoding="utf-8")
        critic_answer = _fetch_answer(url=url, body=critic_body)
        if args.keep:
            (args.keep / "judge-answer.json").write_text(critic_answer, encoding="utf-8")
        result = picture_check_service.read_result(answer_text=critic_answer)
    except (urllib.error.URLError, TimeoutError) as error:   # the host is down or too slow: say so, check nothing
        print(f"No language host answered at {url}: {error}")
        return 2
    except PictureCheckInputError as error:               # no such scene, no sentence, no picture at that second
        print(error)
        return 2
    except FileNotFoundError as error:                    # the run folder has no timing file
        print(f"The run folder holds no 03_timing.json, so its sentences cannot be read: {error}")
        return 2
    except (KeyError, IndexError, PictureCheckAnswerError) as error:
        print(f"The pictures were not checked: {error}")
        return 2
    result["pictures"] = description_list
    if args.json:
        print(json.dumps(result, indent=1, ensure_ascii=False))
    else:
        _print_judgement(result=result, description_list=description_list, seconds=round(time.time() - started, 1))

    return 1 if any(issue.get("severity") == "major" for issue in result["issues"]) else 0
