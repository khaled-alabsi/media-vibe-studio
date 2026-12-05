"""How long each animation of a scene lasts before its voice exists, read from its words at the voice's own pace."""

from __future__ import annotations

import sys

import repo_paths

WORDS_PER_SECOND = 3.1          # the median pace of 7 finished English runs' 03_timing.json (2.35 to 3.57 words a second)
ANIMATION_GAP_SECONDS = 0.63    # the mean pause between two animations in the same 7 runs
EMPTY_ANIMATION_SECONDS = 2.0   # an animation with no words yet holds this long, so its actions can still be seen


def count_words(text: str) -> int:
    """Give me the number of words in an animation's text that are heard: a mood tag (`[excited]`) is not spoken, so it is not
    counted."""

    sys.path.insert(0, str(repo_paths.D2V_DIR / "src"))
    from utils import mood_tag_utils                          # the program's own reading of a mood tag

    return len(mood_tag_utils.strip_mood_tags(text=text).split())


def estimate_scene_timing(slug: str,
                          animation_text_list: list[str]) -> dict:
    """Give me a scene's animations with their start and end seconds, at the pace the voice speaks, and the scene's
    length."""

    animation_list = []
    animation_start = 0.0
    for index, animation_text in enumerate(animation_text_list, start=1):
        word_count = count_words(text=animation_text)
        spoken_seconds = word_count / WORDS_PER_SECOND if word_count else EMPTY_ANIMATION_SECONDS
        animation_end = round(animation_start + spoken_seconds, 3)
        animation_list.append({"index": index, "start": round(animation_start, 3), "end": animation_end, "words": word_count})
        animation_start = animation_end + ANIMATION_GAP_SECONDS
    scene_seconds = round(animation_start, 3) if animation_list else EMPTY_ANIMATION_SECONDS

    return {"slug": slug, "duration": scene_seconds, "animations": animation_list}
