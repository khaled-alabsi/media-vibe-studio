"""Draw subtitle cues as transparent pictures and join them into one overlay video, for burning subtitles in.

This ffmpeg build has neither the `subtitles` nor the `drawtext` filter (measured), so the text is drawn here with the
video's own font and laid over the picture with `overlay`, which every build has.
"""

from __future__ import annotations

import re
import subprocess
import textwrap
from pathlib import Path

import arabic_reshaper
from bidi import algorithm as bidi_algorithm
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

import config
from models import output_kind
from models import video_format
from services import video_format_service

FONT_FILE = config.PLAYBOOK_ROOT / "assets" / "downloaded" / "fonts" / "Inter-SemiBold.ttf"  # the video's font
ARABIC_FONT_FILE = config.PLAYBOOK_ROOT / "assets" / "downloaded" / "fonts" / "Amiri-Bold.ttf"  # Inter has no Arabic letters; Amiri holds every joined letter form
ARABIC_LETTER_PATTERN = re.compile("[\u0600-\u06ff\u0750-\u077f\ufb50-\ufdff\ufe70-\ufeff]")   # Arabic, Arabic Supplement and the two presentation-form blocks
TEXT_HEIGHT_SHARE = 0.037                                     # 40 px text on a 1080 px picture, readable on a phone
WIDE_LINE_CHARS = 80                                          # a wide video's caption line: about 1470 of its 1920 px at 40 px
BOTTOM_MARGIN_SHARE = 0.05                                    # the band sits 5% of the height above the bottom edge
BAND_PADDING_PX = 18                                          # space around the text inside its dark band
CAPTION_GAP_PX = 16                                           # a film shown whole ends this far above the tallest caption band
CAPTION_LINES = 2                                             # a cue is two lines at most (`srt_utils.CUE_CHARS`)
WORST_CASE_LINE = "ÅgjpqyÉ|"                                  # the font's highest and deepest letters: a line of them is the tallest a line gets
BAND_COLOR = (15, 23, 42, 200)                                # the theme background, mostly opaque
TEXT_COLOR = (241, 245, 249, 255)                             # near white
BOXLESS_FONT_FILE = config.PLAYBOOK_ROOT / "assets" / "downloaded" / "fonts" / "Inter-Bold.ttf"  # words with no box need heavier letters
BOXLESS_TEXT_COLOR = (255, 255, 255, 255)
BOXLESS_SIZE_SHARE = 1.15                                     # and are this much larger than words in a box
SHADOW_STROKE_PX = 4                                          # how far the shadow reaches past each letter before it is blurred
SHADOW_WIDE_BLUR_PX = 20
SHADOW_WIDE_MOST = 150                                        # the darkest the wide shadow gets, of 255
SHADOW_TIGHT_BLUR_PX = 3
SHADOW_TIGHT_MOST = 215
FFMPEG_TIMEOUT_S = 600                                        # building the overlay of a two-minute video takes seconds


def find_font_file(text: str) -> Path:
    """Give me the font file that draws `text`: the Arabic font when it holds an Arabic letter, else the video's own font."""

    if ARABIC_LETTER_PATTERN.search(text):
        return ARABIC_FONT_FILE

    return FONT_FILE


def load_font(text: str,
              size: int,
              latin_font_file: Path = FONT_FILE) -> ImageFont.FreeTypeFont:
    """Give me the font that draws `text` at `size`, `latin_font_file` unless the text is Arabic; an Arabic one draws the
    letters exactly as they are handed to it."""

    # `build_drawable_line` already joins and orders an Arabic line; where Pillow has libraqm (the Windows wheel), its
    # own shaping would turn the line around a second time and part the letters
    is_arabic = ARABIC_LETTER_PATTERN.search(text) is not None
    layout_engine = ImageFont.Layout.BASIC if is_arabic else None

    font_file = ARABIC_FONT_FILE if is_arabic else latin_font_file

    return ImageFont.truetype(str(font_file), size=size, layout_engine=layout_engine)


def build_drawable_line(line: str) -> str:
    """Give me `line` as it must be drawn left to right: an Arabic line has its letters joined and is put in reading order
    (a right-to-left line, its quotation marks and brackets turned with it, its Latin words and numbers kept as they are
    written); any other line is left as it is."""

    if not ARABIC_LETTER_PATTERN.search(line):
        return line

    # `bidi.get_display`, the package's newer form, turns the line but none of its marks (0.6.12, measured)
    return bidi_algorithm.get_display(arabic_reshaper.reshape(line), base_dir="R")


