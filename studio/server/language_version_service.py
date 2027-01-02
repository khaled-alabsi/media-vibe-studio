"""Make a project's content again in another language: the owner's places videos are made once in English and then each again
in Arabic, with the same pictures and moves and new words."""

from __future__ import annotations

import copy
import unicodedata

FIXED_KEY_SET = frozenset({"id", "src", "kind"})                     # fields of a scene's data that name a thing and are never words a viewer reads
VOWELLED_LANGUAGE_SET = frozenset({"ar"})                                        # the languages whose spoken words carry vowel marks the subtitles leave out
PLAIN_MOOD = "neutral"                                                               # the mood that asks the voice for none, which a who-is video wants in every line
BRUSH_TOOL = "brush_photo"                                                           # the tool no new video uses (constitution rule 37)
TOUR_TOOL = "spotlight_photo"                                                        # the photo tour that takes over a brush scene's sentences
TOUR_ITEM_LIMIT = 6                                                                  # the most photos, and the most parts of photos, one tour holds
TOUR_MOVE_SECONDS = 2.5                                                              # how long the camera takes to the part the brush circled
NONSPACING_MARK_CATEGORY = "Mn"                                                    # the category of an Arabic vowel mark (fatha, damma, kasra, sukun, shadda)


def _strip_vowel_marks(words: str) -> str:
    """Give me `words` with every vowel mark taken off, the way the subtitles show them."""

    return "".join(letter for letter in words if unicodedata.category(letter) != NONSPACING_MARK_CATEGORY)


def _find_spoken_animation_list(scene: dict) -> list[dict]:
    """Give me the animations of the scene that speak words, in order: a silent one (a pause, a rise) keeps its place."""

    return [animation for animation in scene["animations"] if animation.get("words")]


def _shift_from_animation(node: object,
                          dropped_number_list: list[int],
                          animation_count: int) -> None:
    """Change in place every `from_animation` of `node` (the sentence a photo starts at, counted from 1) to count the sentences
    left out before it, so a photo still starts at the same sentence; a photo that started at the sentence left out, with no
    sentence after it, starts at the last sentence left (`animation_count` is how many the scene has then)."""

    if isinstance(node, dict):
        for key, value in node.items():
            if key == "from_animation" and isinstance(value, int):
                shifted = value - len([number for number in dropped_number_list if number < value])
                node[key] = min(shifted, animation_count)
            else:
                _shift_from_animation(node=value, dropped_number_list=dropped_number_list, animation_count=animation_count)
    elif isinstance(node, list):
        for item in node:
            _shift_from_animation(node=item, dropped_number_list=dropped_number_list, animation_count=animation_count)


def _remove_dropped_animations(scene: dict,
                               dropped_index_list: list[int]) -> None:
    """Remove from `scene`, in place, the spoken animations at the given places among its spoken animations, their events
    with them."""

    spoken_animation_list = _find_spoken_animation_list(scene=scene)
    dropped_list = [spoken_animation_list[index] for index in dropped_index_list]
    dropped_number_list = [number for number, animation in enumerate(scene["animations"], start=1)
                           if any(animation is dropped for dropped in dropped_list)]
    _shift_from_animation(node=scene.get("data", {}), dropped_number_list=dropped_number_list,
                          animation_count=len(scene["animations"]) - len(dropped_number_list))
    scene["animations"] = [animation for animation in scene["animations"]
                           if not any(animation is dropped for dropped in dropped_list)]


def _set_validation(scene: dict,
                    spoken_animation_list: list[dict],
                    validation: dict) -> None:
    """Write into `scene`, in place, its turn and the link of each of its spoken animations, as `validation` gives them."""

    if scene["id"] in validation.get("turns", {}):
        scene["turn"] = validation["turns"][scene["id"]]
    link_list = validation.get("links", {}).get(scene["id"], [])
    if len(spoken_animation_list) != len(link_list):
        raise ValueError(f"scene {scene['id']} has {len(spoken_animation_list)} spoken animations and "
                         f"{len(link_list)} links were given")
    for animation, link in zip(spoken_animation_list, link_list):
        if link is not None:
            animation["link"] = link


def _translate_texts(node: object,
                     text_dict: dict[str, str]) -> None:
    """Replace in place every on-screen text of `node` that is exactly a key of `text_dict` with its value, in whatever field
    or list of the data it stands (a quote card's words, a record's label, the lines written on a sheet)."""

    if isinstance(node, dict):
        for key, value in node.items():
            if key in FIXED_KEY_SET:
                continue
            if isinstance(value, str):
                node[key] = text_dict.get(value, value)
            else:
                _translate_texts(node=value, text_dict=text_dict)
    elif isinstance(node, list):
        for number, item in enumerate(node):
            if isinstance(item, str):
                node[number] = text_dict.get(item, item)
            else:
                _translate_texts(node=item, text_dict=text_dict)


def _translate_event_texts(scene: dict,
                           text_dict: dict[str, str]) -> None:
    """Replace in place the text each camera event of the scene writes on the picture (a caption, a quote) with its value in
    `text_dict`; the names of the frames and parts it stands on stay."""

    for animation in scene["animations"]:
        for event in animation.get("events") or []:
            if "text" in event:
                event["text"] = text_dict.get(event["text"], event["text"])


def _list_photos(scene: dict) -> list[dict]:
    """Give me the scene's photos, each with the sentence it starts at, also when the scene holds a single one (`src`)."""

    data = scene.get("data", {})

    return data.get("photos") or ([{"src": data["src"], "from_animation": 1}] if data.get("src") else [])


