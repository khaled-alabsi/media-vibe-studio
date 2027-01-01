"""Find, once the voice is made and before anything is drawn, the stretches of a video in which nothing new comes on screen for too
long: the scenes' plans say when each picture, word and move starts, and the voice says how long each sentence lasts."""

from __future__ import annotations

import re
from pathlib import Path

from models import output_contract
from utils import json_store_utils

LONGEST_UNCHANGED_SECONDS = 7.0                              # the look at the built video refuses a picture that stays "more than about 6 seconds"
# the tools that write or underline each word as it is spoken, and the photo whose person comes forward all the while
ALWAYS_CHANGING_TOOLS = ("transcript_quote", "thread_quote", "book_quote", "card_quote", "gramophone_quote", "boardgame_quote", "medal_quote", "hands_quote", "workshop_quote", "verse_quote", "wardrobe_quote", "musicbox_quote", "depth_photo")
START_ANIMATION_FIELD ="from_animation"                     # the animation at which a scene's next photo comes in
LONGEST_SAME_PICTURE_SECONDS = 10.0                          # constitution rule 18: words laid over a picture do not change the picture
SHOTS_TOOL = "footage_mix"                                   # its picture changes only at a `show`
CARD_TOOL = "text_card"                                      # a face on a quote card stays for the whole scene
CAPTION_ACTIONS = ("text", "caption")                        # the events that lay words on a picture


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


def _list_picture_stretches(scene_spec: dict,
                            animation_dict: dict[int, dict],
                            duration: float) -> list[tuple[float, float]]:
    """Give me the start and end of each stretch of the scene in which one and the same picture fills the screen, whatever words
    come in over it. Empty for a tool whose picture the plan alone does not tell."""

    web_data = scene_spec.get("web_data") or {}
    if scene_spec.get("template") == CARD_TOOL:
        return [(0.0, duration)] if web_data.get("face") else []
    if scene_spec.get("template") != SHOTS_TOOL:
        return []

    kind_dict = {item["id"]: item.get("kind") for item in web_data.get("footage") or []}
    shown_list = []
    for planned in scene_spec.get("animations") or []:
        spoken = animation_dict.get(planned["animation"])
        if spoken is None:
            continue
        for event in planned.get("events") or []:
            if event.get("action") == "show" and event.get("targets"):
                second = spoken["start"] + float(event.get("at") or 0.0) * (spoken["end"] - spoken["start"])
                shown_list.append((second, kind_dict.get(event["targets"][0])))
    shown_list.sort()
    end_list = [second for second, _ in shown_list[1:]] + [duration]

    return [(start, end) for (start, kind), end in zip(shown_list, end_list) if kind == "photo"]


def _list_repeating_captions(scene_spec: dict,
                             animation_dict: dict[int, dict]) -> list[str]:
    """Give me each caption or label that only says again words of the sentence it comes in with. A name or a place alone
    ("Marie Goetze", "Berlin") may repeat: only a phrase with a word written small counts."""

    web_data = scene_spec.get("web_data") or {}
    label_dict = {item["id"]: item.get("text") for item in web_data.get("texts") or []}
    label_dict.update({item["id"]: item.get("caption") for item in web_data.get("photos") or [] if item.get("caption")})
    repeated_list = []
    for planned in scene_spec.get("animations") or []:
        spoken = animation_dict.get(planned["animation"])
        if spoken is None:
            continue
        spoken_set = set(re.findall(r"\w+", spoken["text"].lower()))
        for event in planned.get("events") or []:
            if event.get("action") not in CAPTION_ACTIONS:
                continue
            for label in [label_dict.get(target) for target in event.get("targets") or []]:
                word_list = re.findall(r"\w+", label or "")
                if (len(word_list) > 1 and any(word.islower() for word in word_list)
                        and all(word.lower() in spoken_set for word in word_list)):
                    repeated_list.append(label)

    return repeated_list


def list_scene_stretches(scene_spec: dict,
                         scene: dict) -> list[str]:
    """Give me one console line for each stretch of one scene in which nothing new comes on screen for too long. `scene` holds the
    scene's `slug`, `duration` and `animations`, each with its `index`, `start`, `end` and `text`."""

    if scene_spec.get("template") in ALWAYS_CHANGING_TOOLS:
        return []

    note_list = []
    animation_dict = {animation["index"]: animation for animation in scene["animations"]}
    change_list = _list_change_seconds(scene_spec=scene_spec, animation_dict=animation_dict)
    for start, end in zip(change_list, [*change_list[1:], float(scene["duration"])]):
        if end - start <= LONGEST_UNCHANGED_SECONDS:
            continue
        words = " ".join(animation["text"] for animation in scene["animations"]
                         if animation["end"] > start and animation["start"] < end).strip()
        note_list.append(f"  {scene['slug']} second {start:.1f} to {end:.1f}: nothing new on screen for {end - start:.1f} s, "
                         f"give the plan a picture or a move there ({words!r})")
    for start, end in _list_picture_stretches(scene_spec=scene_spec, animation_dict=animation_dict, duration=float(scene["duration"])):
        if end - start > LONGEST_SAME_PICTURE_SECONDS:
            note_list.append(f"  {scene['slug']} second {start:.1f} to {end:.1f}: nothing new on screen but words for "
                             f"{end - start:.1f} s, one picture stays, give the plan another picture there")

    return note_list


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
        for label in _list_repeating_captions(scene_spec=scene_spec, animation_dict=animation_dict):
            note_list.append(f"  {scene['slug']}: caption repeats the words ({label!r}), caption only who, where or when")
        note_list += list_scene_stretches(scene_spec=scene_spec, scene=scene)

    return note_list
