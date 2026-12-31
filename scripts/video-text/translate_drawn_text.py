"""Write a video's subtitle file (.ass) in another language, and list the sentences a voice has to speak, with their times.

The translations stand in a table (.tsv) whose first row names its columns: `english`, then one column for each language. A row holds the
English text as the subtitle file has it, its line breaks (\\N) included and without its {tags}, and its translation. A text with a
number that runs ("18.4 m ABOVE") needs one row with # for each number ("# m ABOVE"). A text that ends two different sentences gets one row
for each time it comes, in the file's order. A column `<language>_voice` may hold the form a voice
speaks (Arabic with its vowel marks, a number in words); the picture never shows it. A `-` there marks a sign drawn in a spoken style, which
no voice speaks. Shapes and tags stay as they are.

Run from the program folder:
  .venv/bin/python scripts/video-text/translate_drawn_text.py <english.ass> <table.tsv> <language column> <out.ass> <sentences.json>
      --voice-styles Speech[,Caption]
"""
import argparse
import csv
import json
import re
from pathlib import Path

import matplotlib
from PIL import ImageFont

FONT_FILE = Path(matplotlib.get_data_path()) / "fonts" / "ttf" / "DejaVuSans-Bold.ttf"
EVENT_START = "Dialogue:"
TEXT_FIELD = 9                                          # the text is the tenth field of an event and may hold commas
TAG_PATTERN = re.compile(r"\{[^}]*\}")
NUMBER_PATTERN = re.compile(r"\d+(?:[.,]\d+)*")
SHAPE_PATTERN = re.compile(r"\\p[1-9]")
SPACING_PATTERN = re.compile(r"\\fsp-?[\d.]+")
ARABIC_LETTER_PATTERN = re.compile(r"[\u0600-\u06ff]")
RIGHT_TO_LEFT_LIST = ("arabic",)
RIGHT_TO_LEFT_FONT = "DejaVu Sans"
NOT_SPOKEN = "-"
SENTENCE_END_LIST = (".", "?", "!", ":")
ASS_FONT_SHARE = 0.86                                   # DejaVu Sans is drawn at this share of the size an .ass file names
WIDEST_LINE = 1000                                      # in a picture 1080 wide


def read_seconds(ass_time: str) -> float:
    """Give me an .ass time (0:01:02.34) in seconds."""

    hours, minutes, seconds = ass_time.strip().split(":")

    return int(hours) * 3600 + int(minutes) * 60 + float(seconds)


def load_translations(table: Path, language: str) -> dict[str, list[tuple[str, str]]]:
    """Give me each English text of the table with its translation and its spoken form (empty when it has none), once for each of its rows."""

    with table.open(encoding="utf-8", newline="") as lines:
        row_list = list(csv.DictReader(lines, delimiter="\t", quoting=csv.QUOTE_NONE))
    translation_dict = {}
    for row in row_list:
        if not row.get(language):
            raise SystemExit(f"{table}: no {language} text for {row['english']!r}")
        if language not in RIGHT_TO_LEFT_LIST and ARABIC_LETTER_PATTERN.search(row[language]):
            raise SystemExit(f"{table}: the {language} text for {row['english']!r} holds Arabic letters, so a tab is missing in its row")
        translation_dict.setdefault(row["english"], []).append((row[language], row.get(f"{language}_voice") or ""))

    return translation_dict


def write_number(number: str, language: str) -> str:
    """Give me a number the way the language writes it: Turkish has a comma where English has a point."""

    if language == "turkish":
        return number.translate(str.maketrans(".,", ",."))

    return number


def find_translation(english: str,
                     translation_dict: dict[str, list[tuple[str, str]]],
                     seen_count_dict: dict[str, int],
                     language: str) -> tuple[str, str] | None:
    """Give me the translation and the spoken form of a text, by its own row or by the row that holds # for its numbers.

    A text with several rows takes the next one each time it comes, and stays at the last.
    """

    pattern = NUMBER_PATTERN.sub("#", english)
    key = english if english in translation_dict else pattern
    if key not in translation_dict:
        return None

    seen_count = seen_count_dict.get(key, 0)
    seen_count_dict[key] = seen_count + 1
    row_list = translation_dict[key]
    translated, voice_text = row_list[min(seen_count, len(row_list) - 1)]
    if key != english:
        for number in NUMBER_PATTERN.findall(english):
            translated = translated.replace("#", write_number(number=number, language=language), 1)

    return translated, voice_text


def find_font_size(line_text: str, wanted_size: float) -> float:
    """Give me the largest size up to the wanted one at which each line of a text fits the picture's width."""

    size = wanted_size
    for line in line_text.split("\\N"):
        font = ImageFont.truetype(str(FONT_FILE), 100)
        width = font.getlength(line) * wanted_size * ASS_FONT_SHARE / 100
        if width > WIDEST_LINE:
            size = min(size, wanted_size * WIDEST_LINE / width)

    return size


def make_style_right_to_left(style_line: str) -> str:
    """Give me a style for a language written from the right: a font that holds its letters, no space between them, and the text's own direction."""

    field_list = style_line.split(",")
    if field_list[1].strip() != RIGHT_TO_LEFT_FONT:
        field_list[1] = RIGHT_TO_LEFT_FONT
        field_list[7] = "-1"    # Bold: a font such as Fira Sans SemiBold carries its weight in its name
    field_list[13] = "0"        # Spacing: any other value tears joined letters apart
    field_list[22] = "-1"       # Encoding: -1 takes the direction from the text, so a full stop stands at the left end

    return ",".join(field_list)


