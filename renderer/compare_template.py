"""Two things side by side: a panel each, its title on top and up to three points under it."""

from __future__ import annotations

from manim import DOWN, LEFT, RIGHT, UP, DashedVMobject, Dot, RoundedRectangle, VGroup

import text_factory
import theme
from base_scene import TimelineScene

PANEL_WIDTH = 6.2                                             # each half of the content width, less the gap
PANEL_GAP = 0.4                                               # between the two panels
PANEL_PADDING= 0.45                                          # inside a panel, around its title and points
POINT_GAP = 0.4                                               # between two points
SIDE_STYLES = ("primary", "warning")                          # the left panel's colour, then the right's
PLACE_DASHES = 60                                             # a tall frame's dashed outline where a panel will come
PLACE_OPACITY = 0.45


class CompareScene(TimelineScene):
    """Objects: one per side id (panel and title) and one per point id."""

    def build_objects(self, data: dict) -> None:
        content_top, content_bottom = theme.CONTENT_TOP - 0.1, theme.CONTENT_BOTTOM + 0.2
        # a tall frame has no room for two panels side by side: they stack, the left one on top
        is_tall = theme.is_tall_frame()
        panel_width = 2 * theme.CONTENT_HALF_WIDTH if is_tall else PANEL_WIDTH
        panel_height = (content_top - content_bottom - PANEL_GAP) / 2 if is_tall else content_top - content_bottom
        for side, style, sign in ((data["left"], SIDE_STYLES[0], -1), (data["right"], SIDE_STYLES[1], 1)):
            center_x = 0 if is_tall else sign * (PANEL_WIDTH + PANEL_GAP) / 2
            top = content_top - (panel_height + PANEL_GAP if is_tall and sign > 0 else 0)
            bottom = top - panel_height
            stroke = theme.find_style_stroke(style)
            panel = RoundedRectangle(corner_radius=0.18, width=panel_width, height=panel_height)
            panel.set_stroke(stroke, 3.5).set_fill(theme.NODE_FILL, 1).move_to([center_x, (top + bottom) / 2, 0])
            title = text_factory.build_text(side["title"], f"side:{side['id']}", theme.LABEL_SIZE * 1.2, stroke,
                                            max_width=panel_width - 2 * PANEL_PADDING, weight="BOLD")
            title.move_to([center_x, top - PANEL_PADDING - title.height / 2, 0])
            item = VGroup(panel, title)
            item.d2v_outline = panel
            self.objects[side["id"]] = item
            if is_tall:
                # the panel's place, a faint dashed outline from the first frame, which the panel covers when it
                # comes: stacked panels shown one by one left the lower half of the tall screen empty for animations
                place = DashedVMobject(RoundedRectangle(corner_radius=0.18, width=panel_width, height=panel_height),
                                       num_dashes=PLACE_DASHES)
                place.set_stroke(stroke, 2, opacity=PLACE_OPACITY).move_to(panel.get_center())
                self.add(place)
            points = VGroup()
            for point in side.get("points", []):
                text = text_factory.build_wrapped_text(point["text"], f"item:{point['id']}", theme.BODY_SIZE * 0.85,
                                                       panel_width - 2 * PANEL_PADDING - 0.5)
                dot = Dot(radius=0.08, color=stroke)
                text.next_to(dot, RIGHT, buff=0.3, aligned_edge=UP)
                text.shift(0.06 * UP)
                row = VGroup(dot, text)
                self.objects[point["id"]] = row
                points.add(row)
            if len(points):
                points.arrange(DOWN, aligned_edge=LEFT, buff=POINT_GAP)
                points.next_to(title, DOWN, buff=0.6)
                points.align_to(panel, LEFT).shift(PANEL_PADDING * RIGHT)
