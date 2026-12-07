"""A photo fetched for the scene, in a frame on the left with its credit under it, and up to three points on the right."""

from __future__ import annotations

import numpy as np
from manim import (DOWN, LEFT, RIGHT, UP, Animation, Arrow, BackgroundRectangle, Circle, Dot, Group, ImageMobject,
                   RoundedRectangle, Square, VGroup)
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
MARK_RADIUS_SHARE = 0.08                                      # a mark's ring, of the photo's shorter side as shown
MARK_ARROW_LENGTH = 1.1                                       # an arrow's length to its point, in units
MARK_STROKE_WIDTH = 6
MARK_FOCUS_SHARE = 0.5                                        # a zoom to a mark frames this share of the photo's shorter side round its point
MARK_LABEL_BAND_OPACITY = 0.8                                # the dark band under a mark's label, so it reads on any photo


def _find_kept_columns(width: int, height: int, box_aspect: float) -> tuple[int, int]:
    """Give me the first column and the count of columns a tall frame keeps of a photo `width` by `height`: cut from its
    middle toward the box's shape (width over height), keeping at least `TALL_MIN_KEPT_WIDTH` of its width."""

    kept_width = max(round(width * TALL_MIN_KEPT_WIDTH), min(width, round(height * box_aspect)))

    return (width - kept_width) // 2, kept_width


def _crop_toward(image_path: str, box_aspect: float) -> np.ndarray:
    """Give me the photo's pixels cut from its middle toward the box's shape: a 16:9 photo across a tall frame was a strip
    filling a quarter of the screen."""

    picture = Image.open(image_path).convert("RGBA")
    width, height = picture.size
    left, kept_width = _find_kept_columns(width=width, height=height, box_aspect=box_aspect)

    return np.asarray(picture.crop((left, 0, left + kept_width, height)))


def _build_mark(mark: dict, point: np.ndarray, photo_centre: np.ndarray, radius: float) -> VGroup:
    """A mark on the photo: a ring round `point`, or an arrow to it from the side of the photo's middle, with its label
    on a dark band beside it."""

    if mark.get("shape") == "arrow":
        toward_middle = photo_centre - point
        length = float(np.linalg.norm(toward_middle[:2]))
        direction = toward_middle / length if length > 0.01 else np.array([-0.7, 0.7, 0.0])
        start = point + direction * MARK_ARROW_LENGTH
        shape = Arrow(start=start, end=point, buff=0, color=theme.ACCENT, stroke_width=MARK_STROKE_WIDTH,
                      max_tip_length_to_length_ratio=0.3)
        label_anchor, label_side = start, (UP if direction[1] >= 0 else DOWN)
    else:
        shape = Circle(radius=radius, color=theme.ACCENT, stroke_width=MARK_STROKE_WIDTH).move_to(point)
        label_anchor, label_side = shape, (DOWN if point[1] > photo_centre[1] else UP)
    group = VGroup(shape)
    if mark.get("label"):
        label = text_factory.build_text(mark["label"], f"mark:{mark['id']}", theme.SMALL_SIZE, theme.ACCENT)
        label.next_to(label_anchor, label_side, buff=0.12)
        band = BackgroundRectangle(label, color=theme.BACKGROUND, fill_opacity=MARK_LABEL_BAND_OPACITY, buff=0.08)
        group.add(band, label)

    return group


class PictureScene(TimelineScene):
    """Objects: `photo` (the image, its frame and its credit), one per point id and one per mark id (a ring or an arrow on
    the photo, with its label). A tall frame stacks them: the photo across the content's width at the top, the points
    under it."""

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

        # 3. the marks, each where the pointing model found its words: `show` draws one, `focus` zooms to it
        with Image.open(data["image"]) as source:
            source_width, source_height = source.size
        kept_left, kept_width = 0, source_width
        if is_tall and not data.get("is_cutout"):
            kept_left, kept_width = _find_kept_columns(width=source_width, height=source_height,
                                                       box_aspect=photo_max_width / photo_max_height)
        radius = MARK_RADIUS_SHARE * min(image.width, image.height)
        self.mark_focus_dict: dict[str, Square] = {}
        self.mark_label_dict: dict[str, VGroup] = {}
        for mark in data.get("marks", []):
            # a point the tall frame's crop cut away is drawn at the photo's edge, nearest to where it was
            shown_x = min(max((mark["x"] * source_width - kept_left) / kept_width, 0.0), 1.0)
            point = image.get_corner(UP + LEFT) + np.array([shown_x * image.width, -mark["y"] * image.height, 0.0])
            mark_group = _build_mark(mark=mark, point=point, photo_centre=image.get_center(), radius=radius)
            self.objects[mark["id"]] = mark_group
            # a zoom to the mark frames the photo round its point, never the label, which would fill the screen
            self.mark_focus_dict[mark["id"]] = Square(side_length=MARK_FOCUS_SHARE * min(image.width, image.height),
                                                      stroke_opacity=0, fill_opacity=0).move_to(point)
            if len(mark_group) > 1:
                self.mark_label_dict[mark["id"]] = VGroup(*mark_group[1:])

        # 4. the points: under the credit in a tall frame, beside the photo in a wide one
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

    def on_focus(self, event: dict) -> list[Animation]:
        """A zoom to marks frames the photo round their points; the marks' labels shrink as the view closes in, so they
        keep the size they had on screen. A zoom to anything else is the common one."""

        if not event["targets"] or not all(target in self.mark_focus_dict for target in event["targets"]):
            return super().on_focus(event)
        center, width = self.find_focus_view(region=VGroup(*[self.mark_focus_dict[target] for target in event["targets"]]))
        ratio = width / self.camera.frame.width
        animations = [self.camera.frame.animate.move_to(center).set(width=width)]
        for target in event["targets"]:
            label = self.mark_label_dict.get(target)
            if label is not None:
                animations.append(label.animate.scale(ratio, about_point=label.get_center()))

        return animations
