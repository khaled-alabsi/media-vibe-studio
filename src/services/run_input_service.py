"""What a run was asked to make, written once to `00_input.json` and read back by every phase and every resume."""

from __future__ import annotations

import re
from pathlib import Path

import config
from models import output_contract
from models import output_kind
from models import presenter_stage
from models.run_errors import BadTarget
from models.run_input_request import RunInputRequest
from utils import json_store_utils

MAX_DOCUMENT_WORDS = 8000                                     # above this the planner gets headings and first sentences
PARAGRAPH_BREAK = re.compile(r"\n\s*\n")                      # a blank line separates two paragraphs
SUPPORTED_LANGUAGES = ("en", "de", "tr", "ar")                # requirement 2.5: English first, others where a voice exists
LEAD_IN_KEY = "leadInSeconds"                                 # the silence before the first word a studio project's style sets
CAPTION_BOX_KEY = "hasCaptionBox"                             # whether the burnt words stand in a dark box; a run with none of it has the box


def _split_paragraphs(text: str) -> list[dict]:
    blocks = [" ".join(block.split()) for block in PARAGRAPH_BREAK.split(text) if block.strip()]

    return [{"id": f"p{index:03d}", "text": block} for index, block in enumerate(blocks, start=1)]


def _shorten_document(paragraphs: list[dict]) -> list[dict]:
    """A long document cut to what a planner can hold: headings whole, every other paragraph's first sentence."""

    digest = []
    for paragraph in paragraphs:
        text = paragraph["text"]
        if not text.startswith("#"):
            text = re.split(r"(?<=[.!?])\s", text, maxsplit=1)[0]
        digest.append({"id": paragraph["id"], "text": text})

    return digest


def write_run_input(output_root: Path,
                    request: RunInputRequest) -> dict:
    """Give me the run's input, written to `00_input.json`: a topic, or a document cut into numbered paragraphs."""

    topic, document, language = request.topic, request.document, request.language
    duration_s, output_file = request.duration_s, request.output_file
    if (topic is None) == (document is None):
        raise BadTarget("give exactly one of --topic, --document or --request")
    if language not in SUPPORTED_LANGUAGES:
        raise BadTarget(f"--language {language!r} is not supported; use one of {', '.join(SUPPORTED_LANGUAGES)}")
    paragraphs: list[dict] = []
    is_digest = False
    if document is not None:
        if not document.is_file():
            raise BadTarget(f"{document} is not a file")
        paragraphs = _split_paragraphs(document.read_text(encoding="utf-8"))
        if not paragraphs:
            raise BadTarget(f"{document} holds no text")
        if sum(len(paragraph["text"].split()) for paragraph in paragraphs) > MAX_DOCUMENT_WORDS:
            paragraphs, is_digest = _shorten_document(paragraphs), True
    run_input = {"schemaVersion": 1, "topic": topic or "", "document": str(document) if document else "",
                 "paragraphs": paragraphs, "isDigest": is_digest, "durationSeconds": duration_s,
                 "isDurationHard": request.is_duration_hard,
                 "language": language, "outputKind": request.output_kind, "hasCaptions": request.has_captions,
                 "outputFile": str(output_file), "request": request.owner_request,
                 "videoFormat": request.video_format, "presenter": request.presenter,
                 "isPresenterGiven": request.is_presenter_given, "presenterStage": request.presenter_stage,
                 "personality": request.personality, "longestSeconds": request.longest_s,
                 "shortestSeconds": request.shortest_s}
    json_store_utils.write_json(output_root / output_contract.INPUT_FILE, run_input)

    return run_input


def find_lead_in_seconds(run_input: dict) -> float:
    """Give me the silence before the run's first word: the one its studio project's style set, else the program's
    `narration.lead_in_s`."""

    if LEAD_IN_KEY in run_input:
        return float(run_input[LEAD_IN_KEY])

    return config.settings.narration.lead_in_s


def read_run_input(output_root: Path) -> dict:
    """Give me the input this run folder was started with; a folder with none was never started."""

    path = output_root / output_contract.INPUT_FILE
    if not path.is_file():
        raise BadTarget(f"{path} is missing: start the run with --topic, --document or --request")
    run_input = json_store_utils.read_json(path)
    # a folder started before runs had kinds made a narrated video, and named its file `outputVideo`
    run_input.setdefault("outputKind", output_kind.VIDEO)
    run_input.setdefault("hasCaptions", True)
    run_input.setdefault("outputFile", run_input.get("outputVideo", ""))
    # the finished file is always beside its own run folder, by the folder's name; only its ending is read from the
    # record: a run folder copied for a redo kept the first run's path, and its assembly overwrote the first video
    suffix = Path(run_input["outputFile"]).suffix or ".mp4"
    run_input["outputFile"] = str(output_root.parent / f"{output_root.name}{suffix}")
    # a folder started before request folders existed was started from a topic or a document
    run_input.setdefault("request", None)
    # a folder started before presenters existed has none
    run_input.setdefault("presenter", "")
    # a folder started before the face was chosen by a worker kept the face it was started with
    run_input.setdefault("isPresenterGiven", True)
    # a folder started before runs kept their settings profile names none: it reads the settings files alone
    run_input.setdefault("profile", "")
    # a folder started before the draft version existed made the animated presenter
    run_input.setdefault("presenterStage", presenter_stage.FINAL)
    # a folder not made by `build` has workers: its video is judged by the final critic, and its one presenter shows in
    # every scene the planner's template allows
    run_input.setdefault("isWorkerFree", False)
    # a folder not made by `build --talking` leaves her out of the video, with a line saying so, when her clip cannot be made
    run_input.setdefault("isPresenterRequired", False)
    run_input.setdefault("studioAvatars", {})
    # a folder not made from a studio project is planned by workers, and every check of their plan applies to it
    run_input.setdefault("isStudioProject", False)
    # a folder started before voice personalities spoke every mood with the default table
    run_input.setdefault("personality", "")

    return run_input


