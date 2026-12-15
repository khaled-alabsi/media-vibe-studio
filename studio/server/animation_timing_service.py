"""How long each animation of a scene lasts before its voice exists, read from its words at the voice's own pace."""

from __future__ import annotations

import sys

import repo_paths

WORDS_PER_SECOND = 3.1          # the median pace of 7 finished English runs' 03_timing.json (2.35 to 3.57 words a second)
ANIMATION_GAP_SECONDS = 0.63    # the mean pause between two animations in the same 7 runs
EMPTY_ANIMATION_SECONDS = 2.0   # an animation with no words yet holds this long, so its actions can still be seen
MIN_SILENT_SECONDS = 0.5        # the shortest own length a silent animation can be given (copy: src/services/studio_project_service.py)
MAX_SILENT_SECONDS = 15.0       # the longest own length a silent animation can be given


def find_silent_seconds(animation: dict) -> float:
    """Give me how long an animation with no words holds: its own `seconds` kept between 0.5 and 15, or 2 s when it has none."""

    seconds = animation.get("seconds")
    if isinstance(seconds, bool) or not isinstance(seconds, (int, float)):
        return EMPTY_ANIMATION_SECONDS

    return min(MAX_SILENT_SECONDS, max(MIN_SILENT_SECONDS, float(seconds)))


def count_words(text: str) -> int:
    """Give me the number of words in an animation's text that are heard: a mood tag (`[excited]`) is not spoken, so it is not
    counted."""

    sys.path.insert(0, str(repo_paths.D2V_DIR / "src"))
    from utils import mood_tag_utils                          # the program's own reading of a mood tag

    return len(mood_tag_utils.strip_mood_tags(text=text).split())


def estimate_scene_timing(slug: str,
                          animation_text_list: list[str],
                          silent_seconds_list: list[float] | None = None,
                          spoken_seconds_by_words: dict[str, float] | None = None) -> dict:
    """Give me a scene's animations with their start and end seconds, at the pace the voice speaks, and the scene's
    length. `silent_seconds_list` holds, for each animation, how long it lasts when it has no words (2 s when the list is
    left out); `spoken_seconds_by_words` holds the seconds a voice already spoke some words in, which win over the pace."""

    known_seconds = spoken_seconds_by_words or {}
    animation_list = []
    animation_start = 0.0
    for index, animation_text in enumerate(animation_text_list, start=1):
        word_count = count_words(text=animation_text)
        silent_seconds = silent_seconds_list[index - 1] if silent_seconds_list else EMPTY_ANIMATION_SECONDS
        spoken_seconds = word_count / WORDS_PER_SECOND if word_count else silent_seconds
        if word_count and animation_text.strip() in known_seconds:
            spoken_seconds = known_seconds[animation_text.strip()]
        animation_end = round(animation_start + spoken_seconds, 3)
        animation_list.append({"index": index, "start": round(animation_start, 3), "end": animation_end, "words": word_count})
        animation_start = animation_end + ANIMATION_GAP_SECONDS
    scene_seconds = round(animation_start, 3) if animation_list else EMPTY_ANIMATION_SECONDS

    return {"slug": slug, "duration": scene_seconds, "animations": animation_list}


def estimate_timing_for_scene(scene: dict,
                              spoken_seconds_by_words: dict[str, float] | None = None) -> dict:
    """Give me a scene's animations with their start and end seconds from their words at the voice's pace, or from the
    seconds a voice already spoke them in (`spoken_seconds_by_words`); an animation with no words lasts its own `seconds`,
    or 2 s."""

    animation_text_list = [animation.get("words", "") for animation in scene["animations"]]
    silent_seconds_list = [find_silent_seconds(animation=animation) for animation in scene["animations"]]

    return estimate_scene_timing(slug=scene["id"], animation_text_list=animation_text_list,
                                 silent_seconds_list=silent_seconds_list,
                                 spoken_seconds_by_words=spoken_seconds_by_words)
