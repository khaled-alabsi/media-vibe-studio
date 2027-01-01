"""Says whether a song's video needs the text watermark MVS: not when its picture shows the artist's name, PJ ABSI, already.

Usage, from the program folder:
  .venv/bin/python scripts/song-videos/song_watermark.py needed <effect>
      Prints no when the picture's code in mvs-sp draws the name, and yes when it draws it nowhere.
  .venv/bin/python scripts/song-videos/song_watermark.py text <effect> <text file>
      Prints a video's upload text; without the credit of the watermark's font when the video gets no watermark.
"""

import argparse
import re
from pathlib import Path

VISUALIZER_FOLDER = Path.home() / "projects" / "mvs-sp" / "song_visualizer"
ARTIST_NAME = "PJ ABSI"
IMPORT_PATTERN = re.compile(r"""(?:from|import)\s*\(?\s*["'](\.[^"']+)["']""")
COMMENT_PATTERN = re.compile(r"/\*.*?\*/|(?<![:\"'])//[^\n]*", flags=re.DOTALL)  # the lookbehind leaves an address such as https:// alone


def is_watermark_needed(effect_name: str,
                        visualizer_folder: Path = VISUALIZER_FOLDER) -> bool:
    """Tell me whether the video gets the watermark: yes only when no file of its picture draws the artist's name."""

    scene_path = visualizer_folder / "scenes" / f"{effect_name}.js"
    if not scene_path.is_file():
        raise FileNotFoundError(f"there is no picture {effect_name}: {scene_path} is missing")

    waiting_list, seen_set = [scene_path.resolve()], set()
    while waiting_list:
        file_path = waiting_list.pop()
        if file_path in seen_set or not file_path.is_file():
            continue
        seen_set.add(file_path)
        code = COMMENT_PATTERN.sub("", file_path.read_text(encoding="utf-8"))
        if ARTIST_NAME in code or all(f'"{word}"' in code for word in ARTIST_NAME.split()):  # in one line, or a word on each line
            return False
        waiting_list += [(file_path.parent / import_path).resolve() for import_path in IMPORT_PATTERN.findall(code)]

    return True


def remove_watermark_credit(text: str) -> str:
    """Give me an upload text without the credit of the watermark's font."""

    text = re.sub(r" ?Inter \([^)]*\), in the watermark[.;]", "", text)

    return re.sub(r"^Fonts:[ \t]*\n", "", text, flags=re.MULTILINE)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("action", choices=["needed", "text"])
    parser.add_argument("effect")
    parser.add_argument("text_path", nargs="?", type=Path)
    options = parser.parse_args()

    is_needed = is_watermark_needed(effect_name=options.effect)
    if options.action == "needed":
        print("yes" if is_needed else "no")
        return
    if options.text_path is None:
        parser.error("text needs the text file")
    text = options.text_path.read_text(encoding="utf-8")
    print(text if is_needed else remove_watermark_credit(text=text), end="")


if __name__ == "__main__":
    main()
