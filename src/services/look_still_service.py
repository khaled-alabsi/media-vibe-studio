"""Turn the file a look stands for (an icon's SVG, a photo, a cut-out, a prop) into the PNG still a vision model is shown.

A model reads PNG, not SVG, and a cut-out's see-through background shows as black; so every picture is drawn on the
dark background the video uses, at one size, the way a viewer would see it in a scene.
"""

from __future__ import annotations

from pathlib import Path

import svgelements
from PIL import Image, ImageDraw

STILL_SIZE_PX = 320                                           # the still's longest side; an icon is drawn this big
BACKGROUND = "#0f1b2d"                                        # the `dark` look's navy, the background most scenes have
ICON_STROKE_COLOUR = "#f5a524"                                # the amber every icon is drawn in on a page
ICON_STROKE_WIDTH = 1.6                                       # the page's stroke on the icon's 24-unit grid
ICON_PADDING_SHARE = 0.12                                     # room round an icon, so its strokes are not cut
POINTS_PER_PX = 0.5                                           # how finely a curve is followed: one point per 2 px

__all__ = ["build_look_still", "STILL_SIZE_PX"]


def _draw_svg(svg_path: Path) -> Image.Image:
    """Draw an outline icon's strokes in the page's amber on the background."""

    still = Image.new("RGB", (STILL_SIZE_PX, STILL_SIZE_PX), BACKGROUND)
    pen = ImageDraw.Draw(still)
    svg = svgelements.SVG.parse(str(svg_path))
    padding = STILL_SIZE_PX * ICON_PADDING_SHARE
    scale = (STILL_SIZE_PX - 2 * padding) / max(svg.viewbox.width, svg.viewbox.height)
    stroke_px = max(1, round(ICON_STROKE_WIDTH * scale))
    for element in svg.elements():
        if not isinstance(element, svgelements.Shape):
            continue
        for subpath in svgelements.Path(element).as_subpaths():
            piece = svgelements.Path(subpath)
            length = piece.length()
            if not length:
                continue
            point_count = max(8, int(length * scale * POINTS_PER_PX))
            points = [piece.point(step / point_count) for step in range(point_count + 1)]
            pixel_points = [(padding + point.x * scale, padding + point.y * scale) for point in points]
            pen.line(pixel_points, fill=ICON_STROKE_COLOUR, width=stroke_px, joint="curve")

    return still


def _draw_raster(picture_path: Path) -> Image.Image:
    """Lay a photo, cut-out or prop on the background, scaled to fit the still."""

    with Image.open(picture_path) as opened:
        # an animated sticker's preview: its middle frame, since some stickers are empty at their first
        if getattr(opened, "n_frames", 1) > 1:
            opened.seek(opened.n_frames // 2)
        picture = opened.convert("RGBA")
    picture.thumbnail((STILL_SIZE_PX, STILL_SIZE_PX))
    still = Image.new("RGB", picture.size, BACKGROUND)
    still.paste(picture, mask=picture.getchannel("A"))

    return still


def build_look_still(picture_path: Path,
                     target: Path) -> Path:
    """Give me `target`, a PNG of the picture as a viewer would see it, drawn from an SVG icon or any raster file."""

    # a moving sticker is a Lottie `.json` no image library opens: its animated WebP preview beside it is judged;
    # opening the `.json` crashed every scene that held a sticker
    if picture_path.suffix.lower() == ".json":
        picture_path = picture_path.with_suffix(".webp")
    still = _draw_svg(picture_path) if picture_path.suffix.lower() == ".svg" else _draw_raster(picture_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    still.save(target, format="PNG")

    return target
