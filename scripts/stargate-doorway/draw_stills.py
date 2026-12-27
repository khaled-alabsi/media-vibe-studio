"""Plain stills of the Stargate design "the doorway": a door of cold light in a night desert that a man walks through.

    .venv/bin/python scripts/stargate-doorway/draw_stills.py <media folder> <output folder>

No photo of an actor stands in any still: photos fill the screen on their own, the door is the way from one to the next.
"""

from __future__ import annotations

import random
import sys
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, ImageOps

WIDTH, HEIGHT = 1080, 1920
FOOT = 1520
MIDDLE = WIDTH // 2
LIGHT, STONE = (190, 225, 255), (30, 36, 48)
SHARP = 3
FONT = Path(__file__).resolve().parents[2] / "assets" / "fonts"


def draw_night(media: Path) -> Image.Image:
    """The night desert: a real photo of dunes under the Milky Way (US National Park Service, public domain)."""
    photo = Image.open(media / "2017-dunes-milky-way.jpg").convert("RGB")
    return ImageOps.fit(photo, (WIDTH, HEIGHT), centering=(0.5, 0.5))


def lay(scene: Image.Image, colour: tuple[int, int, int], mask: Image.Image, blur: float = 0) -> None:
    """Paints a colour through a mask, softened by `blur` pixels."""
    scene.paste(Image.new("RGB", scene.size, colour), (0, 0), mask.filter(ImageFilter.GaussianBlur(blur)) if blur else mask)


def mask_of(*shapes: tuple[str, list, int]) -> Image.Image:
    mask = Image.new("L", (WIDTH, HEIGHT), 0)
    pen = ImageDraw.Draw(mask)
    for kind, points, strength in shapes:
        getattr(pen, kind)(points, fill=strength)
    return mask


