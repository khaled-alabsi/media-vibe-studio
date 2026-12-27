"""Writes the three upload texts of a sport film (YouTube long, YouTube Short, TikTok).

Usage, from the program folder:
  .venv/bin/python scripts/song-videos/write_sport_film_texts.py <song> [<song> ...]
internal/works/song-visualizer/sport-film-texts.json says what belongs to each film alone; the credits and the disclaimer are the same for every film:
  {"phone-died": {"title": "Phone Died", "kind": "phonk for running without a map", "beat": "what one hears", "story": "what one sees, in full sentences",
   "short": "what one sees, in one line without a capital and without a full stop", "person": "runner", "lights": "the lanterns", "quote": ["line", "line"],
   "tag": "#phonk", "chapters": [["", "The first one, at 0:00"], ["drop1", "one that begins at the plan's turn drop1"]]}}
Its part "pictures" names who drew them: "h3-image" (also without this part) is MiniMax H3-Image, "zimage" Z-Image Turbo with FLUX.2 klein for the places,
"zimage, h3-image" the same with some pictures drawn again by MiniMax H3-Image.
Its part "list" names its picture list when that is not called like the song.
A chapter takes its time from the film's plan in ~/projects/mvs-sp, so change the plan and write the texts again.
It writes into internal/works/song-visualizer/youtube/: <song>-<effect>.txt, -short.txt and -tiktok.txt
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

VISUALIZER = Path.home() / "projects/mvs-sp/song_visualizer"                  # where the film plans live
LIST_FOLDER = Path("internal/works/song-visualizer")                          # where the songs' picture lists and the films' own words are
TEXT_FOLDER = LIST_FOLDER / "youtube"                                         # where the upload scripts read the texts
SHORTEST_CHAPTER_S = 10                                                       # YouTube shows no chapters when one of them is shorter
LEAST_CHAPTERS = 3                                                            # nor when there are fewer than three
CREDITS = """CREDITS
Song, music and singing voices: made with ACE Music V1 Flash, ACE Music (https://acemusic.ai). Lyrics written for this song.
{pictures}
Short moving scenes: made from these pictures with MiniMax H3, MiniMax (MiniMax H3 Community License Agreement), sped up with the 8-step add-on by LightX2V. Powered by MiniMax H3.
Photos enlarged with 4xNomos8kDAT by Philip Hofmann, CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/).
Camera, light, dust and {lights}: animated with three.js (MIT), every move worked out from the song itself.
Narrator voice: none.
Fonts: Inter (SIL Open Font License 1.1), in the watermark.

DISCLAIMER
The song was made with an AI music model, the pictures and the moving scenes with AI picture and video models. The {person} is invented and shows no real person, and the picture shows no real brand, place or event. The song, the lyrics and the pictures were made for this channel."""
PICTURE_CREDIT_DICT = {                                                       # who drew the film's pictures: the credit line and the names TikTok's caption gives
    "h3-image": ("The {person} and the empty places: drawn with MiniMax H3-Image, MiniMax (MiniMax-H3-Image Community License Agreement). Powered by MiniMax-H3-Image.",
                 "MiniMax H3-Image"),
    "zimage": ("The {person}: drawn with Z-Image Turbo, Tongyi-MAI (Apache License 2.0). The empty places: drawn with FLUX.2 klein 4B, Black Forest Labs (Apache License 2.0).",
               "Z-Image Turbo, FLUX.2 klein"),
    "zimage, h3-image": ("The {person}: drawn with Z-Image Turbo, Tongyi-MAI (Apache License 2.0), and in some pictures drawn again with MiniMax H3-Image, MiniMax "
                         "(MiniMax-H3-Image Community License Agreement). Powered by MiniMax-H3-Image. "
                         "The empty places: drawn with FLUX.2 klein 4B, Black Forest Labs (Apache License 2.0).",
                         "Z-Image Turbo, MiniMax H3-Image, FLUX.2 klein"),
}
TIKTOK_CREDITS = ("The song was made with an AI music model (ACE Music), the pictures and moving scenes with AI models ({models}, MiniMax H3). "
                  "All music, picture and font credits are in the description of this video on our YouTube channel.")


def _load_turns(effect: str) -> dict[str, float]:
    """Give me the seconds at which the parts of the film's song begin, by the names its plan gives them."""

    plan = (VISUALIZER / "scenes" / f"{effect}.js").read_text(encoding="utf-8")
    turn_list = re.findall(r"\b([a-z]\w*): (\d+\.\d+)(?=[,}])", plan[plan.index("const at = "):plan.index("fill(0,")])

    return {name: float(second) for name, second in turn_list}


def _build_chapters(chapter_list: list[list[str]],
                    turn_dict: dict[str, float],
                    effect: str) -> str:
    """Give me the lines YouTube reads as chapters."""

    second_list = [int(turn_dict[turn]) if turn else 0 for turn, _ in chapter_list]
    gap_list = [later - earlier for earlier, later in zip(second_list, second_list[1:])]
    if second_list[0] != 0 or len(second_list) < LEAST_CHAPTERS or min(gap_list) < SHORTEST_CHAPTER_S:
        raise SystemExit(f"{effect}: the chapters must begin at 0:00, be {LEAST_CHAPTERS} or more and last {SHORTEST_CHAPTER_S} s each: {second_list}")

    return "\n".join(f"{second // 60}:{second % 60:02d} {name}" for second, (_, name) in zip(second_list, chapter_list))


def write_texts(song: str,
                text_dict: dict) -> None:
    """Write the three upload texts of this song's film."""

    list_name = text_dict.get("list", song)
    effect = json.loads((LIST_FOLDER / "sport-style" / f"{list_name}.json").read_text(encoding="utf-8"))["pack"]["effect"]
    title, kind, short = text_dict["title"], text_dict["kind"], text_dict["short"]
    quote = '"' + "\n".join(text_dict["quote"]) + '"'
    tags = f"{text_dict['tag']} #workoutmusic #musicvisualizer"
    opening = f"{title} is {kind} by PJ ABSI: {text_dict['beat']}."
    picture_credit, picture_models = PICTURE_CREDIT_DICT[text_dict.get("pictures", "h3-image")]
    picture_credit = picture_credit.format(person=text_dict["person"])
    ending = f"{tags}\n\n{CREDITS.format(pictures=picture_credit, person=text_dict['person'], lights=text_dict['lights'])}\n"
    chapters = _build_chapters(chapter_list=text_dict["chapters"], turn_dict=_load_turns(effect), effect=effect)

    name = f"{song}-{effect}"
    content_dict = {
        f"{name}.txt": f"{opening} {text_dict['story']}\n\n{quote}\n\n{chapters}\n\n{ending}",
        f"{name}-short.txt": f"{opening} {short[0].upper()}{short[1:]}.\n\n{quote}\n\n{ending}",
        f"{name}-tiktok.txt": f"{title} by PJ ABSI: {short}. {kind[0].upper()}{kind[1:]}. {TIKTOK_CREDITS.format(models=picture_models)} {tags}\n",
    }
    for file_name, content in content_dict.items():
        (TEXT_FOLDER / file_name).write_text(content, encoding="utf-8")
    print(f"WRITTEN {name}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("songs", nargs="+")
    film_dict = json.loads((LIST_FOLDER / "sport-film-texts.json").read_text(encoding="utf-8"))
    for one_song in parser.parse_args().songs:
        write_texts(song=one_song, text_dict=film_dict[one_song])