def write_presenter_stage(output_root: Path,
                          stage: str) -> dict:
    """Give a run folder the version of its presenter `--presenter-final` names (`draft` or `final`), and give me its
    input with it: the next assembly lays her still portrait or her talking clips."""

    run_input = read_run_input(output_root)
    run_input["presenterStage"] = stage
    json_store_utils.write_json(output_root / output_contract.INPUT_FILE, run_input)

    return run_input


def write_profile(output_root: Path,
                  profile_name: str) -> dict:
    """Give a run folder the settings profile (`--profile NAME`) its line named, and give me its input with it: a later
    `--resume`, `--item` or `--phase` line on the folder that names no profile runs with this one."""

    run_input = read_run_input(output_root)
    run_input["profile"] = profile_name
    json_store_utils.write_json(output_root / output_contract.INPUT_FILE, run_input)

    return run_input


def write_video_format(output_root: Path,
                       format_name: str) -> dict:
    """Give a run folder whose pictures are not planned yet the shape `--format` names on a resume, and give me its
    input with it."""

    run_input = read_run_input(output_root)
    run_input["videoFormat"] = format_name
    json_store_utils.write_json(output_root / output_contract.INPUT_FILE, run_input)

    return run_input


def write_presenter(output_root: Path,
                    presenter: str) -> dict:
    """Give a run folder the presenter `--presenter` names on a resume, and give me its input with it: the scenes only
    keep clear of her corner, the same for every face, so a finished run gains or changes a presenter without its
    scenes being made again, and the face named here wins over the planner's choice."""

    run_input = read_run_input(output_root)
    run_input["presenter"] = presenter
    run_input["isPresenterGiven"] = True
    json_store_utils.write_json(output_root / output_contract.INPUT_FILE, run_input)

    return run_input


def write_owner_request(output_root: Path,
                        owner_request: dict) -> dict:
    """Give a run folder the request folder's sections and pictures as they stand now (`folder`, `sections`,
    `resources`), and give me its input with them: a project made step by step reads `request.md` again before each
    step, so what the owner changed there reaches the next worker."""

    run_input = read_run_input(output_root)
    run_input["request"] = owner_request
    json_store_utils.write_json(output_root / output_contract.INPUT_FILE, run_input)

    return run_input


def write_studio_build(output_root: Path,
                       avatar_look_dict: dict[str, dict],
                       profile_name: str,
                       voice: str,
                       is_presenter_required: bool = False,
                       personality: str = "",
                       is_subtitle_burnt: bool = False,
                       lead_in_s: float | None = None,
                       has_caption_box: bool = True) -> dict:
    """Give a run folder made by `build` from a studio project what that project chose and no worker could: each
    scene's avatar look by the scene's id, that the folder has no worker (so no final critic judges its cuts), the
    settings profile it runs with, the narrator's Kokoro voice the project chose ("" for the face's or the language's),
    the voice personality whose settings speak every mood ("" for the default table), whether a face that cannot be
    made stops the video, whether a wide video burns its subtitles into the picture, the silence before its first
    word that its style sets (None for the program's), and whether the burnt words stand in a dark box; give me its input
    with them."""

    run_input = read_run_input(output_root)
    run_input["burnSubtitles"] = is_subtitle_burnt
    run_input[CAPTION_BOX_KEY] = has_caption_box
    run_input.pop(LEAD_IN_KEY, None)                          # a build again with no style's silence never keeps an earlier one
    if lead_in_s is not None:
        run_input[LEAD_IN_KEY] = lead_in_s
    run_input["studioVoice"] = voice
    run_input["personality"] = personality
    run_input["isPresenterRequired"] = is_presenter_required
    run_input["isWorkerFree"] = True
    run_input["studioAvatars"] = avatar_look_dict
    run_input["profile"] = profile_name
    json_store_utils.write_json(output_root / output_contract.INPUT_FILE, run_input)

    return run_input


def write_studio_follow(output_root: Path,
                        avatar_look_dict: dict[str, dict],
                        video_format_name: str) -> dict:
    """Give a run folder that follows a studio project (`run --request` on a folder with `studio-project.json`) what
    that project chose: each scene's avatar look by the scene's id, the project's shape, and the presenter being the
    first scene's face that shows one; and that the plan is the owner's, so the checks that make a worker's plan have
    an introduction, a summary and a longer introduction do not apply. The folder keeps its workers (the scene
    reviewer and the final critic still judge the video). Give me its input with them."""

    run_input = read_run_input(output_root)
    face_list = [look["face"] for look in avatar_look_dict.values() if look.get("face")]
    run_input["isStudioProject"] = True
    run_input["studioAvatars"] = avatar_look_dict
    run_input["videoFormat"] = video_format_name
    run_input["presenter"] = face_list[0] if face_list else ""
    run_input["isPresenterGiven"] = True
    json_store_utils.write_json(output_root / output_contract.INPUT_FILE, run_input)

    return run_input
