"""Check, before the build, that a video's script says how it holds together: its thread, what each scene turns, and what each
spoken line takes up from the line before it. The step "validate-script" writes these into the project."""

from __future__ import annotations

import re
import unicodedata

LINK_KINDS = ("cause", "question", "contrast", "goes_on")    # how one line leads to the next, the words of instructions/story_check.md
NEXT_PART_KEY = "nextPart"                                   # in a project: the number of the part that follows, when the story goes on
QUESTION_MARKS = ("?", "؟")                                  # what a question ends on: the Latin mark and the Arabic one


def spell_plain(text: str) -> str:
    """Give me the words of `text` in small letters with one space between them, so case, punctuation and the marks on letters
    (the vowel marks of an Arabic line, an accent) do not matter."""

    unmarked = "".join(letter for letter in unicodedata.normalize("NFD", text.lower()) if unicodedata.category(letter) != "Mn")

    return " ".join(re.findall(r"[^\W_]+", unmarked))


def _list_spoken_lines(scene: dict) -> list[tuple[int, dict]]:
    """Give me the scene's animations that are spoken, each with its number."""

    return [(number, animation) for number, animation in enumerate(scene.get("animations") or [], start=1)
            if str(animation.get("words") or "").strip()]


def _is_closing_question(scene: dict,
                         last_scene: dict,
                         has_next_part: bool) -> bool:
    """Say whether `scene` is the video's last one and only asks the viewer something; in a video with a next part, its
    last line after the question says that the story goes on."""

    spoken_list = [animation["words"].strip() for _, animation in _list_spoken_lines(scene)]
    question_list = spoken_list[:-1] if has_next_part else spoken_list

    return scene is last_scene and bool(question_list) and all(words.endswith(QUESTION_MARKS) for words in question_list)


def _find_link_refusal(animation: dict,
                       words_before: str,
                       label: str) -> str:
    """Give me what is wrong with the link of one spoken line, in one sentence; empty when it is right."""

    link = animation.get("link") or {}
    if link.get("kind") not in LINK_KINDS:
        return (f"{label} {animation['words']!r} has no `link` of the kinds {', '.join(LINK_KINDS)}: say how it follows from "
                f"{words_before!r}, and mend the words when it does not")
    picked_up = spell_plain(str(link.get("picksUp") or ""))
    if not picked_up or f" {picked_up} " not in f" {spell_plain(words_before)} ":
        return (f"{label} {animation['words']!r} picks up {link.get('picksUp')!r}, which the line before it, {words_before!r}, "
                "does not say: copy into `picksUp` the words this line takes up")

    return ""


def list_refusals(project: dict) -> list[str]:
    """Give me every place where the project's script does not say how it holds together, one sentence each."""

    scene_list = project["scenes"]
    spoken_list = [animation for scene in scene_list for _, animation in _list_spoken_lines(scene)]
    has_thread = bool(str(project.get("thread") or "").strip())
    has_link = any(animation.get("link") for animation in spoken_list)
    if not has_thread and not has_link:
        return ["the script was not validated: do the step \"validate-script\" (its text is the playbook's \"Script validation\" "
                "part), which mends the words and writes `thread`, each scene's `turn` and each spoken line's `link`"]
    refusal_list = [] if has_thread else ["the project has no `thread`: one sentence on what the subject wanted, what stood "
                                          "in the way and what it cost"]
    words_before = ""
    for scene in scene_list:
        line_list = _list_spoken_lines(scene)
        if not line_list or _is_closing_question(scene=scene, last_scene=scene_list[-1],
                                                 has_next_part=bool(project.get(NEXT_PART_KEY))):
            continue
        if not str(scene.get("turn") or "").strip():
            refusal_list.append(f"the scene {scene.get('id')!r} has no `turn`: say what it changes for the subject, from what to "
                                "what, and take the scene out when it changes nothing")
        for number, animation in line_list:
            refusal = "" if not words_before else _find_link_refusal(animation=animation,
                                                                     words_before=words_before,
                                                                     label=f"the scene {scene.get('id')!r}, line {number},")
            refusal_list += [refusal] if refusal else []
            words_before = animation["words"]

    return refusal_list