def _measure_band(lines: list[str],
                  font: ImageFont.FreeTypeFont,
                  draw: ImageDraw.ImageDraw) -> tuple[list, float, float, float]:
    """Give me the text box of each line, the height of one line, and the width and height of the dark band round them: the
    one measure the drawn cue and the room a scene keeps for the captions both take."""

    boxes = [draw.textbbox((0, 0), line, font=font) for line in lines]
    line_height = max(box[3] - box[1] for box in boxes) * 1.25
    band_width = max(box[2] - box[0] for box in boxes) + 2 * BAND_PADDING_PX
    band_height = line_height * len(lines) + 2 * BAND_PADDING_PX

    return boxes, line_height, band_width, band_height


def _draw_cue(text: str,
              width: int,
              height: int,
              target: Path,
              text_px: int | None = None,
              line_chars: int = WIDE_LINE_CHARS,
              top_px: float | None = None,
              side_px: int = 0,
              has_box: bool = True) -> None:
    """Draw one cue on a transparent picture the size of the video. A wide video takes its text size and bottom margin
    from the height's shares; a tall one is given its text size in pixels, the row its band starts at, under the
    scene, and the side band (`side_px`) no letter may enter: a line too wide for it wraps shorter. Without `has_box` the
    words stand straight on the picture, heavier and larger, with a dark shadow round them in place of the dark box."""

    text_px = text_px or round(height * TEXT_HEIGHT_SHARE)
    if has_box:
        font = load_font(text=text, size=text_px)
    else:
        font = load_font(text=text, size=round(text_px * BOXLESS_SIZE_SHARE), latin_font_file=BOXLESS_FONT_FILE)
    picture = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(picture)
    lines = [build_drawable_line(line=line) for line in textwrap.wrap(text, width=line_chars)]
    # a phone's player cuts about 100 px off each side of a Short (constitution rule 8): a 50-letter line of wide
    # letters started at x 115
    while side_px and line_chars > 1 and \
            max(draw.textlength(line, font=font) for line in lines) > width - 2 * side_px:
        line_chars -= 1
        lines = [build_drawable_line(line=line) for line in textwrap.wrap(text, width=line_chars)]
    boxes, line_height, band_width, band_height = _measure_band(lines, font, draw)
    # a tall video's band hangs from under the scene: anchored above the feeds' bottom margin, a four-line cue grew up
    # into the scene and covered a chart's last rows
    top = height - height * BOTTOM_MARGIN_SHARE - band_height if top_px is None else top_px
    left = (width - band_width) / 2
    place_list = [((width - (box[2] - box[0])) / 2, top + BAND_PADDING_PX + index * line_height) for index, box in enumerate(boxes)]
    if has_box:
        draw.rounded_rectangle([left, top, left + band_width, top + band_height], radius=12, fill=BAND_COLOR)
    else:
        # a wide soft shadow darkens the picture behind the words, and a tight one parts the letters from a white sky
        shadow = Image.new("L", (width, height), 0)
        shadow_draw = ImageDraw.Draw(shadow)
        for line, place in zip(lines, place_list):
            shadow_draw.text(place, line, font=font, fill=255, stroke_width=SHADOW_STROKE_PX, stroke_fill=255)
        wide_shadow = shadow.filter(ImageFilter.GaussianBlur(SHADOW_WIDE_BLUR_PX)).point(lambda value: min(SHADOW_WIDE_MOST, value * 2))
        tight_shadow = shadow.filter(ImageFilter.GaussianBlur(SHADOW_TIGHT_BLUR_PX)).point(lambda value: min(SHADOW_TIGHT_MOST, value))
        picture.putalpha(ImageChops.lighter(wide_shadow, tight_shadow))
        draw = ImageDraw.Draw(picture)
    for line, place in zip(lines, place_list):
        draw.text(place, line, font=font, fill=TEXT_COLOR if has_box else BOXLESS_TEXT_COLOR)
    picture.save(target)


TALL_CAPTION_LOWEST_SHARE = 0.8                               # a Short's captions start in the bottom fifth of the picture, never higher


def find_tall_caption_row_refusal() -> str | None:
    """Give me why a Short cannot be built when its captions would not lie at the bottom of the picture, or None when they
    do. The owner: "The subtitles are always in the bottom", after they were moved up ten times; a build refuses rather
    than burn them higher."""

    video = config.settings.video
    lowest_top = round(video.shorts_height * TALL_CAPTION_LOWEST_SHARE)
    if video.shorts_caption_top_px >= lowest_top:
        return None

    return (f"the subtitles of a Short would start at row {video.shorts_caption_top_px}, above the bottom of the picture "
            f"(row {lowest_top} or lower); set `shorts_caption_top_px` back to the bottom, 1690")


