"""Rows of cells with pointers: a partitioned log, a queue, a buffer, an array, with actors that write and read."""

from __future__ import annotations

from manim import (RIGHT, Animation, Dot, FadeIn, FadeOut, Line, MoveAlongPath, RoundedRectangle, Succession,
                   Transform, Triangle, VGroup, VMobject)

import icon_factory
import layout_probe
import tall_card
import text_factory
import theme
from base_scene import TimelineScene

LEFT_ACTOR_X = -5.6                                           # writers sit left of the rows
RIGHT_ACTOR_X = 5.6                                           # readers sit right of the rows
CELLS_LEFT = -4.1                                             # the first cell's left edge; the row label sits above it
CELLS_RIGHT = 4.1                                             # the last cell's right edge at full capacity
# a row's end on a side with no writer or reader: the content area's edge. 20 cells between -4.1 and 4.1 shrank a
# two-digit number below the readable size
FREE_SIDE_X = 6.4
CELL_HEIGHT = 0.7                                             # one cell's height
MIN_CELL_WIDTH = 0.95                                         # a short label's cell is about square
CELL_TEXT_PADDING = 0.3                                       # room left and right of a label inside its cell
MAX_ROW_PITCH = 1.8                                           # row centre to row centre: label above, pointer below
ACTOR_WIDTH = 2.1                                             # an actor box's width
ACTOR_PITCH = 1.2                                             # actor centre to actor centre on one side: box 0.85 plus room
ACTOR_GAP = 0.3                                               # between two actor boxes on one line of a tall frame
MIN_TALL_ACTOR_WIDTH = 1.5                                    # the narrowest an actor box gets in a tall frame
TALL_ACTOR_PITCH = 1.0                                        # as ACTOR_PITCH, for the lines of actors of a tall frame
BAND_GAP = 0.2                                                # between the rows and the writers above or readers below
POINTER_DROP = 0.63                                           # a pointer's arrow sits this far under its row's centre
# a tall frame: larger cells and words, a taller row, and the writers, the rows and the readers standing together in
# the middle of a card as tall as the content area; at the wide frame's sizes the three bands stood 330 px apart and
# the picture filled 16% of the screen's height
TALL_TEXT_SCALE = 1.4
TALL_CELL_HEIGHT = 1.0
TALL_MAX_ROW_PITCH = 2.6


def _measure_cell_height() -> float:
    """Give me one cell's height in this frame."""

    return TALL_CELL_HEIGHT if theme.is_tall_frame() else CELL_HEIGHT


def _measure_small_size() -> float:
    """Give me the font size of a cell, a row's name and a pointer's name in this frame."""

    return theme.SMALL_SIZE * TALL_TEXT_SCALE if theme.is_tall_frame() else theme.SMALL_SIZE
POINTER_LANE_PITCH = 0.36                                     # a pointer moved down a lane: under the arrow and name above
POINTER_GAP = 0.08                                            # room kept between two pointers side by side on one lane
MAX_POINTER_LANE = 3                                          # past this many lanes down, the first place is kept
NAME_SIDES = ([1, 0, 0], [-1, 0, 0])                          # a pointer's name right of its arrow first, then left


