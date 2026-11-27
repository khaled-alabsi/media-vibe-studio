"""The card a tall scene's words stand on: a few words or one equation cannot fill a phone's screen at any size that
fits its width, so they stand large on a card as tall as the content area, and card and words make one picture."""

from __future__ import annotations

from manim import RoundedRectangle

import theme

CARD_CORNER_RADIUS = 0.3
CARD_FILL_OPACITY = 0.55                                      # the node colour under the words
CARD_STROKE_WIDTH = 4                                         # thick enough to count as picture on a whiteboard style, whose fill is the paper
CARD_INNER_MARGIN = 0.35                                      # between the card's edge and the words


def build_tall_card() -> RoundedRectangle:
    """Give me the card for a tall frame: the content area's width and height, in the node colour with an outline."""

    card = RoundedRectangle(corner_radius=CARD_CORNER_RADIUS, width=2 * theme.CONTENT_HALF_WIDTH,
                            height=theme.CONTENT_TOP - theme.CONTENT_BOTTOM)
    card.set_stroke(theme.GROUP_STROKE, CARD_STROKE_WIDTH).set_fill(theme.NODE_FILL, CARD_FILL_OPACITY)
    card.move_to([0, (theme.CONTENT_TOP + theme.CONTENT_BOTTOM) / 2, 0])

    return card


def measure_inner_width() -> float:
    """Give me how wide the words on the card may be."""

    return 2 * theme.CONTENT_HALF_WIDTH - 2 * CARD_INNER_MARGIN


def measure_inner_height() -> float:
    """Give me how tall the words on the card may be."""

    return theme.CONTENT_TOP - theme.CONTENT_BOTTOM - 2 * CARD_INNER_MARGIN