def measure_tallest_caption_band(video_format_name: str = video_format.LANDSCAPE) -> tuple[float, float]:
    """Give me the top row and the bottom row of the tallest caption band the video burns in: two lines of the font's
    highest and deepest letters, placed as `build_subtitle_overlay` places a cue."""

    video = config.settings.video
    _, height = video_format_service.read_canvas(video_format_name)
    is_tall = video_format_name == video_format.SHORTS
    text_px = video.shorts_caption_px if is_tall else round(height * TEXT_HEIGHT_SHARE)
    font = ImageFont.truetype(str(FONT_FILE), size=text_px)
    draw = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    _, _, _, band_height = _measure_band([WORST_CASE_LINE] * CAPTION_LINES, font, draw)
    top = video.shorts_caption_top_px if is_tall else height - height * BOTTOM_MARGIN_SHARE - band_height

    return top, top + band_height


def find_caption_strip_top(video_format_name: str = video_format.LANDSCAPE) -> int:
    """Give me the row a film shown whole must end at, so no burnt caption lies on it: the top of the tallest caption band,
    less a small gap."""

    top, _ = measure_tallest_caption_band(video_format_name)

    return int(top - CAPTION_GAP_PX)


def should_burn_captions(run_input: dict,
                         kind: str,
                         video_settings: config.VideoSettings,
                         video_format_name: str) -> bool:
    """Say whether each spoken line is written on the picture. A tall video (a Short, watched with the sound off) burns
    its lines as `video.shortsBurnCaptions` says, never with `--no-captions`; a wide narrated video burns them as
    `video.burnSubtitles` says, or as its Studio project's `burnSubtitles` asks; a wide silent video shows its captions
    unless `--no-captions` asks for none."""

    if video_format_name == video_format.SHORTS:
        return run_input["hasCaptions"] and video_settings.shorts_burn_captions
    if kind == output_kind.VIDEO:
        if run_input.get("burnSubtitles"):
            return True                                     # a project read in another language shows its subtitles
        return video_settings.burn_subtitles

    return run_input["hasCaptions"]


def find_scene_caption_strip(is_burning_captions: bool,
                             video_format_name: str) -> dict | None:
    """Give me what a scene is told about the captions: `{"top": row}` where the burnt captions start (a film shown whole
    keeps above it), or None when the video burns none, so the film may use the whole height."""

    if not is_burning_captions:
        return None

    return {"top": find_caption_strip_top(video_format_name)}


def build_subtitle_overlay(cues: list[dict],
                           total_seconds: float,
                           work_dir: Path,
                           video_format_name: str = video_format.LANDSCAPE,
                           has_box: bool = True) -> Path:
    """Give me a transparent video as long as the picture, showing each cue between its start and its end; for a tall
    video its size, its big text and its bottom margin are those of the shorts canvas. Without `has_box` the words stand
    straight on the picture."""

    video = config.settings.video
    width, height = video_format_service.read_canvas(video_format_name)
    is_tall = video_format_name == video_format.SHORTS
    layout = {}
    if is_tall:
        refusal = find_tall_caption_row_refusal()
        if refusal:
            raise ValueError(refusal)
        # the captions lie over the scene's bottom band, which every template keeps clear of words
        layout = {"text_px": video.shorts_caption_px, "line_chars": video.shorts_caption_chars,
                  "top_px": video.shorts_caption_top_px, "side_px": video.shorts_safe_side_px}
    image_dir = work_dir / "subtitle-images"
    image_dir.mkdir(parents=True, exist_ok=True)
    blank = image_dir / "blank.png"
    Image.new("RGBA", (width, height), (0, 0, 0, 0)).save(blank)
    entries, cursor = [], 0.0
    for number, cue in enumerate(cues, start=1):
        if cue["end"] <= cursor:                              # a cue inside the one before it, or with no length, shows nothing of its own
            continue
        if cue["start"] > cursor:
            entries.append((blank, cue["start"] - cursor))
        picture = image_dir / f"cue-{number:03d}.png"
        _draw_cue(cue["text"], width, height, picture, has_box=has_box, **layout)
        entries.append((picture, cue["end"] - max(cue["start"], cursor)))
        cursor = max(cursor, cue["end"])
    entries.append((blank, max(0.04, total_seconds - cursor)))
    lines = ["ffconcat version 1.0"]
    for picture, seconds in entries:
        lines += [f"file '{picture.resolve()}'", f"duration {seconds:.3f}"]
    lines.append(f"file '{blank.resolve()}'")                 # the concat demuxer reads the last duration only with a next file
    listing = work_dir / "subtitle-images.txt"
    listing.write_text("\n".join(lines) + "\n", encoding="utf-8")
    overlay = work_dir / "subtitles-overlay.mov"
    completed = subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(listing),
                                "-r", str(video.fps), "-c:v", "png", "-pix_fmt", "rgba", "-t", f"{total_seconds:.3f}",
                                str(overlay)], capture_output=True, text=True, encoding="utf-8",
                               errors="replace", timeout=FFMPEG_TIMEOUT_S)
    if completed.returncode != 0:
        raise RuntimeError(f"the subtitle overlay failed: {completed.stderr.strip()[:400]}")

    return overlay
