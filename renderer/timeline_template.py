"""A timeline: a line across the frame with a dot per milestone and a card above or below it, revealed in order."""

from __future__ import annotations

from manim import DOWN, UP, Dot, Line, RoundedRectangle, VGroup

import text_factory
import theme
from base_scene import TimelineScene

LINE_WIDTH = 12.4                                             # inside the content width
LINE_Y = -0.1                                                 # the timeline's height in the frame
CARD_GAP = 0.45                                               # between the line and a card
CARD_PADDING = 0.22                                           # inside a card, around its text


class MilestoneTimelineScene(TimelineScene):
    """Objects: one per milestone id: its dot on the line and its card, cards above and below by turns."""

    def build_objects(self, data: dict) -> None:
        milestones = data["milestones"]
        line_width = theme.fit_width(LINE_WIDTH)
        slot = line_width / len(milestones)
        card_width = min(theme.fit_width(3.4), slot * 1.7)
        line = Line([-line_width / 2, LINE_Y, 0], [line_width / 2, LINE_Y, 0], color=theme.EDGE, stroke_width=4)
        self.add(line)
        for index, item in enumerate(milestones):
            x = -line_width / 2 + slot * (index + 0.5)
            dot = Dot([x, LINE_Y, 0], radius=0.12, color=theme.ACCENT)
            when = text_factory.build_text(item["when"], f"when:{item['id']}", theme.LABEL_SIZE, theme.ACCENT,
                                           weight="BOLD", max_width=card_width - 2 * CARD_PADDING)
            text = text_factory.build_wrapped_text(item["text"], f"item:{item['id']}", theme.SMALL_SIZE,
                                                   card_width - 2 * CARD_PADDING)
            content = VGroup(when, text).arrange(DOWN, buff=0.12)
            card = RoundedRectangle(corner_radius=0.12, width=card_width, height=content.height + 2 * CARD_PADDING)
            card.set_stroke(theme.find_style_stroke("primary"), 2.5).set_fill(theme.NODE_FILL, 1)
            is_above = index % 2 == 0
            card.next_to(dot, UP if is_above else DOWN, buff=CARD_GAP)
            content.move_to(card.get_center())
            tick = Line(dot.get_center(), card.get_bottom() if is_above else card.get_top(), color=theme.GROUP_STROKE,
                        stroke_width=2)
            group = VGroup(tick, card, content, dot)
            group.d2v_outline = card
            self.objects[item["id"]] = group
