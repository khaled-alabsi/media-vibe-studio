"""A Studio project's words read as its viewer hears them: the program's story check (`services.story_check_service`)
asked of the Studio's language host. The model is `MVS_CRITIC_MODEL` when it is set, else the language model; both
come from the environment or the git-ignored local settings, never from this code."""

from __future__ import annotations

import sys
from pathlib import Path

import maker_service
import repo_paths
from studio_errors import StudioHostError, StudioRequestError

sys.path.insert(0, str(repo_paths.D2V_DIR / "src"))
from models.story_check_errors import StoryCheckAnswerError, StoryCheckInputError  # noqa: E402  (the program's `src/` is on the path just above)
from services import story_check_service  # noqa: E402


def check_story(settings: maker_service.MakerSettings,
                project: dict,
                project_dir: Path) -> dict:
    """Give me where a viewer of the project's words loses the thread or stops watching, sentence by sentence and as a
    whole, and keep beside the project which words were read, for the build that refuses words not read."""

    if not settings.language_url:
        raise StudioHostError("No language model host is set. Ask whoever runs the studio to connect one (the setting MVS_LM_URL).")
    scene_list = story_check_service.list_project_scenes(project)
    try:
        body = story_check_service.build_request_body(scene_list=scene_list,
                                                      model=settings.critic_model or settings.language_model)
    except StoryCheckInputError as error:                # nothing to read: the owner writes words first
        raise StudioRequestError(str(error)) from error
    answer = maker_service._post_json(url=f"{settings.language_url}/chat/completions", body=body, api_key=settings.language_key,
                                      timeout_s=settings.timeout_s, what="language model")
    if (answer.get("choices") or [{}])[0].get("finish_reason") == "length":
        raise StudioHostError("The language model's reading was cut off at its length limit. Try a model that writes "
                              "faster, or fewer scenes at once.")
    try:
        answer_text = answer["choices"][0]["message"]["content"] or ""
        result = story_check_service.read_result(answer_text=answer_text, scene_list=scene_list)
    except (KeyError, IndexError, TypeError, StoryCheckAnswerError) as error:   # no reading in the answer: the owner asks again
        raise StudioHostError("The language model did not answer with its reading of the words. Try again.") from error
    story_check_service.write_record(project_dir=project_dir, result=result, scene_list=scene_list)

    return result
