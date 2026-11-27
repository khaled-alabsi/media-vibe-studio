"""A big-number card: one number in large type, what it counts under it, and an optional note."""

from __future__ import annotations

from manim import DOWN, Group

import tall_card
import text_factory
import theme
from base_scene import TimelineScene

NUMBER_SIZE = 150                                             # Manim font size of the number
TALL_NUMBER_SIZE = 500                                        # a tall frame: the size the card's width then shrinks it from
TALL_TEXT_SCALE = 1.4                                         # a tall frame: the label and the note, larger than the wide frame's
NUMBER_MAX_WIDTH = 12.0                                       # the number never reaches the frame edges
TEXT_MAX_WIDTH = 11.0                                         # the label and note wrap before this
NUMBER_Y = 0.9                                                # the number's centre line


class NumberScene(TimelineScene):
    """Objects: `number`, `label` and `note` (when given)."""

    def build_objects(self, data: dict) -> None:
        is_tall = theme.is_tall_frame()
        if is_tall:
            self.add(tall_card.build_tall_card())
        # tall: the number is as wide as the card allows and the words under it are larger; at 150 a number of three
        # characters and one line under it filled 40% of the screen's height
        number_size = TALL_NUMBER_SIZE if is_tall else NUMBER_SIZE
        number_width = tall_card.measure_inner_width() if is_tall else theme.fit_width(NUMBER_MAX_WIDTH)
        text_width = tall_card.measure_inner_width() if is_tall else theme.fit_width(TEXT_MAX_WIDTH)
        text_scale = TALL_TEXT_SCALE if is_tall else 1.0
        number = text_factory.build_text(data["number"], "number", number_size, theme.ACCENT,
                                         max_width=number_width, weight="BOLD")
        number.move_to([0, NUMBER_Y, 0])
        self.objects["number"] = number
        label = text_factory.build_wrapped_text(data["label"], "label", theme.BODY_SIZE * text_scale, text_width)
        label.next_to(number, DOWN, buff=0.5)
        self.objects["label"] = label
        if data.get("note"):
            note = text_factory.build_wrapped_text(data["note"], "note", theme.BODY_SIZE * 0.8 * text_scale, text_width,
                                                   color=theme.TEXT_MUTED)
            note.next_to(label, DOWN, buff=0.4)
            self.objects["note"] = note
        if is_tall:
            # the number, its label and its note stand together in the middle of the card
            whole = Group(*self.objects.values())
            whole.move_to([0, (theme.CONTENT_TOP + theme.CONTENT_BOTTOM) / 2, 0])
