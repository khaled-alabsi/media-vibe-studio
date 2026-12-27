"""Plain stills of the Stargate design "the doorway": a door of light in a night desert, each moment seen through it.

    .venv/bin/python scripts/stargate-doorway/draw_stills.py <media folder> <output folder>
"""

from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

WIDTH, HEIGHT = 1080, 1920
LIGHT = (190, 225, 255)
FONT = Path(__file__).resolve().parents[2] / "assets" / "fonts"


def draw_night(media: Path) -> Image.Image:
    """The night desert: a real photo of dunes under the Milky Way (US National Park Service, public domain)."""
    photo = Image.open(media / "2017-dunes-milky-way.jpg").convert("RGB")
    return ImageOps.fit(photo, (WIDTH, HEIGHT), centering=(0.5, 0.5))


def stand_door(scene: Image.Image, photo: Path, box: tuple[int, int, int, int], focus: float = 0.35) -> None:
    """A door of light standing on the sand with the photo seen through it, and its light on the ground."""
    left, top, right, bottom = box
    width, height = right - left, bottom - top
    glow = Image.new("L", (WIDTH, HEIGHT), 0)
    pen = ImageDraw.Draw(glow)
    pen.rectangle([left - 14, top - 14, right + 14, bottom + 6], fill=255)
    pen.polygon([(left, bottom), (right, bottom), (right + 260, HEIGHT), (left - 260, HEIGHT)], fill=90)
    scene.paste(Image.new("RGB", scene.size, LIGHT), (0, 0), glow.filter(ImageFilter.GaussianBlur(46)))
    view = ImageOps.fit(Image.open(photo).convert("RGB"), (width, height), centering=(0.5, focus))
    scene.paste(view, (left, top))
    edge = ImageDraw.Draw(scene)
    # The door has a thickness: its left and top inner faces catch the light, its foot throws a dark line on the sand.
    edge.polygon([(left - 26, top - 16), (left, top), (left, bottom), (left - 26, bottom + 10)], fill=(92, 120, 142))
    edge.polygon([(left - 26, top - 16), (right - 26, top - 16), (right, top), (left, top)], fill=(140, 172, 196))
    edge.rectangle([left - 6, top - 3, right + 5, bottom + 5], outline=(240, 250, 255), width=6)
    foot = Image.new("L", scene.size, 0)
    ImageDraw.Draw(foot).ellipse([left - 50, bottom + 4, right + 30, bottom + 34], fill=150)
    scene.paste(Image.new("RGB", scene.size, (6, 10, 20)), (0, 0), foot.filter(ImageFilter.GaussianBlur(12)))


def write_words(scene: Image.Image, words: str, middle: int, size: int) -> None:
    fonts = sorted(FONT.rglob("Anton*.ttf")) if FONT.is_dir() else []
    font = ImageFont.truetype(str(fonts[0]), size) if fonts else ImageFont.load_default(size)
    pen = ImageDraw.Draw(scene)
    pen.text((WIDTH // 2, middle), words, font=font, anchor="mm", fill=(236, 246, 255), stroke_width=4, stroke_fill=(4, 6, 16))


def main() -> None:
    media, out = Path(sys.argv[1]), Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    russell, anderson = media / "russell-gage-skidmore.jpg", media / "anderson-2024-galaxycon.jpg"

    opening = draw_night(media)
    stand_door(opening, russell, (180, 420, 900, 1500), 0.25)
    write_words(opening, "PART 1", 330, 96)
    opening.save(out / "1-opening.jpg", quality=92)

    spoiler = draw_night(media)
    pen = ImageDraw.Draw(spoiler)
    glow = Image.new("L", spoiler.size, 0)
    ImageDraw.Draw(glow).rectangle([510, 420, 570, 1500], fill=255)
    spoiler.paste(Image.new("RGB", spoiler.size, LIGHT), (0, 0), glow.filter(ImageFilter.GaussianBlur(40)))
    pen.rectangle([534, 440, 546, 1490], fill=(245, 252, 255))
    write_words(spoiler, "SPOILER ALERT", 1650, 110)
    spoiler.save(out / "2-spoiler.jpg", quality=92)

    handover = draw_night(media)
    stand_door(handover, russell, (130, 560, 450, 1340), 0.25)
    stand_door(handover, media / "1985-anderson.jpg", (500, 440, 950, 1520), 0.15)
    handover.save(out / "3-another-man.jpg", quality=92)

    closing = draw_night(media)
    stand_door(closing, anderson, (180, 420, 900, 1500), 0.3)
    closing.save(out / "4-question.jpg", quality=92)

    going_on = draw_night(media)
    stand_door(going_on, anderson, (390, 900, 690, 1440), 0.3)
    write_words(going_on, "PART 2", 640, 130)
    going_on.save(out / "5-goes-on.jpg", quality=92)


if __name__ == "__main__":
    main()