def open_door(scene: Image.Image, width: int, height: int) -> None:
    """The door: a haze of light, its stone threshold with a thickness, and the light that falls forward on the sand."""
    left, right, top = MIDDLE - width // 2, MIDDLE + width // 2, FOOT - height
    fan = mask_of(("polygon", [(left, FOOT), (right, FOOT), (right + width, HEIGHT), (left - width, HEIGHT)], 130))
    lay(scene, LIGHT, fan, 40)
    lay(scene, (120, 170, 230), mask_of(("rectangle", [left - 50, top - 50, right + 50, FOOT], 200)), 70)
    lay(scene, LIGHT, mask_of(("rectangle", [left, top, right, FOOT], 255)), 6)
    lay(scene, (250, 253, 255), mask_of(("rectangle", [left + width // 6, top + 30, right - width // 6, FOOT], 255)), 28)
    pen = ImageDraw.Draw(scene)
    pen.polygon([(left - 30, FOOT), (right + 30, FOOT), (right + 52, FOOT + 22), (left - 52, FOOT + 22)], fill=(130, 160, 190))
    pen.polygon([(left - 52, FOOT + 22), (right + 52, FOOT + 22), (right + 52, FOOT + 50), (left - 52, FOOT + 50)], fill=STONE)


@dataclass(frozen=True)
class Walker:
    """A man cut from a free photo against a bright background: his file, the box round him (shares of the photo), how
    dark a pixel of his upper and of his lower half is at most, and a point on his body (shares of the box)."""

    file: str
    box: tuple[float, float, float, float]
    dark_above: int
    dark_below: int
    seed: tuple[float, float]


FIRST = Walker("silhouette-walk-toward-the-light.jpg", (0.50, 0.21, 0.70, 0.62), 150, 228, (0.42, 0.35))
SECOND = Walker("silhouette-walking.jpg", (0.33, 0.23, 0.53, 0.835), 80, 80, (0.45, 0.35))


def cut_man(media: Path, walker: Walker) -> Image.Image:
    """The man's shape by the brightness of the photo: the dark patch his body point lies in, trimmed to its edges."""
    photo = Image.open(media / walker.file).convert("L")
    left, top, right, bottom = walker.box
    part = photo.crop((int(left * photo.width), int(top * photo.height), int(right * photo.width), int(bottom * photo.height)))
    part = part.resize((part.width * SHARP, part.height * SHARP), Image.LANCZOS)
    half = part.height // 2
    shape = part.point(lambda value: 255 if value <= walker.dark_below else 0)
    shape.paste(part.crop((0, 0, part.width, half)).point(lambda value: 255 if value <= walker.dark_above else 0), (0, 0))
    seed = (int(walker.seed[0] * part.width), int(walker.seed[1] * part.height))
    ImageDraw.floodfill(shape, seed, 128)
    shape = shape.point(lambda value: 255 if value == 128 else 0)
    return shape.crop(shape.getbbox())


def stand_man(scene: Image.Image, shape: Image.Image, foot: int, tall: int, fade: int = 255, shadow: bool = True) -> None:
    """The man's shape, dark against the light, with a long shadow of the same shape towards the viewer."""
    wide = max(1, round(shape.width * tall / shape.height))
    figure = shape.resize((wide, tall), Image.LANCZOS)
    body = Image.new("L", (WIDTH, HEIGHT), 0)
    body.paste(figure, (MIDDLE - wide // 2, foot - tall))
    if shadow:
        cast = Image.new("L", (WIDTH, HEIGHT), 0)
        long = min(round(tall * 1.2), HEIGHT - foot)
        flipped = ImageOps.flip(shape).resize((wide, long), Image.LANCZOS)
        spread = flipped.transform((wide * 2, long), Image.QUAD,
                                   (wide * 0.25, 0, -wide * 0.5, long, wide * 1.5, long, wide * 0.75, 0), Image.BICUBIC)
        cast.paste(spread.point(lambda value: value * 180 // 255), (MIDDLE - wide, foot - 4))
        lay(scene, (8, 14, 30), cast, 7)
    rim = ImageChops.subtract(body, ImageChops.offset(body, 0, 6))
    lay(scene, (12, 16, 28), body.point(lambda value: value * fade // 255), 1)
    lay(scene, (200, 228, 255), rim.point(lambda value: value * fade // 510), 1)


def leave_steps(scene: Image.Image, seed: int, to_door: bool = True) -> None:
    """Footprints in the sand between the viewer and the door, smaller the farther away."""
    random.seed(seed)
    pen = ImageDraw.Draw(scene, "RGBA")
    y, side = HEIGHT - 40, -1
    while y > FOOT + 70:
        near = (y - FOOT) / (HEIGHT - FOOT)
        x = MIDDLE + side * (18 + 40 * near) + random.randint(-6, 6)
        wide, long = 10 + 20 * near, 6 + 18 * near
        pen.ellipse([x - wide, y - long, x + wide, y + long], fill=(10, 16, 34, 150))
        pen.arc([x - wide, y - long, x + wide, y + long], 20, 160, fill=(170, 195, 225, 130), width=3)
        y -= int(34 + 46 * near)
        side = -side


def write_words(scene: Image.Image, words: str, middle: int, size: int) -> None:
    fonts = sorted(FONT.rglob("Anton*.ttf")) if FONT.is_dir() else []
    font = ImageFont.truetype(str(fonts[0]), size) if fonts else ImageFont.load_default(size)
    pen = ImageDraw.Draw(scene)
    pen.text((MIDDLE, middle), words, font=font, anchor="mm", fill=(236, 246, 255), stroke_width=4, stroke_fill=(4, 6, 16))


def main() -> None:
    media, out = Path(sys.argv[1]), Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)

    first, second = cut_man(media, FIRST), cut_man(media, SECOND)

    goes = draw_night(media)
    open_door(goes, 360, 760)
    leave_steps(goes, 3)
    stand_man(goes, first, FOOT + 120, 460)
    goes.save(out / "1-before-the-door.jpg", quality=92)

    enters = draw_night(media)
    open_door(enters, 360, 760)
    leave_steps(enters, 3)
    stand_man(enters, first, FOOT + 4, 340, fade=190)
    lay(enters, (235, 246, 255), mask_of(("ellipse", [MIDDLE - 130, FOOT - 330, MIDDLE + 130, FOOT - 40], 110)), 50)
    enters.save(out / "2-the-light-takes-him.jpg", quality=92)

    closed = draw_night(media)
    pen = ImageDraw.Draw(closed)
    pen.polygon([(330, FOOT), (750, FOOT), (772, FOOT + 22), (308, FOOT + 22)], fill=(70, 88, 112))
    pen.rectangle([308, FOOT + 22, 772, FOOT + 50], fill=STONE)
    lay(closed, LIGHT, mask_of(("rectangle", [MIDDLE - 26, FOOT - 760, MIDDLE + 26, FOOT], 255)), 34)
    lay(closed, (245, 252, 255), mask_of(("rectangle", [MIDDLE - 5, FOOT - 740, MIDDLE + 5, FOOT], 255)), 1)
    leave_steps(closed, 3)
    write_words(closed, "SPOILER ALERT", 1760, 100)
    closed.save(out / "3-spoiler.jpg", quality=92)

    other = draw_night(media)
    open_door(other, 360, 760)
    stand_man(other, second, FOOT + 60, 420)
    other.save(out / "4-another-man.jpg", quality=92)

    onward = draw_night(media)
    open_door(onward, 150, 320)
    leave_steps(onward, 5)
    stand_man(onward, second, FOOT + 200, 330)
    write_words(onward, "PART 2", 760, 130)
    onward.save(out / "5-goes-on.jpg", quality=92)


if __name__ == "__main__":
    main()
