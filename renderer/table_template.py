"""A table: a heading row and up to five rows, revealed row by row; a row can be highlighted or crossed out."""

from __future__ import annotations

from manim import DOWN, Animation, Line, RoundedRectangle, VGroup

import text_factory
import theme
from base_scene import TimelineScene

TABLE_WIDTH = 12.4                                            # inside the content width
ROW_HEIGHT = 0.85                                             # one row's band
FLAG_FILL_OPACITY = 0.35                                      # a flagged row's red band, under bright text
CELL_PADDING = 0.3                                           # room left of a cell's text inside its column
# a tall frame's rows share its content area's height, up to this tall, with larger text: rows of the wide frame's
# 0.85 units left a table in the top fifth of a short video's screen
TALL_MAX_ROW_HEIGHT = 2.2                                     # at 1.5 a table of three rows filled 45% of the screen's height
TALL_TEXT_SCALE = 1.5
TALL_BAND_OPACITY = (0.9, 0.65)                               # a tall frame's bands: the heading's and the even rows', then the odd rows'; strong enough to count as picture


class TableScene(TimelineScene):
    """Objects: `header` (the heading row with its rule) and one per row id (its band and cells)."""

    def build_objects(self, data: dict) -> None:
        columns = data["columns"]
        table_width = theme.fit_width(TABLE_WIDTH)
        column_width = table_width / len(columns)
        left = -table_width / 2
        is_tall = theme.is_tall_frame()
        area_height = theme.CONTENT_TOP - theme.CONTENT_BOTTOM
        row_height = min(TALL_MAX_ROW_HEIGHT, area_height / (len(data["rows"]) + 1)) if is_tall else ROW_HEIGHT
        text_scale = TALL_TEXT_SCALE if is_tall else 1.0
        # a tall table stands in the middle of its area; a wide one starts under the title
        top = (theme.CONTENT_TOP + theme.CONTENT_BOTTOM) / 2 + row_height * (len(data["rows"]) + 1) / 2 if is_tall \
            else theme.CONTENT_TOP - 0.3
        header = VGroup()
        if is_tall:
            # tall: the heading stands on a band like the rows, so the heading and the rows are one block; with only
            # the words, 300 px of empty screen lay between the heading and the first row
            header.add(RoundedRectangle(corner_radius=0.1, width=table_width, height=row_height - 0.1)
                       .set_stroke(theme.NODE_FILL, 2).set_fill(theme.NODE_FILL, TALL_BAND_OPACITY[0])
                       .move_to([0, top - row_height / 2, 0]))
        for index, title in enumerate(columns):
            text = text_factory.build_text(title, f"column:{index}", theme.LABEL_SIZE * text_scale, theme.ACCENT,
                                           weight="BOLD", max_width=column_width - 2 * CELL_PADDING)
            text.move_to([left + column_width * index + CELL_PADDING + text.width / 2, top - row_height / 2, 0])
            header.add(text)
        rule = Line([left, top - row_height, 0], [-left, top - row_height, 0], color=theme.GROUP_STROKE, stroke_width=3)
        header.add(rule)
        self.objects["header"] = header
        for number, row in enumerate(data["rows"], start=1):
            center_y = top - row_height * (number + 0.5)
            band = RoundedRectangle(corner_radius=0.1, width=table_width, height=row_height - 0.1)
            band_opacity = TALL_BAND_OPACITY[number % 2] if is_tall else (0.6 if number % 2 else 0.25)
            band.set_stroke(theme.NODE_FILL, 2).set_fill(theme.NODE_FILL, band_opacity)
            band.move_to([0, center_y, 0])
            cells = VGroup()
            for index, text_value in enumerate(row["cells"]):
                text = text_factory.build_text(text_value, f"cell:{row['id']}:{index}",
                                               theme.LABEL_SIZE * 0.9 * text_scale,
                                               max_width=column_width - 2 * CELL_PADDING)
                text.move_to([left + column_width * index + CELL_PADDING + text.width / 2, center_y, 0])
                cells.add(text)
            item = VGroup(band, cells)
            item.d2v_outline = band
            self.objects[row["id"]] = item
        self.row_bands = {row["id"]: self.objects[row["id"]][0] for row in data["rows"]}
        rows = [self.objects[row["id"]] for row in data["rows"]]
        if rows and rows[-1].get_bottom()[1] < theme.CONTENT_BOTTOM:
            whole = VGroup(header, *rows)
            whole.scale_to_fit_height(theme.CONTENT_TOP - theme.CONTENT_BOTTOM - 0.2).next_to(
                [0, theme.CONTENT_TOP, 0], DOWN, buff=0.1)

    def on_flag(self, event: dict) -> list[Animation]:
        """A row whose answer is "no" or "false": its band turns red, its text stays bright and readable. A crossed-out
        row reads as deleted, which a check that came out false is not."""

        return [self.row_bands[target].animate.set_fill(theme.CROSS_OUT, FLAG_FILL_OPACITY)
                .set_stroke(theme.CROSS_OUT, 2.5) for target in event["targets"] if target in self.row_bands]
