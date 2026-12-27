"""Plain stills of the Stargate design "the doorway": a door of cold light in a night desert that a man walks through.

    .venv/bin/python scripts/stargate-doorway/draw_stills.py <media folder> <output folder>

No photo of an actor stands in any still: photos fill the screen on their own, the door is the way from one to the next.
"""

from __future__ import annotations

import random
import sys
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


def stand_man(scene: Image.Image, foot: int, tall: int, broad: float = 1.0, hair: int = 0, fade: int = 255,
              offset: int = 0, shadow: bool = True) -> None:
    """A man seen from behind, dark against the light, with his long shadow towards the viewer."""
    unit = tall / 100
    centre = MIDDLE + offset

    def at(x: float, y: float) -> tuple[int, int]:
        return int((centre + x * unit * broad) * SHARP), int((foot - y * unit) * SHARP)

    big = Image.new("L", (WIDTH * SHARP, HEIGHT * SHARP), 0)
    pen = ImageDraw.Draw(big)
    def limb(points: list[tuple[float, float, float]]) -> None:
        """A limb as a chain of (x, y, thickness), round at every joint."""
        for (x1, y1, w1), (x2, y2, w2) in zip(points, points[1:]):
            for step in range(25):
                share = step / 24
                x, y, half = x1 + (x2 - x1) * share, y1 + (y2 - y1) * share, (w1 + (w2 - w1) * share) / 2
                pen.ellipse([*at(x - half, y + half * broad), *at(x + half, y - half * broad)], fill=255)

    # Mid step: the left leg carries him, the right one trails with its heel up, the arms swing against the legs.
    pen.ellipse([*at(-5.2, 99 + hair), *at(5.4, 85)], fill=255)
    limb([(0, 87, 6), (0, 80, 8)])
    pen.polygon([at(-4, 82), at(4, 82), at(12.5, 77), at(13.5, 71), at(9, 58), at(8, 50), at(10.5, 37), at(1, 39),
                 at(-10, 36), at(-8, 50), at(-9, 58), at(-13.5, 71), at(-12.5, 77)], fill=255)
    limb([(-12, 74, 6), (-15.5, 59, 4.8), (-15, 45, 3.6), (-14.6, 42, 4)])
    limb([(12, 74, 6), (16, 61, 4.8), (18.5, 49, 3.6), (19, 46, 4)])
    limb([(-5, 45, 9.5), (-6, 23, 6.6), (-6.4, 3, 4.6)])
    limb([(-6.4, 3, 5), (-8, 1, 4)])
    limb([(5, 45, 9.5), (7.5, 25, 6.6), (11.5, 9, 4.6)])
    limb([(11.5, 9, 5), (12.5, 5, 4)])
    body = big.filter(ImageFilter.GaussianBlur(unit * 0.7 * SHARP)).point(lambda value: 255 if value > 120 else 0)
    body = body.resize((WIDTH, HEIGHT), Image.LANCZOS)
    if shadow:
        reach = tall * 1.25
        cast = mask_of(("polygon", [(centre - 9 * unit, foot), (centre + 9 * unit, foot), (centre + 24 * unit, foot + reach),
                                    (centre - 24 * unit, foot + reach)], 190),
                       ("ellipse", [centre - 20 * unit, foot + reach - 14 * unit, centre + 20 * unit,
                                    foot + reach + 12 * unit], 190))
        lay(scene, (8, 14, 30), cast, 10)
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

    goes = draw_night(media)
    open_door(goes, 360, 760)
    leave_steps(goes, 3)
    stand_man(goes, FOOT + 120, 440)
    goes.save(out / "1-before-the-door.jpg", quality=92)

    enters = draw_night(media)
    open_door(enters, 360, 760)
    leave_steps(enters, 3)
    stand_man(enters, FOOT + 4, 330, fade=190)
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
    stand_man(other, FOOT + 60, 400, broad=0.9, hair=3, offset=14)
    other.save(out / "4-another-man.jpg", quality=92)

    onward = draw_night(media)
    open_door(onward, 150, 320)
    leave_steps(onward, 5)
    stand_man(onward, FOOT + 200, 320, broad=0.9, hair=3)
    write_words(onward, "PART 2", 760, 130)
    onward.save(out / "5-goes-on.jpg", quality=92)


if __name__ == "__main__":
    main()
