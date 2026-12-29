"""Turns the boxes of a style and the sections of a song into what the music model gets: one prompt, and the words with their section tags."""

from __future__ import annotations

import re

from song_studio_errors import WrongRequestError

TEXT_MARK = "{}"                                              # where a box's text goes in its pattern: "very short intro of {} alone"
FIRST_SOUND_MARK = "{first sound}"                            # in a section's tag: the text of the box "First sound"
FIRST_SOUND_ID = "first-sound"
SPEED_ID = "speed"
INSTRUMENTAL_TAG = "[Instrumental]"                           # on top of the words it tells ACE Music to leave the voice out
VOICE_ID = "voice"
# what speaks of a person's voice; "screaming" and "whispering" are left alone, since guitars do that too
VOICE_PATTERN = re.compile(r"\b(voices?|vocals?|sings|singers?|singing|growls|choirs?)\b", flags=re.IGNORECASE)
SUNG_SECTION_PATTERN = re.compile(r"\b(verse|chorus|bridge|vocalise|hook)\b", flags=re.IGNORECASE)
SECONDS_RANGE = (30, 600)                                     # the model makes up to 600 seconds


def find_layer_text(layer_list: list[dict],
                    layer_id: str) -> str:
    """Give me the text of a box, or an empty text when the box is switched off or not there."""

    for layer in layer_list:
        if layer.get("id") == layer_id and layer.get("isOn", True):
            return str(layer.get("text") or "").strip()

    return ""


def _list_voiceless_parts(text: str) -> list[str]:
    """Give me the parts of a text, split at its commas, that do not speak of a voice."""

    return [part.strip() for part in text.split(",") if part.strip() and not VOICE_PATTERN.search(part)]


def build_prompt(layer_list: list[dict],
                 is_instrumental: bool) -> str:
    """Give me the prompt: the text of every box that is on, each in its own pattern, with commas between them. A song with only music leaves
    out the box "Voice" and, in the others, what speaks of a voice."""

    part_list = []
    for layer in layer_list:
        text = str(layer.get("text") or "").strip().strip(",")
        if is_instrumental:
            text = "" if layer.get("id") == VOICE_ID else ", ".join(_list_voiceless_parts(text=text))
        if not text or not layer.get("isOn", True):
            continue
        pattern = str(layer.get("pattern") or TEXT_MARK)
        part_list.append(pattern.replace(TEXT_MARK, text) if TEXT_MARK in pattern else f"{pattern} {text}")

    return ", ".join(part_list)


def build_tag(tag: str,
              first_sound: str) -> str:
    """Give me a section's tag with the first sound in its place; with no first sound the dash before it goes too."""

    if first_sound:
        return tag.replace(FIRST_SOUND_MARK, first_sound).strip()

    return re.sub(rf"\s*-?\s*{re.escape(FIRST_SOUND_MARK)}", "", tag).strip()


def build_voiceless_tag(tag: str) -> str:
    """Give me a section's tag for a song with only music: a sung section becomes an instrumental one, and no note speaks of a voice."""

    name, _, note = tag.partition(" - ")
    kept_note_list = _list_voiceless_parts(text=note)
    plain_name = "Instrumental" if SUNG_SECTION_PATTERN.search(name) or VOICE_PATTERN.search(name) else name

    return f"{plain_name} - {', '.join(kept_note_list)}" if kept_note_list else plain_name


def build_lyrics(section_list: list[dict],
                 layer_list: list[dict],
                 is_instrumental: bool) -> str:
    """Give me the words as the model takes them: each section's tag in square brackets, its lines under it."""

    first_sound = find_layer_text(layer_list=layer_list, layer_id=FIRST_SOUND_ID)
    block_list = [INSTRUMENTAL_TAG] if is_instrumental else []
    for section in section_list:
        tag = build_tag(tag=str(section.get("tag") or ""), first_sound=first_sound).strip("[]")
        tag = build_voiceless_tag(tag=tag) if is_instrumental else tag
        words = "" if is_instrumental else str(section.get("words") or "").strip()
        line_list = [f"[{tag}]"] if tag else []
        block_list.append("\n".join([*line_list, *([words] if words else [])]))

    return "\n\n".join(block for block in block_list if block)


def find_speed(layer_list: list[dict]) -> int | None:
    """Give me the beats a minute the box "Speed" names, or None."""

    found = re.search(r"\d{2,3}", find_layer_text(layer_list=layer_list, layer_id=SPEED_ID))

    return int(found.group()) if found else None


def find_title(section_list: list[dict]) -> str:
    """Give me a title for a song nobody named: the first line of its chorus, else its first sung line."""

    chorus_list = [section for section in section_list if "chorus" in str(section.get("tag")).lower() and "pre" not in str(section.get("tag")).lower()]
    for section in [*chorus_list, *section_list]:
        line = str(section.get("words") or "").strip().split("\n")[0].strip(" ,.!?")
        if line:
            return line[:60]

    return "New song"


def check_song_wish(wish: dict) -> dict:
    """Give me the boxes, the sections and the length of a wished song in the shape the store keeps; what is wrong is refused."""

    layer_list, section_list = wish.get("layers"), wish.get("sections")
    if not isinstance(layer_list, list) or not isinstance(section_list, list):
        raise WrongRequestError("The song has no boxes: pick a style first.")
    seconds = wish.get("seconds", 180)
    lowest, highest = SECONDS_RANGE
    if isinstance(seconds, bool) or not isinstance(seconds, (int, float)) or not lowest <= seconds <= highest:
        raise WrongRequestError(f"The length must be from {lowest} to {highest} seconds.")
    if not build_prompt(layer_list=layer_list, is_instrumental=bool(wish.get("isInstrumental"))):
        raise WrongRequestError("Every box is empty or switched off: the model needs at least one.")

    return {"layers": layer_list, "sections": section_list, "seconds": int(seconds), "isInstrumental": bool(wish.get("isInstrumental")),
            "leaveOut": [str(word) for word in wish.get("leaveOut") or []]}