def _join_brush_scene(tour: dict,
                      brush: dict) -> bool:
    """Put the sentences and photos of a brush scene at the end of the photo tour before it, in place, the brush's circle now a
    camera move to the same part. Tell me whether the tour had room for them; when it had none, nothing is changed."""

    photo_list = _list_photos(tour) + [{"src": photo["src"], "from_animation": photo["from_animation"] + len(tour["animations"])}
                                       for photo in _list_photos(brush)]
    spot_list = tour["data"].get("spots", []) + brush["data"].get("spots", [])
    spot_id_set = {spot["id"] for spot in spot_list}
    if max(len(photo_list), len(spot_list)) > TOUR_ITEM_LIMIT or len(spot_id_set) < len(spot_list):
        return False
    for animation in brush["animations"]:
        animation["events"] = [{**event, "action": "focus", "seconds": TOUR_MOVE_SECONDS} for event in animation.get("events", [])
                               if event["action"] == "circle"]
    tour["animations"] += brush["animations"]
    tour["data"].pop("src", None)
    tour["data"].update({"photos": photo_list, "spots": spot_list})

    return True


def _replace_brush_scenes(scene_list: list[dict]) -> list[dict]:
    """Give me the scenes with each brush scene that follows a photo tour joined to it: no new video shows the brush."""

    kept_scene_list = []
    for scene in scene_list:
        is_after_tour = bool(kept_scene_list) and kept_scene_list[-1].get("template") == TOUR_TOOL
        if scene.get("template") == BRUSH_TOOL and is_after_tour and _join_brush_scene(tour=kept_scene_list[-1], brush=scene):
            continue
        kept_scene_list.append(scene)

    return kept_scene_list


def build_language_content(content: dict,
                           language: str,
                           voice: str,
                           line_dict: dict[str, list[str]],
                           text_dict: dict[str, str],
                           name: str,
                           subtitle_dict: dict[str, list[str]] | None = None,
                           drop_dict: dict[str, list[int]] | None = None,
                           voice_speed: float | None = None,
                           validation: dict | None = None) -> dict:
    """Give me `content` as a project in `language`: the narrator `voice`, each spoken animation's words replaced in order by
    the lines of its scene (`line_dict`, by the scene's id), every on-screen text that is a key of `text_dict` replaced by its
    value, and the project's `name`. With `subtitle_dict` (the same shape as `line_dict`) each spoken animation also shows its
    own subtitle line while the voice speaks its words; with none, an Arabic project shows each line without its vowel marks. With `drop_dict` (a scene's id and the places, counted from 0 among its
    spoken animations, of the ones left out, so a language that needs longer to say a story can leave out a sentence) those
    animations are removed before the lines are set, their events with them. A scene whose
    number of spoken animations is not the number of its lines, or of its subtitle lines, is refused by name. With `validation`
    (`thread`, `turns` by scene id, and `links` by scene id: one `{"kind", "picksUp"}` or None for each spoken animation) the
    project carries what the script check asks for, written for the new words."""

    unknown_scene_list = sorted(set(line_dict) - {scene["id"] for scene in content["scenes"]})
    if unknown_scene_list:
        raise ValueError(f"the lines name scenes the project does not have: {', '.join(unknown_scene_list)}")
    made = copy.deepcopy(content)
    made["language"] = language
    made["voice"] = voice
    made["name"] = name
    if voice_speed is not None:
        made["voiceSpeed"] = voice_speed                      # a language that needs longer to say the story is spoken a little faster
    made["burnSubtitles"] = True                            # YouTube shows no subtitle track of a wide video, so the new language's words are drawn in
    made.pop("voiceTake", None)                           # a take number belongs to the voice it was chosen for
    for scene in made["scenes"]:
        _remove_dropped_animations(scene=scene, dropped_index_list=(drop_dict or {}).get(scene["id"], []))
        spoken_animation_list = _find_spoken_animation_list(scene=scene)
        line_list = line_dict.get(scene["id"], [])
        if len(spoken_animation_list) != len(line_list):
            raise ValueError(f"scene {scene['id']} has {len(spoken_animation_list)} spoken animations and "
                             f"{len(line_list)} lines were given")
        for animation, line in zip(spoken_animation_list, line_list):
            animation["words"] = line
            animation.pop("take", None)                         # a line's own take was chosen by ear for the sentence it replaces
            if animation.get("mood", PLAIN_MOOD) != PLAIN_MOOD:
                animation["mood"] = PLAIN_MOOD                  # a mood word of the first language does not carry over to the new voice
        if subtitle_dict is not None:
            subtitle_list = subtitle_dict.get(scene["id"], [])
            if len(spoken_animation_list) != len(subtitle_list):
                raise ValueError(f"scene {scene['id']} has {len(spoken_animation_list)} spoken animations and "
                                 f"{len(subtitle_list)} subtitle lines were given")
            for animation, subtitle in zip(spoken_animation_list, subtitle_list):
                animation["subtitle"] = subtitle
        elif language in VOWELLED_LANGUAGE_SET:
            for animation, line in zip(spoken_animation_list, line_list):
                animation["subtitle"] = _strip_vowel_marks(words=line)
        _translate_texts(node=scene.get("data", {}), text_dict=text_dict)
        _translate_event_texts(scene=scene, text_dict=text_dict)
        if validation is not None:
            _set_validation(scene=scene, spoken_animation_list=spoken_animation_list, validation=validation)
    if validation is not None:
        made["thread"] = validation["thread"]
    made["scenes"] = _replace_brush_scenes(made["scenes"])

    return made
