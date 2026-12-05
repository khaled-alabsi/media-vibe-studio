"""Draw subtitle cues as transparent pictures and join them into one overlay video, for burning subtitles in.

This ffmpeg build has neither the `subtitles` nor the `drawtext` filter (measured), so the text is drawn here with the
video's own font and laid over the picture with `overlay`, which every build has.
"""

from __future__ import annotations

import subprocess
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

import config
from models import video_format
from services import video_format_service
from utils import srt_utils

FONT_FILE = config.PLAYBOOK_ROOT / "assets" / "downloaded" / "fonts" / "Inter-SemiBold.ttf"  # the video's font
TEXT_HEIGHT_SHARE = 0.041                                     # 44 px text on a 1080 px picture, readable on a phone
BOTTOM_MARGIN_SHARE = 0.05                                    # the band sits 5% of the height above the bottom edge
BAND_PADDING_PX = 18                                          # space around the text inside its dark band
CAPTION_GAP_PX = 16                                           # a tall video's caption band starts this far under the scene
BAND_COLOR = (15, 23, 42, 200)                                # the theme background, mostly opaque
TEXT_COLOR = (241, 245, 249, 255)                             # near white
FFMPEG_TIMEOUT_S = 600                                        # building the overlay of a two-minute video takes seconds


def _draw_cue(text: str,
              width: int,
              height: int,
              target: Path,
              text_px: int | None = None,
              line_chars: int = srt_utils.LINE_CHARS,
              top_px: float | None = None) -> None:
    """Draw one cue on a transparent picture the size of the video. A wide video takes its text size and bottom margin
    from the height's shares; a tall one is given its text size in pixels and the row its band starts at, under the
    scene."""

    font = ImageFont.truetype(str(FONT_FILE), size=text_px or round(height * TEXT_HEIGHT_SHARE))
    lines = textwrap.wrap(text, width=line_chars)
    picture = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(picture)
    boxes = [draw.textbbox((0, 0), line, font=font) for line in lines]
    line_height = max(box[3] - box[1] for box in boxes) * 1.25
    band_width = max(box[2] - box[0] for box in boxes) + 2 * BAND_PADDING_PX
    band_height = line_height * len(lines) + 2 * BAND_PADDING_PX
    # a tall video's band hangs from under the scene: anchored above the feeds' bottom margin, a four-line cue grew up
    # into the scene and covered a chart's last rows
    top = height - height * BOTTOM_MARGIN_SHARE - band_height if top_px is None else top_px
    left = (width - band_width) / 2
    draw.rounded_rectangle([left, top, left + band_width, top + band_height], radius=12, fill=BAND_COLOR)
    for index, (line, box) in enumerate(zip(lines, boxes)):
        x = (width - (box[2] - box[0])) / 2
        draw.text((x, top + BAND_PADDING_PX + index * line_height), line, font=font, fill=TEXT_COLOR)
    picture.save(target)


def build_subtitle_overlay(cues: list[dict],
                           total_seconds: float,
                           work_dir: Path,
                           video_format_name: str = video_format.LANDSCAPE) -> Path:
    """Give me a transparent video as long as the picture, showing each cue between its start and its end; for a tall
    video its size, its big text and its bottom margin are those of the shorts canvas."""

    video = config.settings.video
    width, height = video_format_service.read_canvas(video_format_name)
    is_tall = video_format_name == video_format.SHORTS
    layout = {}
    if is_tall:
        # the captions lie over the scene's bottom band, which every template keeps clear of words
        layout = {"text_px": video.shorts_caption_px, "line_chars": video.shorts_caption_chars,
                  "top_px": video.shorts_caption_top_px}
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
        _draw_cue(cue["text"], width, height, picture, **layout)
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
