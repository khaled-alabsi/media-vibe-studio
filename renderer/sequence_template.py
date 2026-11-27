"""A sequence diagram: participants across the top, a lifeline under each, messages as arrows in time order."""

from __future__ import annotations

from manim import (DOWN, Animation, Arrow, Create, CurvedArrow, DashedLine, Dot, FadeIn, FadeOut, GrowArrow, Line,
                   MoveAlongPath, RoundedRectangle, Succession, VGroup)

import base_scene
import icon_factory
import text_factory
import theme

HEAD_Y = 2.35                                                 # participants' box centres
HEAD_HEIGHT = 0.8                                             # participants' box height
LIFELINE_BOTTOM = -2.95                                       # where lifelines end
# the lifelines' height the messages share: each message gets an equal part, drawn in its middle. Two messages a fixed
# 1.2 apart under the heads left the lower half of the frame empty
FIRST_MESSAGE_Y = 1.45                                        # the top of the first message's part
LAST_MESSAGE_Y = -2.6                                         # the bottom of the last message's part
MAX_SELF_LOOP_HEIGHT = 0.72                                   # a message to oneself curves down at most this far
LOST_MARK_HALF = 0.18                                         # half the size of the red X on a lost message
LOST_MARK_GAP = 0.12                                          # between the X and the message's label or arrow head
ARROW_TIP_ROOM = 0.35                                         # the arrow head's length, kept free of the X


