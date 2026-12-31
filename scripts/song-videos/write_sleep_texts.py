"""Writes the YouTube text of sleep videos: what one hears and sees, how to play it, the credits and the disclaimer.

Usage, from the program folder:
  .venv/bin/python scripts/song-videos/write_sleep_texts.py all | <name> [<name> ...]
internal/works/song-visualizer/sleep-video-texts.json says what belongs to each video alone:
  {"rain-and-a-music-box": {"for": "baby" or "adult", "opening": "what one hears, then what one sees", "tag": "#musicbox",
   "music": "Music" or "Music and hum" (left out: no song in it), "own_sound": "rain" (made with our own code, left out: none),
   "moves": "rain and its light" (what moves in the picture), "has_person": true (somebody is seen), "language": "ar" or "tr" (left out: English)}}
An Arabic or Turkish video gives "opening", "own_sound" and "moves" in its language, "tags" with all of its hashtags, and "title", its whole title on YouTube.
  .venv/bin/python scripts/song-videos/write_sleep_texts.py --show channel|language|title|tags|playlist|playlist-text|kids <name>
      Prints what the upload of such a video needs beside its text (upload_translated_sleep_video.sh); kids is yes or no.
Without --show it writes internal/works/song-visualizer/youtube/<name>-sleeploop.txt. The line with the length and the fading end is added at the upload.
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
ARABIC_LENGTH_LINE = "مدة الفيديو خمس ساعات، والصوت هادئ من أوله إلى آخره بلا مفاجآت، ويخفت شيئًا فشيئًا في آخر 90 ثانية."
ARABIC_UPLOAD_DICT = {
    "baby": {"tags": "نوم الأطفال, موسيقى نوم الأطفال, تهويدة, موسيقى هادئة للأطفال, أصوات للنوم, نوم الرضع, 5 ساعات نوم",
             "playlist": "موسيقى وأصوات لنوم الأطفال: 5 ساعات",
             "playlist-text": "موسيقى هادئة وأصوات ناعمة لنوم الأطفال، كل فيديو خمس ساعات.",
             "kids": "yes"},
    "adult": {"tags": "موسيقى للنوم, موسيقى هادئة, نوم عميق, موسيقى الفضاء, استرخاء, أصوات للنوم, 5 ساعات نوم",
              "playlist": "موسيقى هادئة للنوم: 5 ساعات",
              "playlist-text": "موسيقى هادئة وبطيئة لنوم الكبار، كل فيديو خمس ساعات.",
              "kids": "no"},
}
TURKISH_ADVICE_DICT = {
    "baby": "Ekranı karartın, sesi kısın ve cihazı bebeğin yatağından uzağa koyun.",
    "adult": "Bu videoda şarkı sözü yok. Ekranı karart, sesi istediğin kadar kıs ve bırak çalsın.",
}
TURKISH_LENGTH_LINE = "Video beş saat sürer. Ses baştan sona sakindir, birden yükselmez ve son 90 saniyede yavaş yavaş kısılır."
TURKISH_UPLOAD_DICT = {
    "baby": {"tags": "bebek uyku müziği, ninni, bebek uyutan müzik, sakin müzik, uyku sesleri, beyaz gürültü, 5 saat uyku",
             "playlist": "Bebekler için uyku müziği ve sesleri: 5 saat",
             "playlist-text": "Bebeklerin uykusu için sakin müzikler ve yumuşak sesler. Her video beş saat.",
             "kids": "yes"},
    "adult": {"tags": "uyku müziği, derin uyku müziği, sakin müzik, uzay müziği, rahatlatıcı müzik, uyku sesleri, 5 saat uyku",
              "playlist": "Sakin uyku müziği: 5 saat",
              "playlist-text": "Yetişkinlerin uykusu için sakin ve yavaş müzikler. Her video beş saat.",
              "kids": "no"},
}
UPLOAD_DICT = {
    "ar": {"channel": "arabic-atlas", **ARABIC_UPLOAD_DICT},
    "tr": {"channel": "media-vibe-studios-tr", **TURKISH_UPLOAD_DICT},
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
    """Give me the text of a video for the Arabic channel. "Narrator voice: none.", CREDITS and DISCLAIMER stay, as the upload script looks for them."""

    credit_list = []
    if entry.get("music"):
        credit_list.append("الموسيقى: صُنعت بنموذج ACE Music V1 Flash من ACE Music (https://acemusic.ai)، ثم هُدِّئت لتناسب النوم.")
    if "own_sound" in entry:
        credit_list.append(f"الصوت: {entry['own_sound']}، من برنامج كتبناه بأنفسنا.")
    credit_list += [f"الصورة: رُسمت بنموذج ذكاء اصطناعي للصور، وتتحرك فيها {entry['moves']} ببرنامج كتبناه بأنفسنا.",
                    "المعلّق الصوتي: لا يوجد. Narrator voice: none.", "الخط: Inter (SIL Open Font License 1.1)، في العلامة المائية."]
    made = "صُنعت الموسيقى والصورة بنماذج ذكاء اصطناعي." if entry.get("music") else "صُنعت الصورة بنموذج ذكاء اصطناعي."
    credit_text = "\n".join(credit_list)

    return f"{entry['opening']}\n\n{ARABIC_LENGTH_LINE}\n\n{ARABIC_ADVICE_DICT[entry['for']]}\n\n{entry['tags']}\n\nCREDITS المصادر\n{credit_text}\n\nDISCLAIMER تنويه\n{made} الصورة لا تُظهر مكانًا حقيقيًا. هذا الفيديو للراحة فقط، وليس نصيحة طبية ولا علاجًا.\n"


def build_turkish_text(entry: dict) -> str:
    """Give me the text of a video for the Turkish channel. "Narrator voice: none.", CREDITS and DISCLAIMER stay, as the upload script looks for them."""

    credit_list = []
    if entry.get("music"):
        credit_list.append("Müzik: ACE Music (https://acemusic.ai) firmasının ACE Music V1 Flash modeliyle yapıldı, sonra uyku için sakinleştirildi.")
    if "own_sound" in entry:
        credit_list.append(f"Ses: {entry['own_sound']}, kendi yazdığımız programla yapıldı.")
    credit_list += [f"Resim: bir yapay zekâ resim modeliyle çizildi. Resimde hareket edenler ({entry['moves']}) kendi yazdığımız programla hareket eder.",
                    "Anlatıcı sesi: yok. Narrator voice: none.", "Yazı tipi: Inter (SIL Open Font License 1.1), filigranda."]
    made = "Müzik ve resim yapay zekâ modelleriyle yapıldı." if entry.get("music") else "Resim bir yapay zekâ modeliyle yapıldı."
    credit_text = "\n".join(credit_list)

    return f"{entry['opening']}\n\n{TURKISH_LENGTH_LINE}\n\n{TURKISH_ADVICE_DICT[entry['for']]}\n\n{entry['tags']}\n\nCREDITS Kaynaklar\n{credit_text}\n\nDISCLAIMER Not\n{made} Resim gerçek bir yeri göstermez. Bu video yalnızca dinlenmek içindir, tıbbi öneri ya da tedavi değildir.\n"


TEXT_BUILDER_DICT = {"en": build_english_text, "ar": build_arabic_text, "tr": build_turkish_text}


def build_text(entry: dict) -> str:
    """Give me the text of a video in its own language."""

    return TEXT_BUILDER_DICT[entry.get("language", "en")](entry=entry)


def find_upload_word(name: str,
                     entry: dict,
                     wanted: str) -> str:
    """Give me the channel, language, title, tags, playlist, playlist-text or kids of an Arabic or Turkish video, and refuse a video in another language."""

    language = entry.get("language")
    if language not in UPLOAD_DICT:
        raise SystemExit(f"STOPPED: {name} is no Arabic or Turkish video")
    if wanted == "title" and not entry.get("title"):
        raise SystemExit(f"STOPPED: {name} has no title")
    if wanted in ("language", "title"):
        return entry[wanted]
    if wanted == "channel":
        return UPLOAD_DICT[language]["channel"]

    return UPLOAD_DICT[language][entry["for"]][wanted]


def main() -> None:
    """Write the texts of the videos that the command names, or show one thing of them."""

    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("names", nargs="+", metavar="name")
    parser.add_argument("--show", choices=["channel", "language", "title", "tags", "playlist", "playlist-text", "kids"])
    options = parser.parse_args()
    entry_dict = json.loads(LIST_PATH.read_text(encoding="utf-8"))
    for name in entry_dict if options.names == ["all"] else options.names:
        if name not in entry_dict:
            raise SystemExit(f"STOPPED: {name} is not in {LIST_PATH}")
        entry = entry_dict[name]
        if options.show:
            print(find_upload_word(name=name, entry=entry, wanted=options.show))
            continue
        text = build_text(entry=entry)
        (TEXT_FOLDER / f"{name}-sleeploop.txt").write_text(text, encoding="utf-8")
        print(f"TEXT WRITTEN {name}")


if __name__ == "__main__":
    main()
