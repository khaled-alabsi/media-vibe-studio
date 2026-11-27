"""A photo fetched for the scene, in a frame on the left with its credit under it, and up to three points on the right."""

from __future__ import annotations

import numpy as np
from manim import DOWN, LEFT, RIGHT, UP, Dot, Group, ImageMobject, RoundedRectangle, VGroup
from PIL import Image

import text_factory
import theme
from base_scene import TimelineScene

PHOTO_MAX_WIDTH = 6.6                                         # the left half of the content area, less a gap
PHOTO_MAX_HEIGHT = 5.2                                        # the content height, less the credit line under it
PHOTO_CENTER_X = -3.0                                         # the photo's centre in the left half
POINTS_LEFT_X = 0.75                                          # where the points' dots line up in the right half
POINT_MAX_WIDTH = 5.3                                         # from just right of the dot to the content edge
POINT_GAP = 0.5                                               # space between two points
CREDIT_GAP = 0.15                                             # between the photo's frame and its credit
TALL_PHOTO_SHARE = 0.78                                       # a tall frame: the photo's most height, of the content's; at 0.65 a photo with two points filled 60% of the screen
TALL_PHOTO_MIN_SHARE = 0.45                                   # a tall frame: the photo's least height, of the content's
TALL_POINT_SIZE_SHARE = 0.85                                  # a tall frame: the points' size, of the body size
TALL_POINTS_GAP = 0.45                                        # a tall frame: between the credit and the first point
CREDIT_HEIGHT = 0.35                                          # the credit line's height, in units
TALL_MIN_KEPT_WIDTH = 0.6                                  # a tall frame crops a wide photo's sides to at most this


def _crop_toward(image_path: str, box_aspect: float) -> np.ndarray:
    """Give me the photo's pixels cut from its middle toward the box's shape (width over height), keeping at least
    `TALL_MIN_KEPT_WIDTH` of its width: a 16:9 photo across a tall frame was a strip filling a quarter of the screen."""

    picture = Image.open(image_path).convert("RGBA")
    width, height = picture.size
    kept_width = max(round(width * TALL_MIN_KEPT_WIDTH), min(width, round(height * box_aspect)))
    left = (width - kept_width) // 2

    return np.asarray(picture.crop((left, 0, left + kept_width, height)))


class PictureScene(TimelineScene):
    """Objects: `photo` (the image, its frame and its credit) and one per point id. A tall frame stacks them: the photo
    across the content's width at the top, the points under it."""

    def build_objects(self, data: dict) -> None:
        is_tall = theme.is_tall_frame()
        content_width = 2 * theme.CONTENT_HALF_WIDTH
        content_height = theme.CONTENT_TOP - theme.CONTENT_BOTTOM
        photo_max_width = content_width if is_tall else PHOTO_MAX_WIDTH
        photo_max_height = content_height * TALL_PHOTO_SHARE if is_tall else PHOTO_MAX_HEIGHT
        point_max_width = content_width - 0.5 if is_tall else POINT_MAX_WIDTH
        point_size = theme.BODY_SIZE * TALL_POINT_SIZE_SHARE if is_tall else theme.BODY_SIZE

        # 1. the points first: in a tall frame the photo takes the height they leave, but never less than its least
        points = VGroup()
        for item in data["points"]:
            text = text_factory.build_wrapped_text(item["text"], f"item:{item['id']}", point_size, point_max_width)
            dot = Dot(radius=0.09, color=theme.ACCENT)
            text.next_to(dot, RIGHT, buff=0.35, aligned_edge=UP)
            text.shift(0.06 * UP)
            row = VGroup(dot, text)
            self.objects[item["id"]] = row
            points.add(row)
        if len(points):
            points.arrange(DOWN, aligned_edge=LEFT, buff=POINT_GAP)
        if is_tall and len(points):
            # the credit line and the gaps above and under it, in units
            credit_band = 0.1 + CREDIT_GAP + CREDIT_HEIGHT + TALL_POINTS_GAP
            photo_max_height = min(photo_max_height, content_height - points.height - credit_band)
            photo_max_height = max(photo_max_height, content_height * TALL_PHOTO_MIN_SHARE)

        # 2. the photo, its frame and its credit
        if is_tall and not data.get("is_cutout"):
            image = ImageMobject(_crop_toward(data["image"], photo_max_width / photo_max_height))
        else:
            image = ImageMobject(data["image"])
        image.scale_to_fit_width(photo_max_width)
        if image.height > photo_max_height:
            image.scale_to_fit_height(photo_max_height)
        middle_y = (theme.CONTENT_TOP + theme.CONTENT_BOTTOM) / 2
        if is_tall:
            image.move_to([0, theme.CONTENT_TOP - 0.1 - image.height / 2, 0])
        else:
            image.move_to([PHOTO_CENTER_X, middle_y + 0.2, 0])
        frame = RoundedRectangle(corner_radius=0.12, width=image.width + 0.08, height=image.height + 0.08)
        frame.set_stroke(theme.NODE_STROKE, 3).set_fill(opacity=0).move_to(image.get_center())
        if data.get("is_cutout"):
            # a cut-out stands on the background by itself; the frame stays, unseen, as what a highlight colours
            frame.set_stroke(opacity=0)
        credit = text_factory.build_text(data["credit"], "credit:photo", theme.SMALL_SIZE, theme.TEXT_MUTED,
                                         max_width=photo_max_width)
        credit.next_to(frame, DOWN, buff=CREDIT_GAP)
        if not is_tall:
            credit.align_to(frame, LEFT)                      # a tall frame centres it: the photo may be narrower
        photo = Group(image, frame, credit)
        photo.d2v_outline = frame
        self.objects["photo"] = photo

        # 3. the points: under the credit in a tall frame, beside the photo in a wide one
        if len(points) and is_tall:
            points.next_to(credit, DOWN, buff=TALL_POINTS_GAP)
            points.align_to([-theme.CONTENT_HALF_WIDTH + 0.1, 0, 0], LEFT)
            free_height = credit.get_bottom()[1] - TALL_POINTS_GAP - theme.CONTENT_BOTTOM
            if points.height > free_height:                   # long points under the photo's least height
                points.scale_to_fit_height(free_height)
                points.next_to(credit, DOWN, buff=TALL_POINTS_GAP)
                points.align_to([-theme.CONTENT_HALF_WIDTH + 0.1, 0, 0], LEFT)
        elif len(points):
            points.move_to([0, middle_y, 0]).align_to([POINTS_LEFT_X, 0, 0], LEFT)
