"""A subtitle file in another language keeps its places and times, and its letters can be drawn in that language."""

import importlib.util
import tempfile
from pathlib import Path

from support import harness

SCRIPT_PATH = Path(__file__).resolve().parents[2] / "scripts" / "video-text" / "translate_drawn_text.py"
STYLE = "Style: {name},{font},57.6,&H00F5F6F2,&H00F5F6F2,&H00201A14,&H80201A14,{bold},0,0,0,100,100,2,0,1,3,2,5,60,60,0,1"


def _load_script():
    """Give me the script as a module."""

    spec = importlib.util.spec_from_file_location("translate_drawn_text_under_test", SCRIPT_PATH)
    script = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(script)

    return script


def _translate(language: str) -> tuple[list[str], list[dict]]:
    """Give me the lines of a small subtitle file in the language, and its sentences."""

    script = _load_script()
    folder = Path(tempfile.mkdtemp())
    line_list = [STYLE.format(name="Caption", font="Fira Sans SemiBold", bold="0"),
                 STYLE.format(name="Speech", font="DejaVu Sans", bold="0"),
                 r"Dialogue: 0,0:00:53.23,0:00:54.93,Caption,,0,0,0,,{\pos(512,1450)}The rails go up."]
    (folder / "english.ass").write_text("\n".join(line_list), encoding="utf-8")
    (folder / "table.tsv").write_text("english\tturkish\tarabic\tarabic_voice\nThe rails go up.\tRaylar yükseliyor.\tالقضيبان يرتفعان.\tالْقَضِيبَانِ يَرْتَفِعَانْ.\n",
                                      encoding="utf-8")
    subtitles, sentence_list = script.translate_subtitles(english_file=folder / "english.ass",
                                                          table=folder / "table.tsv",
                                                          language=language,
                                                          voice_style_list=["Caption"])

    return subtitles.splitlines(), sentence_list


def test_arabic_words_take_a_font_that_holds_arabic_letters():
    line_list, sentence_list = _translate("arabic")
    caption_field_list, speech_field_list = line_list[0].split(","), line_list[1].split(",")

    harness.check("the font is DejaVu Sans, bold", (caption_field_list[1], caption_field_list[7]) == ("DejaVu Sans", "-1"), line_list[0])
    harness.check("a style that has this font keeps its weight", (speech_field_list[1], speech_field_list[7]) == ("DejaVu Sans", "0"), line_list[1])
    harness.check("no space tears the letters apart", caption_field_list[13] == "0", line_list[0])
    harness.check("the picture shows the words without vowel marks", line_list[2].endswith(r"{\pos(512,1450)}القضيبان يرتفعان."), line_list[2])
    harness.check("the voice gets them with vowel marks", sentence_list[0]["text"] == "الْقَضِيبَانِ يَرْتَفِعَانْ.", sentence_list[0]["text"])


def test_a_lost_tab_put_arabic_words_into_a_turkish_sentence_defect():
    # Defect: an edit of the table lost the tab after a Turkish sentence, and the Turkish voice was given the Arabic sentence too.
    # Fix: a text of a language written from left to right that holds Arabic letters stops the run with its row.
    script = _load_script()
    table = Path(tempfile.mkdtemp()) / "table.tsv"
    table.write_text("english\tturkish\tarabic\tarabic_voice\n"
                     "Slow.\tYavaş.\tبطيء.\n"
                     "There's one now.\tİşte biri!ها هو.\tهَا هُوَ.\n", encoding="utf-8")

    refusal = ""
    try:
        script.load_translations(table=table, language="turkish")
    except SystemExit as error:
        refusal = str(error)
    arabic_count = len(script.load_translations(table=table, language="arabic"))

    harness.check("the broken row is named", "There's one now." in refusal and "Slow." not in refusal, refusal or "it was taken")
    harness.check("Arabic letters are right in the Arabic column", arabic_count == 2, str(arabic_count))


def test_turkish_words_keep_the_font_of_the_video():
    line_list, _ = _translate("turkish")

    harness.check("the style is untouched", line_list[0] == STYLE.format(name="Caption", font="Fira Sans SemiBold", bold="0"), line_list[0])
    harness.check("the words stand at their old place", line_list[2].endswith(r"{\pos(512,1450)}Raylar yükseliyor."), line_list[2])
