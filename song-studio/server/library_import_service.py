"""Reads styles and finished songs a person already has into the data folder, once: the styles from a JSON file in the shape of `seed/styles.json`,
the songs from a folder with one folder for each song (`prompt.txt`, `lyrics.txt`), where `song-types.json` names each song's style."""

from __future__ import annotations

import json
import re
from pathlib import Path

import song_warning_service
import studio_store
from song_studio_errors import WrongRequestError

SECTION_PATTERN = re.compile(r"^\[([^\]]+)\]\s*$", flags=re.MULTILINE)
INSTRUMENTAL_LINE = "[Instrumental]"
DEFAULT_SECONDS = 180
song_styles = song_warning_service.song_styles


def split_lyrics(lyrics: str) -> tuple[list[dict], bool]:
    """Give me the sections of a words file, and whether the song has no voice."""

    text = lyrics.strip()
    is_instrumental = text.startswith(INSTRUMENTAL_LINE)
    if is_instrumental:
        text = text.removeprefix(INSTRUMENTAL_LINE)
    found_list = list(SECTION_PATTERN.finditer(text))
    end_list = [*[found.start() for found in found_list[1:]], len(text)]
    section_list = [{"id": f"s{number}", "tag": found.group(1).strip(), "words": text[found.end():end].strip()}
                    for number, (found, end) in enumerate(zip(found_list, end_list), start=1)]

    return section_list, is_instrumental


def build_song_template(song: song_styles.SongRecord,
                        style_name: str,
                        seconds: int) -> dict:
    """Give me a finished song as a template: its whole prompt in one box, its words in their sections."""

    section_list, is_instrumental = split_lyrics(song.words)

    return {"id": f"library-{song.name}"[:80].strip("-"), "name": song.title, "styleName": style_name, "isFromLibrary": True, "madeAt": 0,
            "layers": [{"id": "prompt", "title": "Whole prompt", "text": song.prompt, "choices": [], "pattern": "{}", "isOn": True}],
            "sections": section_list, "isInstrumental": is_instrumental, "seconds": seconds, "leaveOut": []}


def import_styles(store: studio_store.StudioStore,
                  styles_path: Path) -> int:
    """Write every style of the file the store does not have yet and give me how many those are. A style a person changed stays as it is."""

    style_list = json.loads(styles_path.read_text(encoding="utf-8"))
    known_set = {style["id"] for style in store.list_items(kind=studio_store.STYLES)}
    new_list = [style for style in style_list if style["id"] not in known_set]
    for number, style in enumerate(new_list):
        layer_list = [{"pattern": "{}", "isOn": True, "choices": [], **layer} for layer in style["layers"]]
        store.write_item(kind=studio_store.STYLES, item={**style, "layers": layer_list, "madeAt": -number})

    return len(new_list)


def import_library(store: studio_store.StudioStore,
                   library_dir: Path) -> int:
    """Write every song of the library as a song template and give me how many those are. A second import takes changed songs over."""

    style_dict = json.loads((library_dir / "song-types.json").read_text(encoding="utf-8"))
    song_list = [song for song in song_styles.load_library_songs(library_dir) if song.prompt and song.title]
    if not song_list:
        raise WrongRequestError(f"{library_dir} holds no song with a prompt.txt.")
    for song in song_list:
        length = song_styles.find_field(record=(library_dir / song.name / "prompt.txt").read_text(encoding="utf-8"), field="Length asked for")
        found = re.search(r"\d+", length)
        seconds = int(found.group()) if found else DEFAULT_SECONDS
        template = build_song_template(song=song, style_name=style_dict.get(song.title, ""), seconds=seconds)
        store.write_item(kind=studio_store.SONG_TEMPLATES, item=template)

    return len(song_list)
