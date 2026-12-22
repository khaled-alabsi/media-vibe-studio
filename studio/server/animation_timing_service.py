"""How long each animation of a scene lasts before its voice exists, read from its words at the voice's own pace."""

from __future__ import annotations

import functools
import json
import sys

import repo_paths

WORDS_PER_SECOND = 3.1          # the median pace of 7 finished English runs' 03_timing.json (2.35 to 3.57 words a second)
ANIMATION_GAP_SECONDS = 0.63    # the mean pause between two animations in the same 7 runs
EMPTY_ANIMATION_SECONDS = 2.0   # an animation with no words yet holds this long, so its actions can still be seen
MIN_SILENT_SECONDS = 0.5        # the shortest own length a silent animation can be given (copy: src/services/studio_project_service.py)
MAX_SILENT_SECONDS = 15.0       # the longest own length a silent animation can be given


@functools.lru_cache(maxsize=None)
def _read_actions(template: str) -> dict:
    """Give me the actions of a tool's contract, or none for a name no tool has."""

    contract_path = repo_paths.TEMPLATES_DIR / f"{template}.contract.json"

    return json.loads(contract_path.read_text(encoding="utf-8"))["actions"] if template and contract_path.is_file() else {}


def _find_action_seconds(event: dict,
                         action: dict,
                         data: dict) -> float:
    """Give me how long one action of a tool needs to end, as its contract says (`silent_seconds`): its own `seconds`, `each` for each
    thing it names (all of the list `each_of` when it names none), the numbers of `sum_of` ("stations[].seconds") and `rest`; 0 when
    the contract says nothing. The page reads the same rule (`findNeededSeconds` in project_model.js)."""

    rule = action.get("silent_seconds")
    if not isinstance(rule, dict):
        return 0.0
    own_seconds = event.get("seconds", action.get("event_fields", {}).get("seconds", {}).get("default", 0))
    needed_seconds = rule.get("rest", 0) + (own_seconds if isinstance(own_seconds, (int, float)) else 0)
    if "each" in rule:
        thing_list = event.get("targets") or data.get(rule.get("each_of")) or []
        needed_seconds += rule["each"] * len(thing_list)
    if "sum_of" in rule:
        list_key, number_key = rule["sum_of"].split("[].")
        number_list = [item.get(number_key) for item in data.get(list_key) or [] if isinstance(item, dict)]
        needed_seconds += sum(number for number in number_list if isinstance(number, (int, float)))

    return float(needed_seconds)


def find_silent_seconds(animation: dict,
                        scene: dict | None = None) -> float:
    """Give me how long an animation with no words holds: its own `seconds` kept between 0.5 and 15, or, when it has none, as long as
    the actions of its `scene`'s tool need to end, 2 s at least."""

    seconds = animation.get("seconds")
    if not isinstance(seconds, bool) and isinstance(seconds, (int, float)):
        return min(MAX_SILENT_SECONDS, max(MIN_SILENT_SECONDS, float(seconds)))
    action_dict = _read_actions(template=(scene or {}).get("template") or "")
    data = (scene or {}).get("data")
    needed_list = [_find_action_seconds(event=event, action=action_dict.get(event.get("action"), {}), data=data if isinstance(data, dict) else {})
                   for event in animation.get("events") or [] if isinstance(event, dict)]

    return min(MAX_SILENT_SECONDS, max([EMPTY_ANIMATION_SECONDS, *needed_list]))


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
    or as long as its actions need, 2 s at least."""

    animation_text_list = [animation.get("words", "") for animation in scene["animations"]]
    silent_seconds_list = [find_silent_seconds(animation=animation, scene=scene) for animation in scene["animations"]]

    return estimate_scene_timing(slug=scene["id"], animation_text_list=animation_text_list,
                                 silent_seconds_list=silent_seconds_list,
                                 spoken_seconds_by_words=spoken_seconds_by_words)
