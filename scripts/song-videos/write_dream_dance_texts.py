"""Writes the three upload texts of a dream dance (YouTube long, YouTube Short, TikTok).

Usage, from the program folder:
  .venv/bin/python scripts/song-videos/write_dream_dance_texts.py <song> [<song> ...]
internal/works/song-visualizer/dream-dance-texts.json says what belongs to each film alone; the credits and the disclaimer are the same for every film:
  {"ink-river": {"title": "Ink River", "kind": "a quiet psychedelic rock song", "beat": "what one hears", "story": "what one sees, in full sentences",
   "tiktok": "a young woman dances ... (or: two young women dance ...), in one line without a full stop", "near": "what the close views show", "world": "what is animated, with a capital",
   "dancer_count": 2 (only when two or three dance), "quote": ["line", "line"], "chapters": [["", "The first one, at 0:00"], ["river", "one that begins at the scene's time `river`"]]}}
A chapter takes its time from the list AT of the film's scene in ~/projects/mvs-sp, so change the scene and write the texts again.
It writes into internal/works/song-visualizer/youtube/: <song>-<effect>.txt, -short.txt and -tiktok.txt. The upload scripts add the words on working music by themselves.
"""

from __future__ import annotations

import argparse
import json
import re

import write_sport_film_texts as sport_film_texts

CAPTION_OPENING_LIST = ["a young woman dances", "two young women dance", "three young women dance"]     # TikTok's dancing videos are found by these words
COUNT_WORD_DICT = {2: "two", 3: "three"}
CREDITS = """CREDITS
Song, music and singing voices: made with ACE Music V1 Flash, ACE Music (https://acemusic.ai). Lyrics written for this song.
{dancer} and the close views of {near}: drawn with an AI picture model and set in motion with an AI video model.
{world}: animated with three.js (MIT), every move worked out from the song itself.
Narrator voice: none.
Fonts: Georgia (Microsoft), in the artist's name.

DISCLAIMER
The song was made with an AI music model, the {people} with AI picture and video models. {invented}, and the picture shows no real brand, place or event. The song, the lyrics and the pictures were made for this channel."""
TIKTOK_CREDITS = ("The song was made with an AI music model (ACE Music), the {people} with AI models. "
                  "All music, picture and font credits are in the description of this video on our YouTube channel.")


def _load_turns(effect: str) -> dict[str, float]:
    """Give me the seconds at which the parts of the film's song begin, by the names its scene gives them."""

    scene = (sport_film_texts.VISUALIZER / "scenes" / f"{effect}.js").read_text(encoding="utf-8")
    time_list = re.search(r"^const AT = \{(.*?)\};", scene, re.MULTILINE | re.DOTALL)
    if time_list is None:
        raise SystemExit(f"{effect}: its scene has no list `const AT = {{...}};`")

    return {name: float(second) for name, second in re.findall(r"(\w+): (\d+(?:\.\d+)?)", time_list.group(1))}


def build_texts(name: str,
                text_dict: dict,
                turn_dict: dict[str, float]) -> dict[str, str]:
    """Give me the three upload texts of this film, by the names of their files."""

    title, kind, tiktok = text_dict["title"], text_dict["kind"], text_dict["tiktok"]
    if not tiktok.startswith(tuple(CAPTION_OPENING_LIST)):
        raise SystemExit(f"{name}: the line for TikTok must begin with one of these: {', '.join(CAPTION_OPENING_LIST)}")

    dancer_count = text_dict.get("dancer_count", 1)
    if dancer_count > 1:
        dancer, people, invented = f"The {COUNT_WORD_DICT[dancer_count]} dancers", "dancers and their dances", "The dancers are invented and show no real person"
    else:
        dancer, people, invented = "The dancer", "dancer and her dances", "The dancer is invented and shows no real person"
    credit_text = CREDITS.format(dancer=dancer, near=text_dict["near"], world=text_dict["world"], people=people, invented=invented)
    caption_credits = TIKTOK_CREDITS.format(people=people)

    opening = f"{title} is {kind} by PJ ABSI: {text_dict['beat']}. {text_dict['story']}"
    quote = '"' + "\n".join(text_dict["quote"]) + '"'
    chapters = sport_film_texts.build_chapters(chapter_list=text_dict["chapters"], turn_dict=turn_dict, effect=name)
    kind_name = re.sub(r"^an? ", "", kind)

    return {
        f"{name}.txt": f"{opening}\n\n{quote}\n\n{chapters}\n\n#psychedelicrock #dance #musicvideo\n\n{credit_text}\n",
        f"{name}-short.txt": f"{opening}\n\n{quote}\n\n#psychedelicrock #dance #musicvisualizer\n\n{credit_text}\n",
        f"{name}-tiktok.txt": f"{title} by PJ ABSI: {tiktok}. {kind_name[0].upper()}{kind_name[1:]}. {caption_credits} #psychedelicrock #dance #workmusic #focusmusic\n",
    }


def write_texts(song: str,
                text_dict: dict) -> None:
    """Write the three upload texts of this song's film."""

    film_list = json.loads((sport_film_texts.LIST_FOLDER / "sport-style" / f"{song}.json").read_text(encoding="utf-8"))
    effect = film_list["pack"]["effect"]
    content_dict = build_texts(name=f"{song}-{effect}", text_dict=text_dict, turn_dict=_load_turns(effect))
    for file_name, content in content_dict.items():
        (sport_film_texts.TEXT_FOLDER / file_name).write_text(content, encoding="utf-8")
    print(f"WRITTEN {song}-{effect}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("songs", nargs="+")
    film_dict = json.loads((sport_film_texts.LIST_FOLDER / "dream-dance-texts.json").read_text(encoding="utf-8"))
    for one_song in parser.parse_args().songs:
        write_texts(song=one_song, text_dict=film_dict[one_song])
