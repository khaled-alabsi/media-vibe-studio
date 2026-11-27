"""A list of points revealed one by one: a summary, a list of properties, the steps of a process."""

from __future__ import annotations

from manim import LEFT, RIGHT, UP, Dot, VGroup

import tall_card
import text_factory
import theme
from base_scene import TimelineScene

BULLET_INSET = 1.0                                            # the bullet dots sit this far inside the content's left edge
TEXT_INSET = 1.8                                              # the text ends this far short of the content's both edges
# a tall frame's content is 5 units wide, so the wide frame's 1.8 left a line 3.4 units (54% of the screen) and broke
# every point into short lines in the screen's left half (the owner: the text uses little of the width, the margin is
# too big); the dot and its gap take 0.65, and the text runs to the content's right edge
TALL_TEXT_INSET = 0.65
ITEM_GAP = 0.45                                               # space between two items
# a tall scene's points are zoomed to fill it (base_scene.py), so their gap grows with them: 0.45 became 157 px and
# split the list into pieces on the screen
TALL_ITEM_GAP = 0.3
TALL_ITEM_GAP_MAX = 1.0                                        # a tall frame spreads its points down the card, this far apart at most
TALL_TEXT_SCALE = 1.35                                        # a tall frame's points, larger than the body size
TALL_DIM_OPACITY = 0.25                                       # a tall frame's points not yet said


class BulletsScene(TimelineScene):
    """Objects: one per item id, each a dot and its wrapped text."""

    def build_objects(self, data: dict) -> None:
        is_tall = theme.is_tall_frame()
        if is_tall:
            self.add(tall_card.build_tall_card())
        # tall: the points stand on a card, in larger words across its width, spread down its height; at the body size
        # two points filled 24% of the screen's height
        text_size = theme.BODY_SIZE * TALL_TEXT_SCALE if is_tall else theme.BODY_SIZE
        text_width = tall_card.measure_inner_width() - TALL_TEXT_INSET if is_tall else 2 * theme.CONTENT_HALF_WIDTH - TEXT_INSET
        items = VGroup()
        for item in data["items"]:
            text = text_factory.build_wrapped_text(item["text"], f"item:{item['id']}", text_size, text_width)
            dot = Dot(radius=0.09, color=theme.ACCENT)
            row = VGroup(dot, text)
            text.next_to(dot, RIGHT, buff=0.35, aligned_edge=UP)
            text.shift(0.06 * UP)
            self.objects[item["id"]] = row
            items.add(row)
        gap = ITEM_GAP
        if is_tall:
            spare_height = tall_card.measure_inner_height() - sum(row.height for row in items)
            gap = min(TALL_ITEM_GAP_MAX, max(TALL_ITEM_GAP, spare_height / max(1, len(items) - 1)))
        items.arrange(direction=[0, -1, 0], aligned_edge=LEFT, buff=gap)
        items.move_to([0, (theme.CONTENT_TOP + theme.CONTENT_BOTTOM) / 2, 0])
        items.to_edge(LEFT, buff=theme.FRAME_WIDTH / 2 - theme.CONTENT_HALF_WIDTH
                      + (tall_card.CARD_INNER_MARGIN if is_tall else BULLET_INSET))
        if items.height > theme.CONTENT_TOP - theme.CONTENT_BOTTOM:
            items.scale_to_fit_height(theme.CONTENT_TOP - theme.CONTENT_BOTTOM)
        # a tall frame shows every point from the start, dimmed, and brightens each as it is said: revealed one by
        # one, a recap's first point stood alone near the top of a tall screen (round 15: 7% of its height)
        self.dimmed_ids: set[str] = set()
        if theme.is_tall_frame():
            for item in data["items"]:
                self.objects[item["id"]].set_opacity(TALL_DIM_OPACITY)
                self.add(self.objects[item["id"]])
                self.dimmed_ids.add(item["id"])

    def on_show(self, event: dict) -> list[Animation]:
        """A dimmed point (a tall frame's) comes to full strength; any other is shown as every template shows it."""

        brighten = [target for target in event["targets"] if target in self.dimmed_ids]
        self.dimmed_ids -= set(brighten)
        animations = [self.objects[target].animate.set_opacity(1) for target in brighten]
        rest = [target for target in event["targets"] if target not in brighten]
        if rest:
            animations += super().on_show({**event, "targets": rest})

        return animations
