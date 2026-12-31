"""Finds the second at which each line of a song is really sung, so that the parts of its video begin with the parts of the song.

Usage: .venv/bin/python scripts/song-videos/find_sung_lines.py <song.flac> <lyrics.txt> [--reader <the program parakeet-mlx>]
The song's score (`.abc`) is no measure for this: a song can have a bar more or less than its score, and then every later part comes seconds too early or too late.
It lets the speech reader parakeet-mlx (`pip install parakeet-mlx`, a Mac with Apple Silicon) hear the song, lays the words it heard beside the lyrics, and prints for each part and
line the second of its first word. `~` stands before a second worked out from a later word of the line, `?` before a line of which too few words were heard: listen to that one yourself.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import tempfile
from pathlib import Path

READER_MODEL = "mlx-community/parakeet-tdt-0.6b-v2"  # for English songs; the reader's own default, v3, missed most of a last chorus
CHUNK_SECONDS, OVERLAP_SECONDS = 40, 8  # longer pieces of a song lose lines that are sung softly
WORD_SECONDS = 0.45                     # about how long one sung word lasts, to step back from a later word to the line's first one
LEAST_SHARE = 0.34                      # share of a line's words that must be heard before its second is trusted


def _hear_words(song_path: Path, reader: str) -> list[tuple[str, float]]:
    """Give me every word the speech reader hears in the song, with the second it starts."""

    with tempfile.TemporaryDirectory() as folder:
        subprocess.run([reader, str(song_path), "--model", READER_MODEL, "--output-format", "json", "--output-dir", folder, "--output-template", "heard",
                        "--chunk-duration", str(CHUNK_SECONDS), "--overlap-duration", str(OVERLAP_SECONDS),
                        "--fp32"],  # with shorter numbers it misses whole lines
                       check=True, stdout=subprocess.DEVNULL)
        heard_dict = json.loads((Path(folder) / "heard.json").read_text(encoding="utf-8"))

    return join_tokens(heard_dict)


def _split_words(text: str) -> list[str]:
    """Give me the plain small words of a text, without its signs."""

    return re.findall(r"[a-z0-9]+", text.lower().replace("'", ""))


def join_tokens(heard_dict: dict) -> list[tuple[str, float]]:
    """Give me the words of the speech reader's JSON, which holds pieces of words, each new word with a space before it."""

    word_list: list[tuple[str, float]] = []
    for sentence in heard_dict["sentences"]:
        for place, token in enumerate(sentence["tokens"]):
            if place == 0 or token["text"].startswith(" ") or not word_list:
                word_list.append((token["text"].strip(), token["start"]))
            else:
                word_list[-1] = (word_list[-1][0] + token["text"].strip(), word_list[-1][1])
    plain_list = [("".join(_split_words(text=word)), start) for word, start in word_list]

    return [(word, start) for word, start in plain_list if word]


def _pair_words(sung_list: list[str], heard_list: list[str]) -> list[tuple[int, int]]:
    """Give me the most pairs of a word of the lyrics and the same word heard, both in the order of the song."""

    # a chorus comes several times, so the pairs that fit the whole song best are wanted, and not the longest equal piece first
    most = [[0] * (len(heard_list) + 1) for _ in range(len(sung_list) + 1)]
    for number in range(len(sung_list) - 1, -1, -1):
        for heard in range(len(heard_list) - 1, -1, -1):
            if sung_list[number] == heard_list[heard]:
                most[number][heard] = 1 + most[number + 1][heard + 1]
            else:
                most[number][heard] = max(most[number + 1][heard], most[number][heard + 1])
    pair_list = []
    number = heard = 0
    while number < len(sung_list) and heard < len(heard_list):
        if sung_list[number] == heard_list[heard]:
            pair_list.append((number, heard))
            number, heard = number + 1, heard + 1
        elif most[number + 1][heard] >= most[number][heard + 1]:
            number += 1
        else:
            heard += 1

    return pair_list


def match_lines(lyrics: str, heard_list: list[tuple[str, float]]) -> list[tuple[str, str]]:
    """Give me each part and line of the lyrics with the second it is sung, as text: `23.7`, `~24.1` from a later word, `?` when too little was heard."""

    line_list = [line.strip() for line in lyrics.splitlines() if line.strip()]
    sung_list = [(place, word) for place, line in enumerate(line_list) if not line.startswith("[") for word in _split_words(text=line)]
    start_dict: dict[int, dict[int, float]] = {}  # line -> place of the word in the line -> the second it is heard
    first_dict: dict[int, int] = {}
    for number, (place, _) in enumerate(sung_list):
        first_dict.setdefault(place, number)
    pair_list = _pair_words(sung_list=[word for _, word in sung_list], heard_list=[word for word, _ in heard_list])
    for number, heard in pair_list:
        place = sung_list[number][0]
        start_dict.setdefault(place, {})[number - first_dict[place]] = heard_list[heard][1]

    result_list = []
    for place, line in enumerate(line_list):
        if line.startswith("["):
            result_list.append((line, ""))
            continue
        found_dict = start_dict.get(place, {})
        if len(found_dict) < LEAST_SHARE * len(_split_words(text=line)):
            result_list.append((line, "?"))
            continue
        first = min(found_dict)
        second = found_dict[first] - first * WORD_SECONDS
        result_list.append((line, f"{'~' if first else ''}{second:.1f}"))

    return result_list


def main() -> None:
    """Print the second of each line of the song."""

    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("song", type=Path)
    parser.add_argument("lyrics", type=Path)
    parser.add_argument("--reader", default="parakeet-mlx", help="the speech reader's program, with its folder when it is not on the search path")
    options = parser.parse_args()
    heard_list = _hear_words(song_path=options.song, reader=options.reader)
    print(f"{len(heard_list)} words heard, the first at {heard_list[0][1]:.1f}, the last at {heard_list[-1][1]:.1f}" if heard_list else "STOPPED: no word was heard")
    for line, second in match_lines(lyrics=options.lyrics.read_text(encoding="utf-8"), heard_list=heard_list):
        print(f"{second:>7}  {line}")


if __name__ == "__main__":
    main()
