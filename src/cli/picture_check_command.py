"""`mvs check-pictures RUN_FOLDER --scene N`: the pictures of one scene of a built video checked against the sentences
they are shown with. RUN_FOLDER is a build's run folder (its `03_timing.json` gives each sentence and the second it
ends at); the pictures are cut from the built video beside it. A picture-reading model says what each picture shows,
then a second model judges those descriptions. The language host and the two models come from `--url`,
`--reader-model` and `--model`, else `MVS_LM_URL`, `MVS_PICTURE_READER_MODEL` and `MVS_CRITIC_MODEL`, else the host of
`playbook.local.json`; no host or model is written in the program."""

from __future__ import annotations

import argparse
import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path

import config
from models.picture_check_errors import PictureCheckAnswerError, PictureCheckInputError
from services import model_endpoint_client
from services import picture_still_service
from steps import picture_check_service

TIMEOUT_S = 1800                                          # a first call may load the model; the pairs test read 22 pictures in 60 s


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


def _fetch_answer(url: str,
                  body: dict) -> str:
    """Give me the model's answer to the chat request `body`; a cut-off answer is no answer."""

    request = urllib.request.Request(f"{url}/chat/completions", data=json.dumps(body).encode("utf-8"),
                                     headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=TIMEOUT_S, context=model_endpoint_client.build_certificate_context()) as response:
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
                         f"(second {sentence['end'] - picture_still_service.BEFORE_END_S:.2f} of the video)")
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
    reader_model = args.reader_model or os.environ.get("MVS_PICTURE_READER_MODEL", "")
    critic_model = args.model or os.environ.get("MVS_CRITIC_MODEL", "")
    if not reader_model or not critic_model:
        print("Name the model that reads the pictures (--reader-model, or the setting MVS_PICTURE_READER_MODEL) "
              "and the model that judges what it saw (--model, or the setting MVS_CRITIC_MODEL).")
        return 2
    video_file = args.video or args.run_folder.with_suffix(".mp4")
    started = time.time()
    try:
        # 1. the scene's sentences and the picture on screen as each one ends
        sentence_list = picture_still_service.list_scene_sentences(run_folder=args.run_folder,
                                                                   scene_number=args.scene,
                                                                   first=args.first,
                                                                   last=args.last)
        picture_list = picture_still_service.list_sentence_pictures(video_file=video_file, sentence_list=sentence_list)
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
