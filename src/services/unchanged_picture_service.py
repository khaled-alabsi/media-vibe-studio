"""Find, once the voice is made and before anything is drawn, the stretches of a video in which nothing new comes on screen for too
long: the scenes' plans say when each picture, word and move starts, and the voice says how long each sentence lasts."""

from __future__ import annotations

from pathlib import Path

from models import output_contract
from utils import json_store_utils

LONGEST_UNCHANGED_SECONDS = 7.0                              # the look at the built video refuses a picture that stays "more than about 6 seconds"
# the tools that write or underline each word as it is spoken, and the photo whose person comes forward all the while
ALWAYS_CHANGING_TOOLS = ("transcript_quote", "thread_quote", "book_quote", "card_quote", "gramophone_quote", "boardgame_quote", "medal_quote", "hands_quote", "workshop_quote", "verse_quote", "wardrobe_quote", "musicbox_quote", "depth_photo")
START_ANIMATION_FIELD ="from_animation"                     # the animation at which a scene's next photo comes in


def _list_start_animations(scene_data: object) -> list[int]:
    """Give me every animation number at which a photo of the scene's data comes in."""

    if isinstance(scene_data, dict):
        own_list = [int(scene_data[START_ANIMATION_FIELD])] if scene_data.get(START_ANIMATION_FIELD) else []
        return own_list + [number for part in scene_data.values() for number in _list_start_animations(part)]
    if isinstance(scene_data, list):
        return [number for part in scene_data for number in _list_start_animations(part)]

    return []


def _list_change_seconds(scene_spec: dict,
                         animation_dict: dict[int, dict]) -> list[float]:
    """Give me the seconds of the scene at which something new comes on screen, its first moment included, in order."""

    second_list = [0.0]
    for number in _list_start_animations(scene_spec.get("web_data")):
        if number in animation_dict:
            second_list.append(animation_dict[number]["start"])
    for planned in scene_spec.get("animations") or []:
        spoken = animation_dict.get(planned["animation"])
        if spoken is None:
            continue
        for event in planned.get("events") or []:
            second_list.append(spoken["start"] + float(event.get("at") or 0.0) * (spoken["end"] - spoken["start"]))

    return sorted(second_list)


def find_unchanged_stretches(timing: dict,
                             output_root: Path) -> list[str]:
    """Give me one console line for each stretch of more than 7 seconds in which no picture, word or move starts, with the words
    spoken over it, so the plan gets one there before the drawing. A scene that has no plan yet is left out."""

    note_list = []
    for scene in timing["scenes"]:
        spec_file = output_root / output_contract.ITEMS_DIR_NAME / f"{scene['slug']}.json"
        if not spec_file.is_file():
            continue
        scene_spec = json_store_utils.read_json(spec_file)
        if scene_spec.get("template") in ALWAYS_CHANGING_TOOLS:
            continue
        animation_dict = {animation["index"]: animation for animation in scene["animations"]}
        change_list = _list_change_seconds(scene_spec=scene_spec, animation_dict=animation_dict)
        for start, end in zip(change_list, [*change_list[1:], float(scene["duration"])]):
            if end - start <= LONGEST_UNCHANGED_SECONDS:
                continue
            words = " ".join(animation["text"] for animation in scene["animations"]
                             if animation["end"] > start and animation["start"] < end).strip()
            note_list.append(f"  {scene['slug']} second {start:.1f} to {end:.1f}: nothing new on screen for {end - start:.1f} s, "
                             f"give the plan a picture or a move there ({words!r})")

    return note_list
