#!/usr/bin/env python3
"""Keeps one page for each music style with every song made in it, and checks that a new song repeats none of them.

Usage:
  python3 scripts/song-making/song_styles.py write <song library folder>
      Writes the table "Songs so far" of every page in <library>/styles/, between its two marks. The text above it is
      written by hand and stays. Run it after a song is saved, after a song got another style, and after the owner's word on one.
  python3 scripts/song-making/song_styles.py check <drafts folder> <list> <song library folder>
      Names what the new songs of a list take over from any other song: the same prompt, start number, first sound, or a
      line of four words or more. Ends with ALL NEW, or with REPEATS lines and exit code 1.

The library holds <song>/prompt.txt and <song>/lyrics.txt, `song-types.json` (title and style of each song) and
`user-music-preference.md` (tables whose first cell names songs and whose last cell is the owner's word). A list has one
song a line, "<song>|<start number>|<prompt>", with its words in <drafts>/<song>.lyrics.txt.
"""

import argparse
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path

START_MARK = "<!-- songs -->"             # the table stands between these two lines of a page
END_MARK = "<!-- end of songs -->"
TABLE_HEAD = ("| Song | About | Speed | First sound | Start number | Prompt | Words | His word |\n"
              "| --- | --- | --- | --- | --- | --- | --- | --- |")
SHORTEST_OWN_LINE = 4                     # words: a shorter line ("Let me go!") is a shout any song may have
OPENING_PATTERN_LIST = [r"\bintro (?:of|with|is) ([^,]+)", r"\b(?:opens|starts|begins) (?:at once )?(?:with|as) ([^,]+)"]


@dataclass
class SongRecord:
    name: str           # its folder or its name in a list, such as "late-run"
    title: str
    genre: str
    seed: str
    prompt: str
    words: str


def find_field(record: str, field: str) -> str:
    """Give me the text behind a field's name in a prompt file, or an empty text."""

    found = re.search(rf"^{field}: *(.*)$", record, flags=re.MULTILINE)

    return found.group(1).strip() if found else ""


def load_library_songs(library: Path) -> list[SongRecord]:
    """Give me every song of the library."""

    song_list = []
    for prompt_path in sorted(library.glob("*/prompt.txt")):
        record = prompt_path.read_text(encoding="utf-8")
        words_path = prompt_path.with_name("lyrics.txt")
        found = re.search(r"^Prompt: *\n?(.+)$", record, flags=re.MULTILINE)
        song_list.append(SongRecord(name=prompt_path.parent.name,
                                    title=find_field(record=record, field="Song"),
                                    genre=find_field(record=record, field="Genre"),
                                    seed=find_field(record=record, field="Seed"),
                                    prompt=found.group(1).strip() if found else "",
                                    words=words_path.read_text(encoding="utf-8") if words_path.exists() else ""))

    return song_list


def load_listed_songs(drafts: Path, list_path: Path) -> list[SongRecord]:
    """Give me the songs of one list of drafts."""

    song_list = []
    for line in list_path.read_text(encoding="utf-8").splitlines():
        if line.count("|") < 2:
            continue
        name, seed, prompt = line.split("|", 2)
        words_path = drafts / f"{name}.lyrics.txt"
        song_list.append(SongRecord(name=name,
                                    title=name,
                                    genre="",
                                    seed=seed.strip(),
                                    prompt=prompt.strip(),
                                    words=words_path.read_text(encoding="utf-8") if words_path.exists() else ""))

    return song_list


def find_first_sound(song: SongRecord) -> str:
    """Give me what one hears first in the song, as its prompt says it, or else as its words' intro line says it."""

    for pattern in OPENING_PATTERN_LIST:
        found = re.search(pattern, song.prompt, flags=re.IGNORECASE)
        if found:
            return found.group(1).strip()
    found = re.search(r"^\[[^\]]*intro[^\]-]*- *([^\]]+)\]", song.words, flags=re.IGNORECASE | re.MULTILINE)

    return found.group(1).strip() if found else ""


def find_owner_word(title: str, word_row_list: list[tuple[str, str]]) -> str:
    """Give me the owner's word on a song: from the row of its own, or else from the row that names it among others."""

    for cell, word in word_row_list:
        if cell == title:
            return word
    for cell, word in word_row_list:
        if re.search(rf"(?:^|, |: ){re.escape(title)}(?:$|,)", cell):
            return word

    return "-"


def load_owner_words(library: Path) -> list[tuple[str, str]]:
    """Give me the first and the last cell of every table row in the owner's preference file."""

    word_row_list = []
    for line in (library / "user-music-preference.md").read_text(encoding="utf-8").splitlines():
        cell_list = [cell.strip() for cell in line.strip().strip("|").split(" | ")]
        if line.startswith("| ") and len(cell_list) > 2:
            word_row_list.append((cell_list[0], cell_list[-1]))

    return word_row_list


def describe_subject(genre: str, style: str) -> str:
    """Give me what the song is about or its own colour, without the style's name and the speed the table gives already."""

    part_list = [part.strip() for part in genre.split(",")[1:]]
    own_part_list = [part for part in part_list if part and not re.fullmatch(r"\d+ bpm", part)]
    subject = re.sub(rf"^{re.escape(style)}\b *", "", ", ".join(own_part_list), flags=re.IGNORECASE).lstrip(", ")

    return subject or "-"