def _arrange_actor_lines(actor_count: int) -> tuple[int, float]:
    """Give me how many of `actor_count` actors stand in each line above or below the rows of a tall frame, and the width
    of each box: as many side by side as keep a box MIN_TALL_ACTOR_WIDTH wide, the lines filled evenly."""

    content_width = 2 * theme.CONTENT_HALF_WIDTH
    most_per_line = max(1, int((content_width + ACTOR_GAP) // (MIN_TALL_ACTOR_WIDTH + ACTOR_GAP)))
    line_count = -(-actor_count // most_per_line)
    per_line = -(-actor_count // line_count)
    box_width = min(ACTOR_WIDTH, (content_width - (per_line - 1) * ACTOR_GAP) / per_line)

    return per_line, box_width


def _measure_actor_band_height(actor_count: int) -> float:
    """Give me the height of the lines of `actor_count` actors above or below the rows of a tall frame, with the gap
    to the rows; 0 when there are none."""

    if actor_count == 0:
        return 0.0
    per_line, _ = _arrange_actor_lines(actor_count)
    line_count = -(-actor_count // per_line)

    return line_count * TALL_ACTOR_PITCH + BAND_GAP


def _place_pointer_label(label: VMobject,
                         arrow: VMobject,
                         row_ends: tuple[float, float]) -> None:
    """Right of its arrow, or left of it when the right side would run past the row's end into a reader's box
    ("0 left" under the last cell touched the reader beside the row)."""

    label.next_to(arrow, [1, 0, 0], buff=0.1)
    if label.get_right()[0] > row_ends[1] + 0.1:
        label.next_to(arrow, [-1, 0, 0], buff=0.1)


def _is_inside_row(label: VMobject,
                   row_ends: tuple[float, float]) -> bool:
    """Say whether a pointer's name stays within its row's ends, clear of a writer's or a reader's box beside it."""

    return label.get_left()[0] >= row_ends[0] - 0.1 and label.get_right()[0] <= row_ends[1] + 0.1


def _find_free_side(arrow: VMobject,
                    label: VMobject,
                    lane: int,
                    occupied: list[dict],
                    row_ends: tuple[float, float]) -> dict | None:
    """Put the name beside its arrow on the first side where the pair touches no pointer of `occupied` on this lane, and
    give me the pair's span; None when both sides touch one."""

    for side in NAME_SIDES:
        label.next_to(arrow, side, buff=0.1)
        if not _is_inside_row(label, row_ends):
            continue
        left = min(arrow.get_left()[0], label.get_left()[0])
        right = max(arrow.get_right()[0], label.get_right()[0])
        is_touching = any(span["lane"] == lane and left < span["right"] + POINTER_GAP
                          and span["left"] < right + POINTER_GAP for span in occupied)
        if not is_touching:
            return {"lane": lane, "left": left, "right": right}

    return None


class LogScene(TimelineScene):
    """Objects: rows by id, cells as `<row>:<index>`, pointers by id, actors by id."""

    def build_objects(self, data: dict) -> None:
        rows = data["rows"]
        actors = data.get("actors", [])
        # a wide frame leaves room for 3 more cells (at least 8 places); a tall frame is narrow, so its rows hold only
        # the cells they will have, the ones the data starts with and the ones its `append` events add
        needed_cell_count = self._count_cells_needed(rows)
        default_capacity = max(1, needed_cell_count) if theme.is_tall_frame() else max(8, needed_cell_count + 3)
        self.capacity = int(data.get("capacity") or default_capacity)
        cell_need = self._measure_cell_need(rows)
        self.row_ends = self._find_row_ends(cell_need=cell_need, actors=actors)
        self.cell_width = min(cell_need, (self.row_ends[1] - self.row_ends[0]) / self.capacity)
        rows_top, rows_bottom = self._find_rows_area(actors)
        pitch = min(TALL_MAX_ROW_PITCH if theme.is_tall_frame() else MAX_ROW_PITCH, (rows_top - rows_bottom) / len(rows))
        middle_y = (rows_top + rows_bottom) / 2
        # tall: the writers' band, the rows and the readers' band are one block, centred in the content area
        self.stack_top, self.stack_bottom = theme.CONTENT_TOP, theme.CONTENT_BOTTOM
        if theme.is_tall_frame():
            writer_count = sum(1 for actor in actors if actor.get("side", "left") == "left")
            writers_band = _measure_actor_band_height(writer_count)
            readers_band = _measure_actor_band_height(len(actors) - writer_count)
            block_height = writers_band + len(rows) * pitch + readers_band
            area_middle = (theme.CONTENT_TOP + theme.CONTENT_BOTTOM) / 2
            self.stack_top, self.stack_bottom = area_middle + block_height / 2, area_middle - block_height / 2
            rows_top, rows_bottom = self.stack_top - writers_band, self.stack_bottom + readers_band
            middle_y = (rows_top + rows_bottom) / 2
            self.add(tall_card.build_tall_card())
        top_y = middle_y + (len(rows) - 1) * pitch / 2
        self.row_y = {row["id"]: top_y - index * pitch for index, row in enumerate(rows)}
        self.row_length = {}
        self.appended_cells = {row["id"]: [] for row in rows}  # drawn on their own, so a row's hide fades them too
        for row in rows:
            row_left, row_right = self.row_ends
            frame = RoundedRectangle(corner_radius=0.1, width=row_right - row_left + 0.2, height=_measure_cell_height() + 0.2)
            frame.set_stroke(theme.GROUP_STROKE, 2).move_to([(row_left + row_right) / 2, self.row_y[row["id"]], 0])
            label = text_factory.build_text(row["label"], f"row:{row['id']}", _measure_small_size(), theme.TEXT_MUTED,
                                            max_width=row_right - row_left)
            label.next_to(frame, [0, 1, 0], buff=0.08).align_to(frame, [-1, 0, 0])
            item = VGroup(label, frame)
            item.d2v_outline = frame
            self.objects[row["id"]] = item
            self.row_length[row["id"]] = 0
            for cell_label in row.get("cells", []):
                cell_id = self._next_cell_id(row["id"])
                self.objects[cell_id] = self._build_cell(row["id"], cell_label)
                item.add(self.objects[cell_id])
        actor_places = self._place_actors(actors)
        for actor in actors:
            actor_x, actor_y, actor_width = actor_places[actor["id"]]
            self.objects[actor["id"]] = self._build_actor(actor=actor, x=actor_x, y=actor_y, width=actor_width)
        self.pointer_spans = {}                               # pointer id -> its row, lane and left and right edges
        for pointer in data.get("pointers", []):
            self.objects[pointer["id"]] = self._build_pointer(pointer)

    def _count_cells_needed(self, rows: list[dict]) -> int:
        """Give me the most cells any one row holds at its fullest: its own and the ones `append` events add to it."""

        appended_counts = [sum(1 for event in self.timeline.get("events", [])
                               if event.get("action") == "append" and event.get("row") == row["id"]) for row in rows]
        cell_counts = [len(row.get("cells", [])) + appended for row, appended in zip(rows, appended_counts)]

        return max(cell_counts)

    def _measure_cell_need(self, rows: list[dict]) -> float:
        """Give me the width one cell needs for the longest label, starting or appended."""

        appended = [str(event["label"]) for event in self.timeline.get("events", [])
                    if event.get("action") == "append" and event.get("label")]
        labels = [str(cell) for row in rows for cell in row.get("cells", [])] + appended
        longest = max((text_factory.measure_text_width(label, _measure_small_size()) for label in labels), default=0.0)

        return max(MIN_CELL_WIDTH, longest + CELL_TEXT_PADDING)

    def _find_row_ends(self,
                       cell_need: float,
                       actors: list[dict]) -> tuple[float, float]:
        """Give me where the rows start and end: between the writers and the readers, reaching into the room of a side
        that has neither when the cells need more than that. A tall frame has its writers above the rows and its readers
        below them, so the rows take the content's whole width."""

        if theme.is_tall_frame():
            return -theme.CONTENT_HALF_WIDTH, theme.CONTENT_HALF_WIDTH
        span = self.capacity * cell_need
        sides = {actor.get("side", "left") for actor in actors}
        if span <= CELLS_RIGHT - CELLS_LEFT or {"left", "right"} <= sides:
            return CELLS_LEFT, CELLS_RIGHT
        if "left" in sides:
            return CELLS_LEFT, min(FREE_SIDE_X, CELLS_LEFT + span)
        if "right" in sides:
            return max(-FREE_SIDE_X, CELLS_RIGHT - span), CELLS_RIGHT
        half_span = min(FREE_SIDE_X, span / 2)

        return -half_span, half_span

    def _find_rows_area(self, actors: list[dict]) -> tuple[float, float]:
        """Give me the top and the bottom of the room the rows share: the whole content area, less the lines of writers
        above and of readers below in a tall frame."""

        if not theme.is_tall_frame():
            return theme.CONTENT_TOP, theme.CONTENT_BOTTOM
        writer_count = sum(1 for actor in actors if actor.get("side", "left") == "left")
        reader_count = len(actors) - writer_count

        return (theme.CONTENT_TOP - _measure_actor_band_height(writer_count),
                theme.CONTENT_BOTTOM + _measure_actor_band_height(reader_count))

    def _place_actors(self, actors: list[dict]) -> dict[str, tuple[float, float, float]]:
        """Give me where each actor's box is centred and how wide it is, by id as (x, y, width): writers left and readers
        right of the rows in a wide frame, writers in lines above the rows and readers in lines below them in a tall one."""

        places = {}
        for side in ("left", "right"):
            same_side = [actor for actor in actors if actor.get("side", "left") == side]
            if not same_side:
                continue
            if not theme.is_tall_frame():
                for actor, y in zip(same_side, self._spread_actor_heights(len(same_side))):
                    places[actor["id"]] = (LEFT_ACTOR_X if side == "left" else RIGHT_ACTOR_X, actor.get("y", y),
                                           ACTOR_WIDTH)
                continue
            per_line, box_width = _arrange_actor_lines(len(same_side))
            line_count = -(-len(same_side) // per_line)
            for index, actor in enumerate(same_side):
                line, column = divmod(index, per_line)
                actors_in_line = min(per_line, len(same_side) - line * per_line)
                x = (column - (actors_in_line - 1) / 2) * (box_width + ACTOR_GAP)
                if side == "left":
                    y = self.stack_top - TALL_ACTOR_PITCH * (line + 0.5)
                else:
                    y = self.stack_bottom + TALL_ACTOR_PITCH * (line_count - line - 0.5)
                places[actor["id"]] = (x, y, box_width)

        return places

    def _next_cell_id(self, row_id: str) -> str:
        cell_id = f"{row_id}:{self.row_length[row_id]}"
        self.row_length[row_id] += 1

        return cell_id

    def _cell_center(self, row_id: str, index: int) -> list[float]:
        return [self.row_ends[0] + self.cell_width * (index + 0.5), self.row_y[row_id], 0]

    def _build_cell(self, row_id: str, label: str) -> VGroup:
        index = self.row_length[row_id] - 1
        box = RoundedRectangle(corner_radius=0.06, width=self.cell_width - 0.08, height=_measure_cell_height())
        box.set_stroke(theme.NODE_STROKE, 2.5).set_fill(theme.NODE_FILL, 1).move_to(self._cell_center(row_id, index))
        # room left and right of the label: 0.2, or less in a cell too narrow to spare that much
        text_margin = min(0.2, 0.3 * self.cell_width)
        text = text_factory.build_text(label, f"cell:{row_id}:{index}", _measure_small_size(),
                                       max_width=self.cell_width - text_margin)
        text.move_to(box.get_center())
        cell = VGroup(box, text)
        cell.d2v_outline = box

        return cell

    def _spread_actor_heights(self, count: int) -> list[float]:
        """Give the heights of `count` actors on one side: centred on the rows, at least ACTOR_PITCH apart."""

        middle_y = sum(self.row_y.values()) / max(1, len(self.row_y))
        span = max(self.row_y.values()) - min(self.row_y.values()) if self.row_y else 0.0
        pitch = max(ACTOR_PITCH, span / max(1, count - 1))
        top_y = middle_y + pitch * (count - 1) / 2

        return [top_y - index * pitch for index in range(count)]

    def _build_actor(self,
                     actor: dict,
                     x: float,
                     y: float,
                     width: float) -> VGroup:
        """Give me an actor's box with its label, `width` wide and centred on (x, y)."""

        stroke = theme.find_style_stroke(actor.get("style") or "secondary")
        icon = icon_factory.build_side_icon(actor["icon"], stroke) if actor.get("icon") else None
        icon_room = icon.width + icon_factory.SIDE_ICON_GAP if icon is not None else 0.0
        label = text_factory.build_text(actor["label"], f"actor:{actor['id']}", theme.LABEL_SIZE,
                                        max_width=width - 0.25 - icon_room)
        box = RoundedRectangle(corner_radius=0.14, width=width, height=0.85)
        box.set_stroke(stroke, 3.5).set_fill(theme.NODE_FILL, 1)
        box.move_to([x, y, 0])
        icon_factory.place_beside(icon, label, box.get_center())
        item = VGroup(box, label, *([icon] if icon is not None else []))
        item.d2v_outline = box

        return item

    def _place_pointer(self,
                       pointer_id: str,
                       row_id: str,
                       index: int,
                       arrow: VMobject,
                       label: VMobject,
                       occupied: list[dict]) -> None:
        """Put a pointer's arrow under cell `index` and its name beside it, on the first lane down where it touches no
        other pointer of the row: two names on one cell, or a name under the next cell's arrow, were drawn over each
        other ("lo=hi" ran under the arrow of "mid"). Nothing free: the first place, which the layout check judges."""

        x = self._cell_center(row_id, index)[0]
        drop = POINTER_DROP + (_measure_cell_height() - CELL_HEIGHT) / 2          # a taller cell's arrow stays under it
        for lane in range(MAX_POINTER_LANE + 1):
            arrow.move_to([x, self.row_y[row_id] - drop - lane * POINTER_LANE_PITCH, 0])
            span = _find_free_side(arrow, label, lane, occupied, self.row_ends)
            if span is not None:
                self.pointer_spans[pointer_id] = {"row": row_id, **span}
                return
        arrow.move_to([x, self.row_y[row_id] - drop, 0])
        _place_pointer_label(label, arrow, self.row_ends)
        self.pointer_spans[pointer_id] = {"row": row_id, "lane": 0,
                                          "left": min(arrow.get_left()[0], label.get_left()[0]),
                                          "right": max(arrow.get_right()[0], label.get_right()[0])}

    def _build_pointer(self, pointer: dict) -> VGroup:
        arrow = Triangle(fill_color=theme.ACCENT, fill_opacity=1, stroke_width=0).scale(0.13)
        label = text_factory.build_text(pointer["label"], f"pointer:{pointer['id']}", _measure_small_size(), theme.ACCENT,
                                        max_width=2.4)
        # the pointers of the data are shown together, so each one built before takes its place first
        occupied = [span for span in self.pointer_spans.values() if span["row"] == pointer["row"]]
        self._place_pointer(pointer["id"], pointer["row"], int(pointer["index"]), arrow, label, occupied)
        item = VGroup(arrow, label)
        item.d2v_outline = arrow
        item.d2v_row = pointer["row"]

        return item

    def _travel(self, start: list[float], end: list[float]) -> Succession:
        token = Dot(radius=0.12, color=theme.ACCENT).move_to(start)

        return Succession(FadeIn(token, run_time=0.1), MoveAlongPath(token, Line(start, end), run_time=0.75),
                          FadeOut(token, run_time=0.15))

    def on_append(self, event: dict) -> list[Animation]:
        """A new cell lands at the end of a row, carried from an actor when `from` names one."""

        row_id = event["row"]
        cell_id = self._next_cell_id(row_id)
        cell = self._build_cell(row_id, str(event.get("label", self.row_length[row_id] - 1)))
        self.objects[cell_id] = cell
        self.appended_cells[row_id].append(cell)
        if event.get("from"):
            source = self.find_objects([event["from"]])[0]
            return [Succession(self._travel(source.get_center(), cell.get_center()), FadeIn(cell, scale=0.8))]

        return [FadeIn(cell, shift=0.3 * RIGHT)]

    def on_hide(self, event: dict) -> list[Animation]:
        """Hide the targets; a row takes the cells appended to it along, since they are drawn on their own."""

        appended = [cell for target in event["targets"] for cell in self.appended_cells.get(target, [])
                    if self.is_on_screen(cell)]

        return super().on_hide(event) + [FadeOut(cell) for cell in appended]

    def on_move_pointer(self, event: dict) -> list[Animation]:
        pointer = self.find_objects([event["pointer"]])[0]
        row_id = event.get("row") or pointer.d2v_row
        pointer.d2v_row = row_id
        arrow, label = pointer[0], pointer[1]
        target_arrow = arrow.copy()
        new_text = event.get("label") or label.d2v_text
        target_label = text_factory.build_text(new_text, f"pointer:{event['pointer']}", _measure_small_size(), theme.ACCENT,
                                               max_width=2.4)
        # a pointer hidden earlier frees its place; the events before this one have played, so the screen is current.
        # Its parts are asked, not its group: a pointer first brought on by its own move has its arrow and name on
        # screen and never its group, and "lo=hi" was put under the arrow of such a "mid"
        occupied = [span for other, span in self.pointer_spans.items() if other != event["pointer"]
                    and span["row"] == row_id and any(self.is_on_screen(part) for part in self.objects[other])]
        self._place_pointer(event["pointer"], row_id, int(event["index"]), target_arrow, target_label, occupied)
        label.d2v_text = new_text
        # the label becomes the new text, so it takes the new text's measure for the layout probe too
        setattr(label, layout_probe.CAP_SHARE_ATTRIBUTE, getattr(target_label, layout_probe.CAP_SHARE_ATTRIBUTE))

        return [Transform(arrow, target_arrow), Transform(label, target_label)]

    def on_read(self, event: dict) -> list[Animation]:
        """A reader takes the cell at `index` of `row`: a token travels from the cell to the reader."""

        cell = self.find_objects([f"{event['row']}:{int(event['index'])}"])[0]
        reader = self.find_objects([event["to"]])[0]

        return [self._travel(cell.get_center(), reader.get_center())]