class SequenceScene(base_scene.TimelineScene):
    """Objects: one per participant id (box, label, lifeline) and one per message id (arrow and label); a crossed-out
    message is a lost one, marked with a red X on its arrow, its label left readable."""

    def build_objects(self, data: dict) -> None:
        participants = data["participants"]
        span = 2 * theme.CONTENT_HALF_WIDTH
        column_width = span / len(participants)
        self.column_x = {}
        for index, participant in enumerate(participants):
            x = -theme.CONTENT_HALF_WIDTH + column_width * (index + 0.5)
            self.column_x[participant["id"]] = x
            stroke = theme.find_style_stroke(participant.get("style"))
            icon = icon_factory.build_side_icon(participant["icon"], stroke) if participant.get("icon") else None
            icon_room = icon.width + icon_factory.SIDE_ICON_GAP if icon is not None else 0.0
            label = text_factory.build_text(participant["label"], f"participant:{participant['id']}",
                                            theme.LABEL_SIZE, max_width=column_width - 0.6 - icon_room)
            box = RoundedRectangle(corner_radius=0.14, width=min(column_width - 0.3, label.width + icon_room + 0.6),
                                   height=HEAD_HEIGHT).set_stroke(stroke, 3.5)
            box.set_fill(theme.NODE_FILL, opacity=1).move_to([x, HEAD_Y, 0])
            icon_factory.place_beside(icon, label, box.get_center())
            lifeline = DashedLine([x, HEAD_Y - HEAD_HEIGHT / 2, 0], [x, LIFELINE_BOTTOM, 0],
                                  color=theme.GROUP_STROKE, stroke_width=2)
            item = VGroup(lifeline, box, label, *([icon] if icon is not None else []))
            item.d2v_outline = box
            self.objects[participant["id"]] = item
        messages = data["messages"]
        step = (FIRST_MESSAGE_Y - LAST_MESSAGE_Y) / max(1, len(messages))
        for index, message in enumerate(messages):
            y = FIRST_MESSAGE_Y - step * (index + 0.5)
            start_x, end_x = self.column_x[message["from"]], self.column_x[message["to"]]
            is_reply = message.get("kind") == "reply"
            if start_x == end_x:
                loop_height = min(MAX_SELF_LOOP_HEIGHT, step * 0.6)
                arrow = CurvedArrow([start_x, y, 0], [start_x, y - loop_height, 0], angle=-2.6, color=theme.EDGE)
            else:
                arrow = Arrow([start_x, y, 0], [end_x, y, 0], buff=0.05, stroke_width=3, color=theme.EDGE,
                              max_tip_length_to_length_ratio=0.12)
            if is_reply:
                arrow.set_stroke(opacity=0.7)
            label = text_factory.build_text(message["label"], f"message:{message['id']}", theme.SMALL_SIZE,
                                            theme.TEXT_MUTED if is_reply else theme.TEXT,
                                            max_width=max(2.0, abs(end_x - start_x) - 0.3))
            label.move_to([(start_x + end_x) / 2 + (0.9 if start_x == end_x else 0), y + 0.22, 0])
            item = VGroup(arrow, text_factory.add_backing(label))
            item.d2v_outline = arrow
            item.d2v_arrow = arrow
            self.objects[message["id"]] = item

    def on_show(self, event: dict) -> list[Animation]:
        animations = []
        for mobject in self.find_objects(event["targets"]):
            if self.is_on_screen(mobject):
                continue
            if hasattr(mobject, "d2v_arrow"):
                animations.append(Succession(GrowArrow(mobject.d2v_arrow), FadeIn(mobject[1])))
            else:
                animations.append(FadeIn(mobject, shift=0.15 * DOWN))

        return animations

    def _build_lost_mark(self, message: VGroup) -> VGroup:
        """A red X on a message's arrow, between its label and its head; under the arrow when the label leaves no room
        there."""

        # a line across the whole message struck through its own label, "(lost)" included
        arrow, label = message.d2v_arrow, message[1]
        start, end = arrow.get_start(), arrow.get_end()
        direction = 1.0 if end[0] >= start[0] else -1.0
        label_edge = label.get_right()[0] if direction > 0 else label.get_left()[0]
        free_from = label_edge + direction * LOST_MARK_GAP
        free_to = end[0] - direction * ARROW_TIP_ROOM
        is_room_on_arrow = (free_to - free_from) * direction >= 2 * LOST_MARK_HALF and start[0] != end[0]
        if is_room_on_arrow:
            centre = [(free_from + free_to) / 2, start[1], 0]
        else:
            # beside the label there is no room: the X hangs under the arrow, three quarters of the way along
            along = arrow.point_from_proportion(0.75)
            centre = [along[0], arrow.get_bottom()[1] - LOST_MARK_GAP - LOST_MARK_HALF, 0]
        half = LOST_MARK_HALF
        mark = VGroup(*[Line([centre[0] - half, centre[1] - side * half, 0], [centre[0] + half, centre[1] + side * half, 0],
                             color=theme.CROSS_OUT, stroke_width=base_scene.CROSS_OUT_STROKE_WIDTH)
                        for side in (1, -1)])

        return mark

    def on_cross_out(self, event: dict) -> list[Animation]:
        """A message crossed out is lost on its way: its arrow and label dimmed, a red X on the arrow beside the label;
        a participant is crossed out as any part is."""

        animations, other_target_list = [], []
        for target, mobject in zip(event["targets"], self.find_objects(event["targets"])):
            if not hasattr(mobject, "d2v_arrow"):
                other_target_list.append(target)
                continue
            mark = self._build_lost_mark(message=mobject)
            animations += [mobject.animate.fade(1 - base_scene.CROSS_OUT_OPACITY), Create(mark)]
        if other_target_list:
            animations += super().on_cross_out({**event, "targets": other_target_list})

        return animations

    def on_send(self, event: dict) -> list[Animation]:
        """Draw the message if it is not drawn yet, and send a token along it."""

        message = self.find_objects([event["message"]])[0]
        token = Dot(radius=0.12, color=theme.ACCENT).move_to(message.d2v_arrow.get_start())
        travel = Succession(FadeIn(token, run_time=0.1), MoveAlongPath(token, message.d2v_arrow.copy(), run_time=0.8),
                            FadeOut(token, run_time=0.1))
        if self.is_on_screen(message):
            return [travel]

        return [Succession(GrowArrow(message.d2v_arrow), FadeIn(message[1])), travel]