def build_row(song: SongRecord, style: str, word_row_list: list[tuple[str, str]]) -> str:
    """Give me the song's row of its style's table."""

    speed = re.search(r"(\d+) bpm", song.prompt)
    cell_list = [f"[{song.title}](../{song.name}/)",
                 describe_subject(genre=song.genre, style=style),
                 speed.group(1) if speed else "-",
                 find_first_sound(song) or "-",
                 song.seed or "-",
                 f"[prompt](../{song.name}/prompt.txt)",
                 f"[words](../{song.name}/lyrics.txt)",
                 find_owner_word(title=song.title, word_row_list=word_row_list)]

    return "| " + " | ".join(cell_list) + " |"


def write_style_pages(library: Path) -> int:
    """Write the songs' table of every style's page, and name each song or style that has no place."""

    style_dict = json.loads((library / "song-types.json").read_text(encoding="utf-8"))
    word_row_list = load_owner_words(library)
    row_dict = {}
    fault_list = []
    for song in sorted(load_library_songs(library), key=lambda song: song.title.lower()):
        if song.title not in style_dict:
            fault_list.append(f"NO STYLE: {song.title}, add its line to song-types.json")
            continue
        style = style_dict[song.title]
        row_dict.setdefault(style, []).append(build_row(song=song, style=style, word_row_list=word_row_list))

    for style, row_list in sorted(row_dict.items()):
        page_path = library / "styles" / (re.sub(r"[^a-z0-9]+", "-", style.lower()).strip("-") + ".md")
        page = page_path.read_text(encoding="utf-8") if page_path.exists() else ""
        if START_MARK not in page or END_MARK not in page:
            fault_list.append(f"NO PAGE: {style} needs {page_path.name} with the lines {START_MARK} and {END_MARK}")
            continue
        before, rest = page.split(START_MARK, 1)
        after = rest.split(END_MARK, 1)[1]
        table = "\n".join([TABLE_HEAD, *row_list])
        page_path.write_text(f"{before}{START_MARK}\n{table}\n{END_MARK}{after}", encoding="utf-8")
        print(f"{style}: {len(row_list)} songs")

    for fault in fault_list:
        print(fault)
    print(f"WRITTEN: {len(row_dict)} style{'s' if len(row_dict) != 1 else ''}, {len(fault_list)} without a place")

    return 1 if fault_list else 0


def is_same_song(name: str, other_name: str) -> bool:
    """Tell me whether two names are one song and its version made again ("late-run" and "late-run-short-intro")."""

    return name == other_name or name.startswith(f"{other_name}-") or other_name.startswith(f"{name}-")


def list_own_lines(words: str) -> set[str]:
    """Give me the sung lines long enough to belong to one song, in small letters and without marks."""

    line_set = set()
    for line in words.splitlines():
        plain_line = " ".join(re.sub(r"[^\w' ]", " ", line.lower()).split())
        if not line.startswith("[") and len(plain_line.split()) >= SHORTEST_OWN_LINE:
            line_set.add(plain_line)

    return line_set


def list_repeats(song: SongRecord, other: SongRecord) -> list[str]:
    """Give me what a new song takes over from another one."""

    repeat_list = []
    first_sound = find_first_sound(song).lower()
    if song.prompt and song.prompt == other.prompt:
        repeat_list.append(f"{song.name} has the prompt of {other.name}")
    if song.seed and song.seed == other.seed:
        repeat_list.append(f"{song.name} has the start number {song.seed} of {other.name}")
    if first_sound and first_sound == find_first_sound(other).lower():
        repeat_list.append(f"{song.name} begins like {other.name}: {first_sound}")
    for line in sorted(list_own_lines(song.words) & list_own_lines(other.words)):
        repeat_list.append(f"{song.name} sings a line of {other.name}: {line}")

    return repeat_list


def check_new_songs(drafts: Path, list_name: str, library: Path) -> int:
    """Name everything the songs of a list repeat of the other drafts and of the library."""

    new_song_list = load_listed_songs(drafts=drafts, list_path=drafts / list_name)
    if not new_song_list:
        print(f"STOPPED: {drafts / list_name} names no song")
        return 1
    other_song_list = load_library_songs(library)
    for list_path in sorted(drafts.glob("songs*.txt")):
        other_song_list.extend(load_listed_songs(drafts=drafts, list_path=list_path))

    repeat_set = set()
    for song in new_song_list:
        if not song.words:
            repeat_set.add(f"{song.name} has no words in {song.name}.lyrics.txt")
        for other in other_song_list:
            if not is_same_song(name=song.name, other_name=other.name):
                repeat_set.update(list_repeats(song=song, other=other))

    for repeat in sorted(repeat_set):
        print(f"REPEATS: {repeat}")
    if not repeat_set:
        print(f"ALL NEW: {len(new_song_list)} song{'s repeat' if len(new_song_list) != 1 else ' repeats'} nothing")

    return 1 if repeat_set else 0


def main(argument_list: list[str]) -> int:
    """Run the command a person typed."""

    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    command = parser.add_subparsers(dest="command", required=True)
    write_parser = command.add_parser("write")
    write_parser.add_argument("library", type=Path)
    check_parser = command.add_parser("check")
    check_parser.add_argument("drafts", type=Path)
    check_parser.add_argument("list_name")
    check_parser.add_argument("library", type=Path)
    arguments = parser.parse_args(argument_list)
    if arguments.command == "write":
        return write_style_pages(arguments.library)

    return check_new_songs(drafts=arguments.drafts, list_name=arguments.list_name, library=arguments.library)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
