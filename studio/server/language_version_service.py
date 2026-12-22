"""Make a project's content again in another language: the owner's places videos are made once in English and then each again
in Arabic, with the same pictures and moves and new words."""

from __future__ import annotations

import copy

NAME_KEY_SET = frozenset({"text", "name", "country", "label", "caption", "quote"})   # the fields of a scene's data that hold words a viewer reads


def _find_spoken_animation_list(scene: dict) -> list[dict]:
    """Give me the animations of the scene that speak words, in order: a silent one (a pause, a rise) keeps its place."""

    return [animation for animation in scene["animations"] if animation.get("words")]


def _translate_texts(node: object,
                     text_dict: dict[str, str]) -> None:
    """Replace in place every on-screen text of `node` that is exactly a key of `text_dict` with its value."""

    if isinstance(node, dict):
        for key, value in node.items():
            if key in NAME_KEY_SET and isinstance(value, str) and value in text_dict:
                node[key] = text_dict[value]
            else:
                _translate_texts(node=value, text_dict=text_dict)
    elif isinstance(node, list):
        for item in node:
            _translate_texts(node=item, text_dict=text_dict)


def build_language_content(content: dict,
                           language: str,
                           voice: str,
                           line_dict: dict[str, list[str]],
                           text_dict: dict[str, str],
                           name: str,
                           subtitle_dict: dict[str, list[str]] | None = None) -> dict:
    """Give me `content` as a project in `language`: the narrator `voice`, each spoken animation's words replaced in order by
    the lines of its scene (`line_dict`, by the scene's id), every on-screen text that is a key of `text_dict` replaced by its
    value, and the project's `name`. With `subtitle_dict` (the same shape as `line_dict`) each spoken animation also shows its
    own subtitle line while the voice speaks its words. A scene whose number of spoken animations is not the number of its
    lines, or of its subtitle lines, is refused by name."""

    unknown_scene_list = sorted(set(line_dict) - {scene["id"] for scene in content["scenes"]})
    if unknown_scene_list:
        raise ValueError(f"the lines name scenes the project does not have: {', '.join(unknown_scene_list)}")
    made = copy.deepcopy(content)
    made["language"] = language
    made["voice"] = voice
    made["name"] = name
    made.pop("voiceTake", None)                               # a take number belongs to the voice it was chosen for
    for scene in made["scenes"]:
        spoken_animation_list = _find_spoken_animation_list(scene=scene)
        line_list = line_dict.get(scene["id"], [])
        if len(spoken_animation_list) != len(line_list):
            raise ValueError(f"scene {scene['id']} has {len(spoken_animation_list)} spoken animations and "
                             f"{len(line_list)} lines were given")
        for animation, line in zip(spoken_animation_list, line_list):
            animation["words"] = line
        if subtitle_dict is not None:
            subtitle_list = subtitle_dict.get(scene["id"], [])
            if len(spoken_animation_list) != len(subtitle_list):
                raise ValueError(f"scene {scene['id']} has {len(spoken_animation_list)} spoken animations and "
                                 f"{len(subtitle_list)} subtitle lines were given")
            for animation, subtitle in zip(spoken_animation_list, subtitle_list):
                animation["subtitle"] = subtitle
        _translate_texts(node=scene.get("data", {}), text_dict=text_dict)

    return made
