"""Writes the YouTube text of sleep videos: what one hears and sees, how to play it, the credits and the disclaimer.

Usage, from the program folder:
  .venv/bin/python scripts/song-videos/write_sleep_texts.py all | <name> [<name> ...]
internal/works/song-visualizer/sleep-video-texts.json says what belongs to each video alone:
  {"rain-and-a-music-box": {"for": "baby" or "adult", "opening": "what one hears, then what one sees", "tag": "#musicbox",
   "music": "Music" or "Music and hum" (left out: no song in it), "own_sound": "rain" (made with our own code, left out: none),
   "moves": "rain and its light" (what moves in the picture), "has_person": true (somebody is seen), "language": "ar" (left out: English)}}
An Arabic video gives "opening", "own_sound" and "moves" in Arabic, and "tags" with all of its hashtags.
It writes internal/works/song-visualizer/youtube/<name>-sleeploop.txt. The line with the length and the fading end is added at the upload.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

LIST_PATH = Path("internal/works/song-visualizer/sleep-video-texts.json")
TEXT_FOLDER = LIST_PATH.parent / "youtube"
ADVICE_DICT = {
    "baby": "Turn the screen dark, set the sound low, and put it a good way from the crib.",
    "adult": "There is no singing. Turn your screen dark, set the sound as low as you like, and let it run.",
}
ARABIC_ADVICE_DICT = {
    "baby": "اخفضوا إضاءة الشاشة، واجعلوا الصوت منخفضًا، وضعوا الجهاز بعيدًا عن سرير الطفل.",
    "adult": "لا غناء في هذا الفيديو. اخفض إضاءة الشاشة، واجعل الصوت منخفضًا كما تحب، ودعه يعمل.",
}


def build_english_text(entry: dict) -> str:
    """Give me the text of a video with an English title."""

    is_baby = entry["for"] == "baby"
    tags = f"#babysleep {entry['tag']} #sleepsounds" if is_baby else "#sleepmusic #spacemusic #ambient"
    music = entry.get("music") if is_baby else "Music"
    credit_list = []
    if music:
        credit_list.append(f"{music}: made with ACE Music V1 Flash, ACE Music (https://acemusic.ai), then {'calmed' if is_baby else 'slowed down and calmed'} for sleep.")
    if "own_sound" in entry:
        credit_list.append(f"Sound: {entry['own_sound']} made with code of our own.")
    credit_list += [f"The picture: drawn with an AI picture model. Its {entry['moves']} {'is' if ' and ' not in entry['moves'] else 'are'} moved with code of our own.",
                    "Narrator voice: none.", "Font: Inter (SIL Open Font License 1.1), in the watermark."]
    made = "The music was made with an AI music model and the picture with an AI picture model." if music else "The picture was made with an AI picture model."
    person = " The sleeping person is invented and shows no real person." if entry.get("has_person") else ""
    credit_text = "\n".join(credit_list)

    return f"{entry['opening']}\n\n{ADVICE_DICT[entry['for']]}\n\n{tags}\n\nCREDITS\n{credit_text}\n\nDISCLAIMER\n{made}{person} The picture shows no real place. This video is made for resting and is no medical advice or treatment.\n"


def build_arabic_text(entry: dict) -> str:
    """Give me the text of a video for the Arabic channel. The line "Narrator voice: none." stays as the upload script looks for it."""

    credit_list = []
    if entry.get("music"):
        credit_list.append("الموسيقى: صُنعت بنموذج ACE Music V1 Flash من ACE Music (https://acemusic.ai)، ثم هُدِّئت لتناسب النوم.")
    if "own_sound" in entry:
        credit_list.append(f"الصوت: {entry['own_sound']}، من برنامج كتبناه بأنفسنا.")
    credit_list += [f"الصورة: رُسمت بنموذج ذكاء اصطناعي للصور، وتتحرك فيها {entry['moves']} ببرنامج كتبناه بأنفسنا.",
                    "المعلّق الصوتي: لا يوجد. Narrator voice: none.", "الخط: Inter (SIL Open Font License 1.1)، في العلامة المائية."]
    made = "صُنعت الموسيقى والصورة بنماذج ذكاء اصطناعي." if entry.get("music") else "صُنعت الصورة بنموذج ذكاء اصطناعي."
    credit_text = "\n".join(credit_list)

    return f"{entry['opening']}\n\n{ARABIC_ADVICE_DICT[entry['for']]}\n\n{entry['tags']}\n\nالمصادر\n{credit_text}\n\nتنويه\n{made} الصورة لا تُظهر مكانًا حقيقيًا. هذا الفيديو للراحة فقط، وليس نصيحة طبية ولا علاجًا.\n"


def main() -> None:
    """Write the texts of the videos that the command names."""

    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("names", nargs="+", metavar="name")
    wanted_list = parser.parse_args().names
    entry_dict = json.loads(LIST_PATH.read_text(encoding="utf-8"))
    for name in entry_dict if wanted_list == ["all"] else wanted_list:
        if name not in entry_dict:
            raise SystemExit(f"STOPPED: {name} is not in {LIST_PATH}")
        entry = entry_dict[name]
        text = build_arabic_text(entry=entry) if entry.get("language") == "ar" else build_english_text(entry=entry)
        (TEXT_FOLDER / f"{name}-sleeploop.txt").write_text(text, encoding="utf-8")
        print(f"TEXT WRITTEN {name}")


if __name__ == "__main__":
    main()