def translate_event_text(text: str,
                         translated: str,
                         style_size: float) -> str:
    """Put a translation into an event's text and keep the tags that stand before the words."""

    first_tags = TAG_PATTERN.match(text)
    tags = first_tags.group(0) if first_tags else ""
    size_tag = re.search(r"\\fs(\d+(?:\.\d+)?)", tags)
    wanted_size = float(size_tag.group(1)) if size_tag else style_size
    size = find_font_size(line_text=translated, wanted_size=wanted_size)
    if size < wanted_size:
        translated = f"{{\\fs{size:.0f}}}{translated}"

    return tags + translated


def build_sentences(spoken_list: list[dict], end_second: float) -> list[dict]:
    """Join the subtitles of one sentence, and give each sentence the time until the next one starts."""

    sentence_list = []
    open_sentence = None
    for spoken in sorted(spoken_list, key=lambda spoken: spoken["start"]):
        if open_sentence is None:
            open_sentence = {"start": spoken["start"], "end": spoken["end"], "english": [], "text": [], "subtitles": []}
        open_sentence["subtitles"].append(spoken["subtitle"])
        open_sentence["english"].append(spoken["english"].replace("\\N", " "))
        open_sentence["text"].append(spoken["text"].replace("\\N", " "))
        open_sentence["end"] = spoken["end"]
        is_end = spoken["english"].rstrip('"”’').endswith(SENTENCE_END_LIST) or spoken["text"].endswith(SENTENCE_END_LIST)
        if is_end:
            sentence_list.append(open_sentence)
            open_sentence = None
    if open_sentence:
        sentence_list.append(open_sentence)

    for index, sentence in enumerate(sentence_list):
        is_last = index == len(sentence_list) - 1
        sentence["next_start"] = end_second if is_last else sentence_list[index + 1]["start"]
        sentence["english"] = " ".join(sentence["english"])
        sentence["text"] = " ".join(sentence["text"])

    return sentence_list


def translate_subtitles(english_file: Path,
                        table: Path,
                        language: str,
                        voice_style_list: list[str]) -> tuple[str, list[dict]]:
    """Give me the subtitle file in the language, and the sentences to speak."""

    translation_dict = load_translations(table=table, language=language)
    seen_count_dict = {}
    style_size_dict = {}
    line_list = []
    spoken_list = []
    missing_list = []
    last_end = 0.0
    for line in english_file.read_text(encoding="utf-8-sig").splitlines():
        if line.startswith("Style:"):
            field_list = line.removeprefix("Style:").split(",")
            style_size_dict[field_list[0].strip()] = float(field_list[2])
            if language in RIGHT_TO_LEFT_LIST:
                line = make_style_right_to_left(style_line=line)
        if not line.startswith(EVENT_START):
            line_list.append(line)
            continue

        # 1. Read the event; a shape stays as it is.
        field_list = line.split(",", TEXT_FIELD)
        start, end, style, text = field_list[1], field_list[2], field_list[3].strip(), field_list[TEXT_FIELD]
        last_end = max(last_end, read_seconds(end))
        if SHAPE_PATTERN.search(text):
            line_list.append(line)
            continue

        # 2. Translate its words.
        english = TAG_PATTERN.sub("", text).strip()
        found = find_translation(english=english,
                                 translation_dict=translation_dict,
                                 seen_count_dict=seen_count_dict,
                                 language=language)
        if found is None:
            if NUMBER_PATTERN.sub("#", english) not in missing_list:
                missing_list.append(NUMBER_PATTERN.sub("#", english))
            continue
        translated, voice_text = found
        field_list[TEXT_FIELD] = translate_event_text(text=text,
                                                      translated=translated,
                                                      style_size=style_size_dict[style])
        if language in RIGHT_TO_LEFT_LIST:
            field_list[TEXT_FIELD] = SPACING_PATTERN.sub("", field_list[TEXT_FIELD])
        line_list.append(",".join(field_list))
        if style in voice_style_list and voice_text != NOT_SPOKEN:
            spoken = voice_text or translated
            spoken_list.append({"start": read_seconds(start),
                                "end": read_seconds(end),
                                "english": english,
                                "text": spoken,
                                "subtitle": {"line": len(line_list) - 1, "letters": len(translated)}})

    if missing_list:
        raise SystemExit(f"{table} has no row for:\n" + "\n".join(missing_list))

    return "\n".join(line_list) + "\n", build_sentences(spoken_list=spoken_list, end_second=last_end)


def main() -> None:
    """Read the command line and write both files."""

    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("english_file", type=Path)
    parser.add_argument("table", type=Path)
    parser.add_argument("language", help="the table's column: turkish or arabic")
    parser.add_argument("out", type=Path)
    parser.add_argument("sentences", type=Path)
    parser.add_argument("--voice-styles", required=True, help="the styles whose texts the voice speaks, with commas between them")
    arguments = parser.parse_args()

    subtitles, sentence_list = translate_subtitles(english_file=arguments.english_file,
                                                   table=arguments.table,
                                                   language=arguments.language,
                                                   voice_style_list=arguments.voice_styles.split(","))
    arguments.out.write_text(subtitles, encoding="utf-8")
    arguments.sentences.write_text(json.dumps(sentence_list, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{arguments.out}: {len(sentence_list)} sentences to speak")


if __name__ == "__main__":
    main()
