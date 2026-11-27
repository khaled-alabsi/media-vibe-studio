"""Large type, one phrase at a time: each `show` writes its phrase in the middle and the phrase before it leaves."""

from __future__ import annotations

from manim import UP, Animation, FadeIn, FadeOut, Succession

import tall_card
import text_factory
import theme
from base_scene import TimelineScene

HEADLINE_SIZE = 72                                            # large type, two short lines at most
TALL_HEADLINE_SIZE = 200                                      # a tall frame: the size the card's width then shrinks it from
HEADLINE_MAX_WIDTH = 11.5                                     # a phrase wraps before the content edges
ENTRY_SHIFT = 0.35                                            # how far a phrase rises as it comes in


class HeadlineScene(TimelineScene):
    """Objects: one per headline id, each a phrase centred in the content area."""

    def build_objects(self, data: dict) -> None:
        middle_y = (theme.CONTENT_TOP + theme.CONTENT_BOTTOM) / 2
        is_tall = theme.is_tall_frame()
        if is_tall:
            self.add(tall_card.build_tall_card())
        # tall: the phrase is set as large as its longest word allows across the card, and wraps to as many lines as
        # that makes; at 72 two words filled 9% of the screen's height
        size = TALL_HEADLINE_SIZE if is_tall else HEADLINE_SIZE
        max_width = tall_card.measure_inner_width() if is_tall else theme.fit_width(HEADLINE_MAX_WIDTH)
        for item in data["items"]:
            phrase = text_factory.build_wrapped_text(item["text"], f"item:{item['id']}", size, max_width,
                                                     weight="BOLD")
            phrase.move_to([0, middle_y, 0])
            self.objects[item["id"]] = phrase
        self.current = None

    def on_show(self, event: dict) -> list[Animation]:
        """The last named phrase comes in rising; the phrase on screen before it goes out rising too."""

        animations = []
        incoming = [mobject for mobject in self.find_objects(event["targets"]) if not self.is_on_screen(mobject)]
        if not incoming:
            return animations
        entrance = FadeIn(incoming[-1], shift=ENTRY_SHIFT * UP)
        if self.current is not None and self.is_on_screen(self.current):
            # one after the other: two phrases fading through each other read as one garbled line
            entrance = Succession(FadeOut(self.current, shift=ENTRY_SHIFT * UP), entrance)
        self.current = incoming[-1]

        return [entrance]
