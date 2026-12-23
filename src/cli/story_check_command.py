"""`mvs check-story FILE`: a video's words read as its viewer hears them, by the story critic. FILE is a script
(`scenes[].lines[].words`) or a Studio project (`scenes[].animations[].words`). The language host and the model come
from `--url` and `--model`, else `MVS_LM_URL` and `MVS_CRITIC_MODEL`, else the host of `playbook.local.json`; no host or
model is written in the program."""

from __future__ import annotations

import argparse
import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path

import config
from models.story_check_errors import StoryCheckAnswerError, StoryCheckInputError
from services import model_endpoint_client
from steps import story_check_service

PROJECT_FILE = "project.json"                             # a Studio project's file: the reading is kept beside it for the build
TIMEOUT_S = 1800                                         # a first call may load the model; the Gemma test read 114 sentences in 62 s


def add_story_check_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("file", type=Path, help="a script (.json with scenes and lines) or a Studio project (.json)")
    parser.add_argument("--url", default="", help="the language host, an OpenAI-compatible address ending in /v1")
    parser.add_argument("--model", default="", help="the model on that host that reads the words")
    parser.add_argument("--json", action="store_true", help="print the whole reading as JSON")


def _read_scene_list(file: Path) -> list[dict]:
    """Give me the file's scenes as {"title", "words": [...]}, from a script's lines or a project's animations."""

    data = json.loads(file.read_text(encoding="utf-8-sig"))
    wrapped_project = data.get("project")
    if isinstance(wrapped_project, dict) and "scenes" in wrapped_project:   # the Studio's API wraps a project in {"project": ...};
        data = wrapped_project                                              # a script's "project" holds settings only
    scene_list = []
    for scene in data.get("scenes") or []:
        entry_list = scene.get("lines") if "lines" in scene else scene.get("animations")
        scene_list.append({"title": scene.get("title") or scene.get("id") or "",
                           "words": [str(entry.get("words") or "") for entry in entry_list or []]})

    return scene_list


def _fetch_answer(url: str,
                  body: dict) -> dict:
    """Give me the language host's whole answer to the chat request `body`."""

    request = urllib.request.Request(f"{url}/chat/completions", data=json.dumps(body).encode("utf-8"),
                                     headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=TIMEOUT_S, context=model_endpoint_client.build_certificate_context()) as response:
        answer = json.loads(response.read())

    return answer


def _print_reading(result: dict,
                   seconds: float) -> None:
    print(f"{result['thrownFacts']} sentences have nothing before them that leads to them; "
          f"{len(result['issues'])} faults in all; read in {seconds} s.")
    for issue in result["issues"]:
        place = f"scene {issue.get('scene')}" + (f", sentence {issue.get('animation')}" if issue.get("animation") else "")
        print(f"- {place}: {issue.get('kind')} ({issue.get('severity')}). {issue.get('detail') or ''}")
        if issue.get("fix"):
            print(f"  fix: {issue['fix']}")
    print(f"A viewer: {result['viewer']}")


def cmd_check_story(args: argparse.Namespace) -> int:
    """Print where a viewer loses the thread or stops watching; exit 0 with no major fault, 1 with one, 2 when it cannot read."""

    url = (args.url or os.environ.get("MVS_LM_URL") or config.settings.lmstudio_base_url).rstrip("/")
    model = args.model or os.environ.get("MVS_CRITIC_MODEL", "")
    if not model:
        print("Name the model that reads the words: --model, or the setting MVS_CRITIC_MODEL.")
        return 2
    try:
        scene_list = _read_scene_list(file=args.file)
        body = story_check_service.build_request_body(scene_list=scene_list, model=model)
    except StoryCheckInputError as error:
        print(error)
        return 2
    started = time.time()
    try:
        answer = _fetch_answer(url=url, body=body)
        if answer["choices"][0].get("finish_reason") == "length":
            print(f"The model's reading was cut off at its length limit of {body['max_tokens']} tokens; nothing was read.")
            return 2
        result = story_check_service.read_result(answer_text=answer["choices"][0]["message"]["content"] or "",
                                                 scene_list=scene_list)
    except (urllib.error.URLError, TimeoutError) as error:   # the host is down or too slow: say so, read nothing
        print(f"No language host answered at {url}: {error}")
        return 2
    except (KeyError, IndexError, StoryCheckAnswerError) as error:
        print(f"The model gave no reading of the words: {error}")
        return 2
    if args.file.name == PROJECT_FILE:                     # a Studio project: its build reads which words were read
        story_check_service.write_record(project_dir=args.file.resolve().parent, result=result, scene_list=scene_list)
    if args.json:
        print(json.dumps(result, indent=1, ensure_ascii=False))
    else:
        _print_reading(result=result, seconds=round(time.time() - started, 1))

    return 1 if any(issue.get("severity") == "major" for issue in result["issues"]) else 0
