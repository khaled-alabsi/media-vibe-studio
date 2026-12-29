"""Says what a new song takes over from an older one, and which left-out words it holds. A warning never stops a song.

What counts as the first sound and as a line of one song only is decided in `scripts/song-making/song_styles.py`, which checks lists of songs
by the same rules."""

from __future__ import annotations

import re
import sys
from pathlib import Path

import prompt_service

SONG_MAKING_DIR = Path(__file__).resolve().parents[2] / "scripts" / "song-making"
sys.path.append(str(SONG_MAKING_DIR))

import song_styles  # noqa: E402


def _build_record(song: dict) -> song_styles.SongRecord:
    return song_styles.SongRecord(name=str(song.get("title") or song.get("name") or ""),
                                  title=str(song.get("title") or song.get("name") or ""),
                                  genre="",
                                  seed="",
                                  prompt=prompt_service.build_prompt(layer_list=song.get("layers") or [],
                                                                      is_instrumental=bool(song.get("isInstrumental"))),
                                  words=prompt_service.build_lyrics(section_list=song.get("sections") or [],
                                                                    layer_list=song.get("layers") or [],
                                                                    is_instrumental=False))


def _find_first_sound(song: dict,
                      record: song_styles.SongRecord) -> str:
    own_sound = prompt_service.find_layer_text(layer_list=song.get("layers") or [], layer_id=prompt_service.FIRST_SOUND_ID)

    return (own_sound or song_styles.find_first_sound(record)).removesuffix(" alone").lower()


def list_warnings(wish: dict,
                  older_song_list: list[dict]) -> list[str]:
    """Give me one sentence for each thing the wished song repeats, and for each word the style leaves out."""

    warning_list = []
    record = _build_record(song=wish)
    first_sound = _find_first_sound(song=wish, record=record)
    line_set = song_styles.list_own_lines(record.words) if not wish.get("isInstrumental") else set()
    for older_song in older_song_list:
        older_record = _build_record(song=older_song)
        if first_sound and first_sound == _find_first_sound(song=older_song, record=older_record):
            warning_list.append(f"“{older_record.title}” begins with the same first sound: {first_sound}.")
        for line in sorted(line_set & song_styles.list_own_lines(older_record.words)):
            warning_list.append(f"“{older_record.title}” sings this line too: {line}.")

    whole_text = f"{record.prompt}\n{record.words}".lower()
    for word in wish.get("leaveOut") or []:
        if word.strip() and re.search(rf"\b{re.escape(word.strip().lower())}\b", whole_text):
            warning_list.append(f"This style leaves out “{word.strip()}”, and it stands in the song.")

    return warning_list
