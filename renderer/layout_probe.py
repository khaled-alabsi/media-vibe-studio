"""Record where every visible text sits on screen, in pixels, at the end of each animation and as each event inside an animation
ends, for the layout check."""

from __future__ import annotations

from manim import Mobject
from manim import Scene

TEXT_ID_ATTRIBUTE = "d2v_text_id"                             # the attribute a template sets on every text it draws
CAP_SHARE_ATTRIBUTE = "d2v_cap_share"                         # a text's capital height divided by its width


def _is_visible(mobject: Mobject) -> bool:
    """Say whether any part of this text is drawn with a fill or stroke above zero opacity."""

    for part in mobject.family_members_with_points():
        if part.get_fill_opacity() > 0.01 or part.get_stroke_opacity() > 0.01:
            return True

    return False


def _find_tagged_texts(scene: Scene) -> list[Mobject]:
    tagged = []
    for top in scene.mobjects:
        for member in top.get_family():
            if getattr(member, TEXT_ID_ATTRIBUTE, None) and _is_visible(member):
                tagged.append(member)

    return tagged


def _convert_to_pixels(scene: Scene,
                       x: float,
                       y: float) -> tuple[float, float]:
    """Turn a scene point into a pixel of the rendered frame, following the camera's zoom and pan."""

    frame = scene.camera.frame
    left = frame.get_center()[0] - frame.width / 2
    top = frame.get_center()[1] + frame.height / 2
    pixel_width = scene.camera.pixel_width
    pixel_height = scene.camera.pixel_height
    pixel_x = (x - left) / frame.width * pixel_width            # px = (x - left) / width * W
    pixel_y = (top - y) / frame.height * pixel_height           # py = (top - y) / height * H

    return pixel_x, pixel_y


def capture_animation(scene: Scene,
                 animation_index: int) -> dict:
    """Give me every visible tagged text with its pixel box and its line height, at this moment of the animation."""

    texts = []
    pixels_per_unit = scene.camera.pixel_height / scene.camera.frame.height
    for member in _find_tagged_texts(scene):
        left, bottom = member.get_corner([-1, -1, 0])[:2]
        right, top = member.get_corner([1, 1, 0])[:2]
        x0, y0 = _convert_to_pixels(scene, left, top)
        x1, y1 = _convert_to_pixels(scene, right, bottom)
        line_count = max(1, int(getattr(member, "d2v_line_count", 1)))
        cap_share = getattr(member, CAP_SHARE_ATTRIBUTE, None)
        # the font's capital height, so "rec" measures as tall as "Rec"; a text tagged without it falls back to its ink
        line_height_px = (member.width * cap_share * pixels_per_unit if cap_share is not None
                          else (y1 - y0) / line_count)
        texts.append({"id": getattr(member, TEXT_ID_ATTRIBUTE),
                      "text": getattr(member, "d2v_text", ""),
                      "box": [round(x0, 1), round(y0, 1), round(x1, 1), round(y1, 1)],
                      "lineHeightPx": round(line_height_px, 1)})
    frame = {"width": scene.camera.pixel_width, "height": scene.camera.pixel_height}

    return {"animation": animation_index, "time": round(scene.time, 3), "frame": frame, "texts": texts}
