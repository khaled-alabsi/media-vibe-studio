"""Read the mood tags a person writes in the words of an animation: `[excited]Twelve of twelve! [calm]Here is how.` says the
first sentence in the mood excited and the second in the mood calm. A tag is a mood's name in square brackets; any other
bracket (`[1]`, `[a, b]`) is part of the words."""

from __future__ import annotations

import re
from typing import get_args

from schemas.script_record import AnimationMood

MOOD_NAME_LIST = get_args(AnimationMood)
MOOD_TAG = re.compile(r"\[(" + "|".join(MOOD_NAME_LIST) + r")\]", re.IGNORECASE)
SPOKEN_WORD = re.compile(r"\w")                               # a part with no letter or digit has nothing to say
SPACE_BEFORE_PUNCTUATION = re.compile(r"\s+([.,!?;:…])")


def has_mood_tags(text: str) -> bool:
    """Is a mood tag written in `text`?"""

    return MOOD_TAG.search(text) is not None


def strip_mood_tags(text: str) -> str:
    """Give me the words of `text` without its mood tags, as they are spoken; words with no tag come back as written."""

    if not has_mood_tags(text=text):
        return text
    spaced = " ".join(MOOD_TAG.sub(" ", text).split())

    return SPACE_BEFORE_PUNCTUATION.sub(r"\1", spaced)


def split_mood_segments(text: str,
                        first_mood: str) -> list[dict]:
    """Give me the words of `text` as parts `{"text", "mood"}`, one for each mood tag: the words before the first tag in
    `first_mood`, then each tag's words in that tag's mood; a part with nothing to say is left out."""

    segment_list = []
    mood, position = first_mood, 0
    for tag in MOOD_TAG.finditer(text):
        segment_list.append({"text": text[position:tag.start()].strip(), "mood": mood})
        mood, position = tag.group(1).lower(), tag.end()
    segment_list.append({"text": text[position:].strip(), "mood": mood})

    return [segment for segment in segment_list if SPOKEN_WORD.search(segment["text"])]
