"""Finds the people a video's words name and says which of them the viewer does not see while they are named.

The project lists each person in `people` (`{"name": "Ann Lee", "pictures": ["ann.jpg"]}`) and every other name of two words
or more, such as a town's, in `otherNames`."""

import re

RESOURCE_PREFIX = "resource:"                                  # how a scene names a file of its project
SENTENCE_END_PATTERN = re.compile(pattern=r"[.!?:][\"”’']*\s+")
NAME_PATTERN = re.compile(pattern=r"[A-ZÀ-ÖØ-Þ][\w'’-]*(?:\s+[A-ZÀ-ÖØ-Þ][\w'’-]*)+")   # words in a row that each start with a capital letter
SENTENCE_OPENERS = frozenset((                                 # first words of a sentence that are no part of the name after them
    "a", "after", "all", "also", "an", "and", "as", "at", "because", "before", "but", "by", "during", "even", "for", "from", "he",
    "her", "here", "his", "if", "in", "inside", "it", "its", "later", "near", "no", "nobody", "not", "now", "of", "on", "once", "one",
    "only", "she", "since", "so", "still", "that", "the", "their", "then", "there", "they", "this", "to", "today", "two", "under",
    "until", "when", "while", "with", "without", "yet"))


def list_spoken_names(words: str) -> list[str]:
    """Give me every name of two words or more in `words`, in spoken order, without the word that only opens its sentence."""

    name_list = []
    for sentence in SENTENCE_END_PATTERN.split(words):
        text = sentence.strip(" \"“”‘’'")
        first_word, _, rest = text.partition(" ")
        if first_word.lower() in SENTENCE_OPENERS:
            text = rest
        name_list += [re.sub(pattern=r"['’]s$", repl="", string=match.group()) for match in NAME_PATTERN.finditer(text)]

    return name_list


def _read_file_name(source: object) -> str:
    """Give me the file a scene's `src` names."""

    return str(source or "").removeprefix(RESOURCE_PREFIX).partition("@")[0]


def _list_files_of(value: object) -> list[str]:
    """Give me every file `value` (a scene's data, a list, a text) names."""

    if isinstance(value, dict):
        return [name for part in value.values() for name in _list_files_of(part)]
    if isinstance(value, list):
        return [name for part in value for name in _list_files_of(part)]

    return [_read_file_name(value)] if isinstance(value, str) and value.startswith(RESOURCE_PREFIX) else []


def _list_shown_files(scene: dict) -> list[list[str]]:
    """Give me, for each sentence of the scene, the files on screen while it is spoken. For a tool whose pictures do not come by
    a `show` or a sentence number, every file of the scene counts."""

    data = scene.get("data") or {}
    animation_list = scene.get("animations") or []
    if data.get("photos") and all("from_animation" in photo for photo in data["photos"]):
        shown_list = []
        for number in range(1, len(animation_list) + 1):
            started_list = [photo for photo in data["photos"] if int(photo["from_animation"]) <= number]
            shown_list.append([_read_file_name(started_list[-1]["src"])] if started_list else [])

        return shown_list
    if not data.get("footage"):
        return [_list_files_of(data) for _ in animation_list]

    file_dict = {str(item.get("id")): _read_file_name(item.get("src")) for item in data["footage"]}
    shown_list = []
    running_list: list[str] = []                       # the item the sentence before left on the screen
    for animation in animation_list:
        sentence_list = list(running_list)
        for event in animation.get("events") or []:
            target = str((event.get("targets") or [""])[0])
            if event.get("action") not in ("show", "insert") or target not in file_dict:
                continue
            sentence_list.append(file_dict[target])
            if event["action"] == "show":
                running_list = [file_dict[target]]
        shown_list.append(sentence_list)

    return shown_list


def list_refusals(project: dict) -> list[str]:
    """Give me one line for each sentence that names a person nobody sees then, or a name the project does not list."""

    people_dict = {str(person.get("name")): list(person.get("pictures") or []) for person in project.get("people") or []}
    other_name_list = [str(name) for name in project.get("otherNames") or []]
    refusal_list = []
    for position, scene in enumerate(project["scenes"], start=1):
        place = f"scene {position} ({scene.get('title') or scene.get('id')})"
        for animation, shown_file_list in zip(scene.get("animations") or [], _list_shown_files(scene)):
            words = str(animation.get("words") or "")
            for name in list_spoken_names(words):
                if not any(known in name for known in [*people_dict, *other_name_list]):
                    refusal_list.append(f"{place}: the voice says {name!r}, which stands in neither list of the project: write a person "
                                        f"into `people` with the pictures that show them, and any other name into `otherNames`")
            for person, picture_list in people_dict.items():
                if person not in words:
                    continue
                if not picture_list:
                    refusal_list.append(f"{place}: the voice names {person}, and the project has no picture of them: search for one, or say "
                                        f"who the person was in place of the name, over a picture of the people it speaks of")
                elif not set(picture_list) & set(shown_file_list):
                    refusal_list.append(f"{place}: the voice names {person} while the screen shows {', '.join(shown_file_list) or 'nothing'}: "
                                        f"show {' or '.join(picture_list)} in that sentence")

    return refusal_list
