"""The pictures of one scene of a project's newest full video, checked against the sentences they are shown with: the
program's picture check (`steps.picture_check_service`) asked of the Studio's language host. A model that reads
pictures (`MVS_PICTURE_READER_MODEL`) says what is on screen as each sentence ends, and the critic model
(`MVS_CRITIC_MODEL`, else the language model) judges whether it belongs to that sentence. Both names come from the
environment or the git-ignored local settings, never from this code."""

from __future__ import annotations

import base64
import sys
from pathlib import Path

import full_video_service
import maker_service
import repo_paths
from studio_errors import StudioHostError, StudioRequestError

sys.path.insert(0, str(repo_paths.D2V_DIR / "src"))
from models.picture_check_errors import PictureCheckAnswerError, PictureCheckInputError  # noqa: E402  (the program's `src/` is on the path just above)
from services import picture_still_service  # noqa: E402
from steps import picture_check_service  # noqa: E402


def _fetch_answer(settings: maker_service.MakerSettings,
                  body: dict) -> str:
    """Give me the model's answer to the chat request `body`; a cut-off answer is no answer."""

    answer = maker_service._post_json(url=f"{settings.language_url}/chat/completions", body=body, api_key=settings.language_key,
                                      timeout_s=settings.timeout_s, what="language model")
    if (answer.get("choices") or [{}])[0].get("finish_reason") == "length":
        raise StudioHostError(f"The answer of {body['model']} was cut off at its length limit. Try a scene with fewer "
                              "sentences, or a model that writes more.")
    try:
        return answer["choices"][0]["message"]["content"] or ""
    except (KeyError, IndexError, TypeError) as error:    # no text in the answer: the owner asks again
        raise StudioHostError("The language model answered with no text. Try again.") from error


def _find_build(project_dir: Path) -> Path:
    """Give me the project's newest finished full video, whose run folder beside it holds each sentence's seconds."""

    video_file = full_video_service.find_video(project_folder=project_dir.name, projects_dir=project_dir.parent)
    if video_file is None or not (video_file.with_suffix("") / picture_still_service.TIMING_FILE_NAME).is_file():
        raise StudioRequestError("This project has no finished full video with its run folder. Make the full video first; "
                                 "the pictures are checked on it.")

    return video_file


def check_pictures(settings: maker_service.MakerSettings,
                   project_dir: Path,
                   scene_number: int) -> dict:
    """Give me every picture of scene `scene_number` of the project's newest full video that confuses or bores a viewer,
    each with its sentence, what the picture shows and the picture itself."""

    if not settings.language_url:
        raise StudioHostError("No language model host is set. Ask whoever runs the studio to connect one (the setting MVS_LM_URL).")
    if not settings.picture_reader_model:
        raise StudioHostError("No model that reads pictures is named. Ask whoever runs the studio to name one on the "
                              "language host (the setting MVS_PICTURE_READER_MODEL).")
    video_file = _find_build(project_dir=project_dir)
    try:
        # 1. the scene's sentences and the picture on screen as each one ends
        sentence_list = picture_still_service.list_scene_sentences(run_folder=video_file.with_suffix(""),
                                                                   scene_number=scene_number,
                                                                   first=1,
                                                                   last=0)
        picture_list = picture_still_service.list_sentence_pictures(video_file=video_file, sentence_list=sentence_list)
        reader_body = picture_check_service.build_reader_request(sentence_list=sentence_list, picture_list=picture_list,
                                                                 model=settings.picture_reader_model)
    except PictureCheckInputError as error:               # no such scene, no sentence, no picture at that second
        raise StudioRequestError(str(error)) from error
    try:
        # 2. the reader says what each picture shows
        reader_answer = _fetch_answer(settings=settings, body=reader_body)
        description_list = picture_check_service.read_description_list(answer_text=reader_answer)

        # 3. the critic judges those descriptions against the sentences
        critic_body = picture_check_service.build_critic_request(sentence_list=sentence_list, description_list=description_list,
                                                                 model=settings.critic_model or settings.language_model)
        critic_answer = _fetch_answer(settings=settings, body=critic_body)
        result = picture_check_service.read_result(answer_text=critic_answer)
    except PictureCheckAnswerError as error:              # no reading in an answer: the owner asks again
        raise StudioHostError(f"The pictures were not checked: {error}") from error

    # 4. each fault with its sentence, what its picture shows and the picture itself, so the owner judges it by eye
    words_by_number = {sentence["number"]: sentence["words"] for sentence in sentence_list}
    picture_by_number = {sentence["number"]: picture for sentence, picture in zip(sentence_list, picture_list)}
    shows_by_number = {description["number"]: description["shows"] for description in description_list}
    issue_list = []
    for issue in result["issues"]:
        number = issue.get("sentence")
        picture = picture_by_number.get(number)
        still = "data:image/jpeg;base64," + base64.b64encode(picture).decode("ascii") if picture else ""
        issue_list.append({"sentence": number, "kind": str(issue.get("kind") or "other"),
                           "severity": str(issue.get("severity") or "minor"), "detail": str(issue.get("detail") or ""),
                           "words": words_by_number.get(number, ""), "shows": shows_by_number.get(number, ""), "still": still})

    return {"video": video_file.stem, "scene": scene_number, "pictureCount": len(picture_list), "issues": issue_list}
