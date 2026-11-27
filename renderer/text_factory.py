"""Build every text a scene shows in the theme's font, tagged so the layout probe can find and check it."""

from __future__ import annotations

import textwrap
from functools import lru_cache

from manim import BackgroundRectangle, Text, VGroup

import theme
from layout_probe import CAP_SHARE_ATTRIBUTE, TEXT_ID_ATTRIBUTE

CHARS_PER_UNIT_AT_SIZE_28 = 5.0                               # Inter at size 28 measured 5.36 chars/unit over 6 real labels; 5.0 keeps a margin
LARGE_TYPE_SIZE = 60                                          # a font size from which a tall frame sets the lines closer together
LARGE_TYPE_LINE_SPACING = 0.75
CAP_REFERENCE = "H"                                         # a capital's height is the text's size, whatever its letters


@lru_cache(maxsize=None)
def _measure_cap_height(font_size: float,
                        weight: str) -> float:
    """Give me the height of a capital letter at this size and weight, in Manim units."""

    return Text(CAP_REFERENCE, font=theme.FONT_FAMILY, font_size=font_size, weight=weight).height


@lru_cache(maxsize=None)
def measure_text_width(text: str,
                       font_size: float,
                       weight: str = "NORMAL") -> float:
    """Give me how wide a one-line text is at this size, in Manim units, before any scaling."""

    return Text(text, font=theme.FONT_FAMILY, font_size=font_size, weight=weight).width


def _tag(text_mobject: Text,
         text_id: str,
         text: str,
         line_count: int,
         cap_height: float) -> Text:
    """Tag a text for the layout probe, with its capital height as a share of its width, so the share holds when the
    text is scaled later."""

    setattr(text_mobject, TEXT_ID_ATTRIBUTE, text_id)
    text_mobject.d2v_text = text
    text_mobject.d2v_line_count = line_count
    setattr(text_mobject, CAP_SHARE_ATTRIBUTE, cap_height / max(text_mobject.width, 1e-6))

    return text_mobject


def _shrink_to_width(mobject: Text,
                     max_width: float | None,
                     font_size: float,
                     weight: str) -> float:
    """Scale a text down to `max_width` when it is wider, and give me its capital height after that."""

    natural_width = mobject.width
    if max_width is not None and natural_width > max_width:
        mobject.scale_to_fit_width(max_width)
    shrink = mobject.width / natural_width if natural_width > 0 else 1.0  # an empty text has no width to shrink

    return _measure_cap_height(font_size, weight) * shrink


def wrap_lines(text: str,
               max_width: float,
               font_size: float) -> list[str]:
    """Split a text into lines that fit `max_width` Manim units at `font_size`, breaking only between words, the lines
    as even as their count allows, so a last line never holds one short word alone."""

    chars_per_line = max(8, int(max_width * CHARS_PER_UNIT_AT_SIZE_28 * 28 / font_size))
    # never inside a word: a tall frame's 8-character lines cut "Thursday:" into "Thursda" and "y:"; a word longer than
    # a line keeps its line and is made smaller to fit by `_shrink_to_width`
    line_count = len(textwrap.wrap(text, width=chars_per_line, break_long_words=False))

    # 1. The narrowest width that still needs no more lines spreads the words evenly: filled to the edge, a bullet
    #    broke as "SYN: the client sends its sequence number" over "(100)" alone.
    balanced_width = chars_per_line
    while balanced_width > 1 and len(textwrap.wrap(text, width=balanced_width - 1,
                                                   break_long_words=False)) == line_count:
        balanced_width -= 1
    lines = textwrap.wrap(text, width=balanced_width, break_long_words=False) or [""]

    # 2. A last line still one word alone (after a word too long to spread) takes the line above's last word with it.
    if len(lines) > 1 and len(lines[-1].split()) == 1 and len(lines[-2].split()) > 1:
        above_words = lines[-2].split()
        joined_last_line = f"{above_words[-1]} {lines[-1]}"
        if len(joined_last_line) <= chars_per_line:
            lines[-2:] = [" ".join(above_words[:-1]), joined_last_line]

    return lines


def build_text(text: str,
               text_id: str,
               font_size: float,
               color: str | None = None,
               weight: str = "NORMAL",
               max_width: float | None = None,
               font: str = theme.FONT_FAMILY) -> Text:
    """Give me one line of text; when it is wider than `max_width` it is scaled down to fit. No colour means the
    video style's text colour, read when the text is built (a default read at import would keep the dark style's)."""

    mobject = Text(text, font=font, font_size=font_size, color=color or theme.TEXT, weight=weight)
    cap_height = _shrink_to_width(mobject, max_width, font_size, weight)

    return _tag(mobject, text_id, text, 1, cap_height)


def add_backing(label: Text) -> VGroup:
    """The label on a patch of the background colour, so a line drawn under it (its own arrow, a lifeline) never
    runs through the letters. Place the label first: the patch is built around it where it stands."""

    backing = BackgroundRectangle(label, color=theme.BACKGROUND, fill_opacity=1, stroke_width=0, buff=0.06)

    return VGroup(backing, label)


def build_lines_text(lines: list[str],
                     text_id: str,
                     font_size: float,
                     max_width: float,
                     color: str | None = None,
                     weight: str = "NORMAL") -> Text:
    """Give me a label already split into lines (a diagram label), scaled down only if a line is too wide."""

    joined = "\n".join(lines)
    mobject = Text(joined, font=theme.FONT_FAMILY, font_size=font_size, color=color or theme.TEXT, weight=weight,
                   line_spacing=0.9)
    cap_height = _shrink_to_width(mobject, max_width, font_size, weight)

    return _tag(mobject, text_id, " ".join(lines), len(lines), cap_height)


def build_wrapped_text(text: str,
                       text_id: str,
                       font_size: float,
                       max_width: float,
                       color: str | None = None,
                       weight: str = "NORMAL") -> Text:
    """Give me a text broken into lines that fit `max_width`, scaled down only if a single word is still too wide.
    In a tall frame, lines of large type (from LARGE_TYPE_SIZE) stand closer together."""

    lines = wrap_lines(text, max_width, font_size)
    joined = "\n".join(lines)
    # tall: lines of large type, 0.9 apart, left 123 to 129 px of empty screen between one line and the next, over the
    # 120 px that make a picture one block, so a four-line title counted as four small pictures
    line_spacing = LARGE_TYPE_LINE_SPACING if theme.is_tall_frame() and font_size >= LARGE_TYPE_SIZE else 0.9
    mobject = Text(joined, font=theme.FONT_FAMILY, font_size=font_size, color=color or theme.TEXT, weight=weight,
                   line_spacing=line_spacing)
    cap_height = _shrink_to_width(mobject, max_width, font_size, weight)

    return _tag(mobject, text_id, text, len(lines), cap_height)
