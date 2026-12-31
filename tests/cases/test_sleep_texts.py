"""The YouTube text of a sleep video names what is in it and nothing else, in English and in Arabic."""

import sys
from pathlib import Path

from support import harness

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts" / "song-videos"))

import write_sleep_texts


def test_a_noise_alone_names_no_music():
    text = write_sleep_texts.build_english_text(entry={"for": "baby", "opening": "Soft rain.", "tag": "#rainsounds", "own_sound": "rain", "moves": "rain and its light"})
    harness.check("the sound's line is there", "Sound: rain made with code of our own." in text, text)
    harness.check("no music model is named", "ACE Music" not in text and "AI music model" not in text, text)
    harness.check("the narrator's line is there", "Narrator voice: none." in text, text)


def test_one_moving_thing_is_named_in_the_singular():
    text = write_sleep_texts.build_english_text(entry={"for": "baby", "opening": "A piano.", "tag": "#lullaby", "music": "Music", "moves": "light"})
    harness.check("one thing is moved", "Its light is moved" in text, text)


def test_a_sleeping_person_is_called_invented_only_when_one_is_seen():
    entry = {"for": "adult", "opening": "An organ.", "moves": "stars and its light"}
    harness.check("nobody is named", "invented" not in write_sleep_texts.build_english_text(entry=entry), "")
    harness.check("the sleeper is named", "invented" in write_sleep_texts.build_english_text(entry={**entry, "has_person": True}), "")


def test_the_arabic_text_keeps_the_line_the_upload_looks_for():
    text = write_sleep_texts.build_arabic_text(entry={"for": "baby", "opening": "بيانو هادئ.", "tags": "#نوم_الأطفال", "music": "Music", "own_sound": "أمواج", "moves": "النجوم والضوء"})
    harness.check("the narrator's line is there", "Narrator voice: none." in text, text)
    harness.check("music and sound are both named", "ACE Music" in text and "أمواج" in text, text)
    harness.check("the credits' line begins with the word the upload looks for", "\nCREDITS " in text, text)
    harness.check("the upload adds no English disclaimer behind the Arabic one", "DISCLAIMER" in text, text)


def test_the_turkish_text_keeps_the_line_the_upload_looks_for():
    entry = {"for": "adult", "language": "tr", "opening": "Yavaş bir org.", "tags": "#uykumüziği", "music": "Music", "own_sound": "dalga sesi", "moves": "yıldızlar ve ışık"}
    text = write_sleep_texts.build_text(entry=entry)
    harness.check("the narrator's line is there", "Narrator voice: none." in text, text)
    harness.check("music and sound are both named", "ACE Music" in text and "dalga sesi" in text, text)
    harness.check("the credits and the disclaimer begin with the words the upload looks for", "\nCREDITS " in text and "\nDISCLAIMER " in text, text)
    harness.check("it is Turkish, not English", "Turn your screen dark" not in text and "beş saat" in text, text)


def test_each_language_goes_to_its_own_channel():
    for language, channel in (("ar", "arabic-atlas"), ("tr", "media-vibe-studios-tr")):
        entry = {"for": "baby", "language": language, "title": "x"}
        shown_dict = {wanted: write_sleep_texts.find_upload_word(name="x", entry=entry, wanted=wanted) for wanted in ("channel", "language", "tags", "playlist", "playlist-text", "kids")}
        harness.check(f"{language} goes to {channel}", shown_dict["channel"] == channel and shown_dict["language"] == language, str(shown_dict))
        harness.check("a baby's video is made for children, and nothing is empty", shown_dict["kids"] == "yes" and all(shown_dict.values()), str(shown_dict))


def test_the_upload_words_belong_to_an_arabic_video_alone():
    baby = {"for": "baby", "language": "ar", "title": "قمر الواحة: 5 ساعات بيانو هادئ لنوم الأطفال"}
    shown_dict = {wanted: write_sleep_texts.find_upload_word(name="x", entry=baby, wanted=wanted) for wanted in ("title", "tags", "playlist", "playlist-text", "kids")}
    harness.check("the title is the video's own", shown_dict["title"] == baby["title"], str(shown_dict))
    harness.check("a baby's video is made for children", shown_dict["kids"] == "yes", str(shown_dict))
    harness.check("nothing is empty", all(shown_dict.values()), str(shown_dict))
    harness.check("an adult's video is not made for children", write_sleep_texts.find_upload_word(name="x", entry={**baby, "for": "adult"}, wanted="kids") == "no", "")
    for entry, reason in (({"for": "baby", "title": "Rain"}, "no Arabic or Turkish video"), ({"for": "baby", "language": "ar"}, "no title")):
        try:
            write_sleep_texts.find_upload_word(name="x", entry=entry, wanted="title")
            refusal = ""
        except SystemExit as stop:
            refusal = str(stop)
        harness.check(f"refused: {reason}", reason in refusal, refusal)
