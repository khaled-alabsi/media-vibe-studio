"""A short piece of code on a dark panel, in a monospace face, revealed or highlighted line by line."""

from __future__ import annotations

from manim import UP, Animation, Create, Dot, FadeOut, RoundedRectangle, Text, VGroup

import text_factory
import theme
from base_scene import TimelineScene

PANEL_WIDTH = 12.6                                            # inside the content width
CODE_SIZE = 26                                                # the code's font size: 60 characters fit the panel
LINE_PITCH = 0.44                                             # one code line's height
TALL_MAX_CODE_SCALE = 2.2                                     # a tall frame: the most the code is made larger than the wide size
TALL_MAX_LINE_PITCH = 1.3                                     # a tall frame: one code line's height at most
TALL_LANGUAGE_ROOM = 0.6                                      # a tall frame: room kept above the panel for the language's name
PANEL_PADDING = 0.4                                           # inside the panel, around the code
MARK_PADDING = 0.16                                           # a mark's box, above and below its piece of the line
LANGUAGE_GAP = 0.15                                          # between the language's name and the panel


def _measure_width(text: str) -> float:
    """How wide `text` is in the code face at the code size; spaces count, since a monospace space is a glyph."""

    if not text.strip():
        return len(text) * Text("M" * 20, font=theme.CODE_FONT, font_size=CODE_SIZE).width / 20
    probe = Text(text.replace(" ", " "), font=theme.CODE_FONT, font_size=CODE_SIZE)

    return probe.width


class CodeScene(TimelineScene):
    """Objects: `code` (the panel with the language's name) and one per line, `line1`, `line2`, ..."""

    def build_objects(self, data: dict) -> None:
        lines = data["lines"]
        is_tall = theme.is_tall_frame()
        # tall: the panel is as tall as the content area (under the language's name), its lines in larger type spread
        # down it; at the wide frame's size three lines filled 29% of the screen's height
        panel_width = theme.fit_width(PANEL_WIDTH)
        char_width = Text("M" * 20, font=theme.CODE_FONT, font_size=CODE_SIZE).width / 20
        longest_line = max(1, max(len(line) for line in lines))
        # one size for all lines: the longest fills the panel's width, at most TALL_MAX_CODE_SCALE times the wide size
        code_size = CODE_SIZE * max(1.0, min(TALL_MAX_CODE_SCALE, (panel_width - 2 * PANEL_PADDING) / (longest_line * char_width))) \
            if is_tall else CODE_SIZE
        line_pitch = min(TALL_MAX_LINE_PITCH, (theme.CONTENT_TOP - theme.CONTENT_BOTTOM - TALL_LANGUAGE_ROOM
                                               - 2 * PANEL_PADDING) / len(lines)) if is_tall else LINE_PITCH
        height = max(line_pitch * len(lines) + 2 * PANEL_PADDING,
                     theme.CONTENT_TOP - theme.CONTENT_BOTTOM - TALL_LANGUAGE_ROOM if is_tall else 0)
        middle_y = (theme.CONTENT_BOTTOM + height / 2 if is_tall
                    else (theme.CONTENT_TOP + theme.CONTENT_BOTTOM) / 2 - 0.15)
        panel =RoundedRectangle(corner_radius=0.18, width=panel_width, height=height)
        panel.set_stroke(theme.GROUP_STROKE, 2).set_fill(theme.NODE_FILL, 1).move_to([0, middle_y, 0])
        parts = [panel]
        if data.get("language"):
            language = text_factory.build_text(data["language"], "language", theme.SMALL_SIZE, theme.TEXT_MUTED)
            language.next_to(panel, UP, buff=LANGUAGE_GAP).align_to(panel, [-1, 0, 0])
            parts.append(language)
        item = VGroup(*parts)
        item.d2v_outline = panel
        self.objects["code"] = item
        char_width = char_width * code_size / CODE_SIZE          # the indent is counted at the lines' own size
        left = -panel_width / 2 + PANEL_PADDING
        # tall: the lines stand together in the middle of the panel; wide: from its top
        top = middle_y + (len(lines) - 1) * line_pitch / 2 if is_tall else panel.get_top()[1] - PANEL_PADDING - LINE_PITCH / 2
        for number, line in enumerate(lines, start=1):
            stripped = line.lstrip(" ")
            y = top - line_pitch * (number - 1)
            if not stripped:
                # an empty line holds its place with a point nobody sees: a text of nothing has no shape to place
                self.objects[f"line{number}"] = VGroup(Dot(radius=0.001, fill_opacity=0).move_to([left, y, 0]))
                continue
            indent = (len(line) - len(stripped)) * char_width
            text = text_factory.build_text(stripped, f"line:{number}", code_size, theme.TEXT,
                                           max_width=panel_width - 2 * PANEL_PADDING - indent, font=theme.CODE_FONT)
            text.move_to([0, y, 0]).align_to([left + indent, 0, 0], [-1, 0, 0])
            self.objects[f"line{number}"] = VGroup(text)
        self.code_lines = lines
        self.marks = []
        if panel.height > theme.CONTENT_TOP - theme.CONTENT_BOTTOM:
            whole = VGroup(item, *[self.objects[f"line{n}"] for n in range(1, len(lines) + 1)])
            whole.scale_to_fit_height(theme.CONTENT_TOP - theme.CONTENT_BOTTOM - 0.2)

    def on_mark(self, event: dict) -> list[Animation]:
        """A box around one piece of a line ("i <= 3" in the loop header), so the narration can point inside a line;
        the piece is found in the line's text, the whole line is boxed when it is not there. A new mark takes the
        place of the one before."""

        animations = [FadeOut(old) for old in self.marks]
        self.marks = []
        piece = str(event.get("text") or "")
        for target in event["targets"]:
            number = int(target.removeprefix("line"))
            stripped = self.code_lines[number - 1].lstrip(" ")
            line_text = self.objects[target][0]
            if not stripped or not hasattr(line_text, "get_left"):
                continue
            start = stripped.find(piece) if piece else -1
            start, length = (start, len(piece)) if start >= 0 else (0, len(stripped))
            # measured, not counted: the text before the piece and the piece itself, at the line's own scale
            scale = line_text.width / _measure_width(stripped)
            left = line_text.get_left()[0] + _measure_width(stripped[:start] + "x") * scale - _measure_width("x") * scale
            width = _measure_width(stripped[start:start + length]) * scale
            box = RoundedRectangle(corner_radius=0.08, width=width + 0.08, height=line_text.height + MARK_PADDING)
            box.set_stroke(theme.ACCENT, 3).set_fill(opacity=0)
            box.move_to([left + width / 2, line_text.get_center()[1], 0])
            self.marks.append(box)
            animations.append(Create(box))

        return animations
