"""Puts the links of the uploaded song videos into the design playbook, where a song's row still says "in work".

Usage, from the program folder, after the upload calendar was read again:
  .venv/bin/python scripts/song-videos/fill_design_links.py <schedule.json of the upload calendar> [--do]
Without --do it only names the rows it would fill. A row is filled once its song's long video and Short are both on the channel Media Vibe Studios, or
the one of them that is, when the row names no other. The index's cell loses its "in work" at the same moment.
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

CHANNEL = "media-vibe-studios"
ARTIST = " - PJ ABSI"
SHAPE_DICT = {"long": "long video", "short": "Short"}
ROW = re.compile(r"^\| (?P<song>[^|]+) \| (?P<size>[^|]+) \| in work \|$")
INDEX_CELL = re.compile(r"\| (?P<song>[^|]+), in work \|$")


def simplify_title(title: str) -> str:
    """Give me the letters and digits of a song's title alone, so that "Bad Day, Good Legs" is "Bad Day Good Legs"."""

    return re.sub(r"[^a-z0-9]", "", title.lower())


def list_links(entry_list: list[dict]) -> dict[str, dict[str, str]]:
    """Give me for each song the links of its long video and its Short on the channel."""

    link_dict: dict[str, dict[str, str]] = {}
    for entry in entry_list:
        if entry["channel"] == CHANNEL and ARTIST in entry["title"] and entry["shape"] in SHAPE_DICT:
            song = simplify_title(title=entry["title"].split(ARTIST)[0])
            link_dict.setdefault(song, {}).setdefault(entry["shape"], entry["link"])

    return link_dict


def fill_line(line: str,
              link_dict: dict[str, dict[str, str]]) -> str:
    """Give me a page's line with its song's links in the place of "in work", or the line as it was."""

    row, cell = ROW.match(line), INDEX_CELL.search(line)
    if not row and not cell:
        return line
    shape_dict = link_dict.get(simplify_title(title=(row or cell)["song"]), {})
    is_whole = set(shape_dict) == set(SHAPE_DICT) or (row and "Short" not in row["size"] and "long" in shape_dict)
    if not is_whole:
        return line
    if cell:
        return line[:cell.start()] + f"| {cell['song']} |"
    links = ", ".join(f"[{name}]({shape_dict[shape]})" for shape, name in SHAPE_DICT.items() if shape in shape_dict)

    return f"| {row['song']} | {row['size']} | {links} |"


def main() -> None:
    """Fill the rows of every page, or name them."""

    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("schedule_path", type=Path)
    parser.add_argument("--do", action="store_true")
    parser.add_argument("--playbook", type=Path, default=Path("design-playbook"))
    arguments = parser.parse_args()
    link_dict = list_links(entry_list=json.loads(arguments.schedule_path.read_text(encoding="utf-8"))["entries"])
    count = 0
    for page_path in sorted(arguments.playbook.rglob("*.md")):
        line_list = page_path.read_text(encoding="utf-8").split("\n")
        new_list = [fill_line(line=line, link_dict=link_dict) for line in line_list]
        for old, new in zip(line_list, new_list):
            if old != new:
                count += 1
                print(f"{page_path.name}: {new}")
        if arguments.do and new_list != line_list:
            page_path.write_text("\n".join(new_list), encoding="utf-8")
    print(f"{count} rows {'filled' if arguments.do else 'to fill'}")


if __name__ == "__main__":
    main()
