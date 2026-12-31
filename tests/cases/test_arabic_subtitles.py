"""An Arabic video's subtitles are drawn with Arabic letters, joined and in reading order: Pillow here has no Arabic shaping
and the video's own font has no Arabic letters, so a line is shaped first and drawn in an Arabic font. Nothing is rendered:
the shaped line, the font's letters and one drawn cue are checked."""

import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from support import harness

from services import subtitle_image_service

ARABIC_LINE = "ومنذ تلك الليلة، ركبت ثلاثة أنابيب دائمة في البحيرة."
MISSING_LETTER = "\u0378"                                     # an unassigned code point: the font draws its empty box for it


def _find_letter_drawing(font: ImageFont.FreeTypeFont,
                         letter: str) -> bytes:
    return bytes(font.getmask(letter))


def test_an_arabic_line_is_shaped_into_joined_letters_in_reading_order():
    shaped = subtitle_image_service.build_drawable_line(line="سلام ab")

    harness.check("a Latin word inside an Arabic line keeps its letters and stands at the left end of the right-to-left line",
                  shaped.startswith("ab "), shaped)
    harness.check("the Arabic word is made of joined letter forms, not of the separate letters",
                  all(not ("\u0621" <= letter <= "\u064a") for letter in shaped.removeprefix("ab ")), shaped)
    harness.check("a line with no Arabic letter is left as it is",
                  subtitle_image_service.build_drawable_line(line="Lake Nyos") == "Lake Nyos", "")


def test_the_arabic_font_has_a_drawing_for_every_letter_of_a_shaped_line():
    shaped = subtitle_image_service.build_drawable_line(line=ARABIC_LINE)
    font = ImageFont.truetype(str(subtitle_image_service.find_font_file(text=ARABIC_LINE)), size=40)
    empty_box = _find_letter_drawing(font=font, letter=MISSING_LETTER)
    boxed_letters = [letter for letter in shaped if letter.strip() and _find_letter_drawing(font=font, letter=letter) == empty_box]

    harness.check("no letter of the Arabic line is drawn as an empty box", boxed_letters == [], str(boxed_letters))
    harness.check("an English line is still drawn in the video's own font",
                  subtitle_image_service.find_font_file(text="Lake Nyos") == subtitle_image_service.FONT_FILE, "")


def test_an_arabic_line_is_not_shaped_a_second_time_by_the_drawing_defect():
    # Defect: on the Windows PC, whose Pillow has libraqm, every Arabic subtitle was drawn left to right with its letters
    # apart, because the already shaped and ordered line was shaped and ordered again. Fix: the Arabic font uses the basic layout.
    font = subtitle_image_service.load_font(text=ARABIC_LINE, size=40)

    harness.check("the Arabic font draws the shaped line as it is", font.layout_engine == ImageFont.Layout.BASIC, str(font.layout_engine))


def test_quotation_marks_and_brackets_of_an_arabic_line_open_towards_its_words_defect():
    # Defect: every Arabic subtitle showed its quotation marks and brackets the wrong way round, since the line was turned
    # to run from the right and its marks were not. Fix: a mark that has a left and a right form is turned with the line.
    quoted = subtitle_image_service.build_drawable_line(line="قال «نعم» لي")
    bracketed = subtitle_image_service.build_drawable_line(line="سنة (1902) كتب")
    latin = subtitle_image_service.build_drawable_line(line="كتاب UN (ab) cd هنا")

    harness.check("the quotation marks point away from the words, « at the left and » at the right",
                  0 <= quoted.find("«") < quoted.find("»"), ascii(quoted))
    harness.check("the brackets stand round the year", "(1902)" in bracketed, ascii(bracketed))
    harness.check("brackets inside a Latin part stay as they are written", "UN (ab) cd" in latin, ascii(latin))


def test_an_arabic_cue_is_drawn_inside_its_band_and_wider_than_a_blank_band():
    work_dir = Path(tempfile.mkdtemp())
    target = work_dir / "cue.png"

    subtitle_image_service._draw_cue(ARABIC_LINE, 1080, 1920, target, text_px=60, line_chars=30, top_px=1690, side_px=120)
    picture = Image.open(target)
    alpha_box = picture.getchannel("A").getbbox()
    band_only = Image.new("RGBA", picture.size, (0, 0, 0, 0))
    ImageDraw.Draw(band_only).rounded_rectangle(alpha_box, radius=12, fill=subtitle_image_service.BAND_COLOR)
    letters_pixel_count = sum(1 for pixel_a, pixel_b in zip(picture.getdata(), band_only.getdata()) if pixel_a != pixel_b)

    harness.check("the cue keeps every letter 120 px in from each side",
                  alpha_box is not None and alpha_box[0] >= 120 and alpha_box[2] <= 1080 - 120, str(alpha_box))
    harness.check("the cue shows letters over its band", letters_pixel_count > 2000, str(letters_pixel_count))
