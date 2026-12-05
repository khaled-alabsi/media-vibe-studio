"""A laid-out diagram: boxes, groups and arrows at the positions the layout step computed, revealed and animated."""

from __future__ import annotations

import numpy as np
from manim import (Animation, Circle, Create, DashedVMobject, Dot, Ellipse, FadeIn, FadeOut, Line, MoveAlongPath,
                   Polygon, RoundedRectangle, Succession, Triangle, VGroup, VMobject)

import icon_factory
import text_factory
import theme
from base_scene import TimelineScene

TIP_LENGTH = 0.22                                             # the arrowhead's length in Manim units
LINE_SAMPLES = 40                                             # points read along an arrow to see if it crosses its label
BUBBLE_MAX_WIDTH = 3.6                                        # a speech bubble's words wrap before this
BADGE_Z_INDEX = 5                                            # a value badge is drawn over everything else
LABEL_BOX_MARGIN = 0.08                                      # a label nearer a box's outline than this is on it
LABEL_LINE_GAP = 0.08                                        # a lifted label's bottom sits this far above its arrow
CIRCLE_LINE_HEIGHT = 0.5                                     # one label line's height when fitting it in a circle
TOKEN_RADIUS = 0.13                                          # a travelling message's dot
ICON_SIZE = 0.85                                              # a part's icon height; with ICON_GAP it fills the
ICON_GAP = 0.15                                               # extra row the layout gives (ICON_ROW_HEIGHT 1.0)


def _point(xy: list[float]) -> np.ndarray:
    return np.array([xy[0], xy[1], 0.0])


def _build_shape(node: dict) -> VMobject:
    width, height, shape = node["width"], node["height"], node.get("shape", "box")
    stroke = theme.find_style_stroke(node.get("style"))
    if shape == "circle":
        outline = Circle(radius=max(width, height) / 2)
    elif shape == "diamond":
        outline = Polygon([0, height / 2, 0], [width / 2, 0, 0], [0, -height / 2, 0], [-width / 2, 0, 0])
    elif shape == "cylinder":
        body = RoundedRectangle(corner_radius=0.05, width=width, height=height * 0.82).shift(-height * 0.09 * np.array([0, 1, 0]))
        top = Ellipse(width=width, height=height * 0.24).move_to([0, height * 0.32, 0])
        outline = VGroup(body, top)
    elif shape == "round":
        outline = RoundedRectangle(corner_radius=min(height / 2, 0.45), width=width, height=height)
    else:
        outline = RoundedRectangle(corner_radius=0.14, width=width, height=height)
    outline.set_stroke(color=stroke, width=3.5).set_fill(theme.NODE_FILL, opacity=1)

    return outline.move_to([node["x"], node["y"], 0])


def _build_value_badge(text: str,
                       text_id: str) -> VGroup:
    """A small pill in the accent colour with the value in it, in the background's colour so it reads on the accent."""

    label = text_factory.build_text(text, text_id, theme.SMALL_SIZE, theme.BACKGROUND, weight="BOLD")
    pill = RoundedRectangle(corner_radius=0.18, width=label.width + 0.3, height=label.height + 0.22, stroke_width=0)
    pill.set_fill(theme.ACCENT, opacity=1)
    label.move_to(pill.get_center())
    badge = VGroup(pill, label)
    badge.set_z_index(BADGE_Z_INDEX)                             # over the arrows that pass the box's corner

    return badge


def _build_bubble(text: str,
                  text_id: str) -> VGroup:
    """A rounded speech bubble with a small tail at its lower left, the words inside."""

    words = text_factory.build_wrapped_text(text, text_id, theme.SMALL_SIZE * 1.1, BUBBLE_MAX_WIDTH)
    body = RoundedRectangle(corner_radius=0.25, width=words.width + 0.5, height=words.height + 0.35)
    body.set_stroke(theme.TEXT, 2.5).set_fill(theme.NODE_FILL, 1)
    tail = Polygon(body.get_corner(np.array([-1, -1, 0])) + np.array([0.3, 0.02, 0]),
                   body.get_corner(np.array([-1, -1, 0])) + np.array([0.65, 0.02, 0]),
                   body.get_corner(np.array([-1, -1, 0])) + np.array([0.15, -0.3, 0]))
    tail.set_stroke(theme.TEXT, 2.5).set_fill(theme.NODE_FILL, 1)
    words.move_to(body.get_center())
    bubble = VGroup(tail, body, words)
    bubble.set_z_index(BADGE_Z_INDEX)

    return bubble


def _overlaps(first: VMobject,
              second: VMobject) -> bool:
    """Whether two parts' boxes overlap or come closer than LABEL_BOX_MARGIN: a label touching an outline reads as on it."""

    margin = LABEL_BOX_MARGIN
    return (first.get_left()[0] - margin < second.get_right()[0] and second.get_left()[0] < first.get_right()[0] + margin
            and first.get_bottom()[1] - margin < second.get_top()[1]
            and second.get_bottom()[1] < first.get_top()[1] + margin)


def _move_off_boxes(label: VMobject,
                    path: VMobject,
                    node_boxes: list[VMobject]) -> None:
    """A label drawn full size in a diagram scaled down can land on a box ("hot water" over Group head's bottom
    edge). Such a label moves to the middle of its arrow, beside a vertical arrow or above a horizontal one."""

    if not any(_overlaps(label, box) for box in node_boxes):
        return
    start, end = path.get_start(), path.get_end()
    middle = path.point_from_proportion(0.5)
    is_vertical = abs(end[1] - start[1]) > abs(end[0] - start[0])
    if is_vertical:
        label.move_to(middle + np.array([label.width / 2 + LABEL_LINE_GAP * 2, 0, 0]))
    else:
        label.move_to(middle + np.array([0, label.height / 2 + LABEL_LINE_GAP * 2, 0]))


def _step_aside_from_arrows(label: VMobject,
                            box: VMobject,
                            paths: list[VMobject]) -> None:
    """A group's name sits in its top-left corner, where an arrow coming into the group can run through it
    ("Portafilter" crossed by the hot-water arrow). The name steps right of the arrows that cross it, or left of them
    when the right side has no room inside the group."""

    crossing_x = []
    for path in paths:
        for step in range(LINE_SAMPLES + 1):
            point = path.point_from_proportion(step / LINE_SAMPLES)
            if (label.get_left()[0] - LABEL_LINE_GAP <= point[0] <= label.get_right()[0] + LABEL_LINE_GAP
                    and label.get_bottom()[1] <= point[1] <= label.get_top()[1]):
                crossing_x.append(point[0])
    if not crossing_x:
        return
    room_right = box.get_right()[0] - 0.15 - (max(crossing_x) + LABEL_LINE_GAP * 2)
    if room_right >= label.width:
        label.shift((max(crossing_x) + LABEL_LINE_GAP * 2 - label.get_left()[0]) * np.array([1, 0, 0]))
    elif min(crossing_x) - LABEL_LINE_GAP * 2 - label.width >= box.get_left()[0] + 0.15:
        label.shift((min(crossing_x) - LABEL_LINE_GAP * 2 - label.get_right()[0]) * np.array([1, 0, 0]))
    else:
        # no room inside the group on either side: the name stands just outside its left edge, level with its top
        label.next_to(box, np.array([-1, 0, 0]), buff=0.12).align_to(box, np.array([0, 1, 0]))


def _lift_off_own_line(label: VMobject,
                       path: VMobject) -> None:
    """Graphviz can put a label right on its arrow; its background patch then hid the arrow's middle. A label whose
    arrow runs through it moves up until its bottom clears the line."""

    samples = [path.point_from_proportion(step / LINE_SAMPLES) for step in range(LINE_SAMPLES + 1)]
    inside = [point for point in samples
              if abs(point[0] - label.get_center()[0]) <= label.width / 2 and label.get_bottom()[1] - 0.05
              <= point[1] <= label.get_top()[1] + 0.05]
    if not inside:
        return
    start, end = path.get_start(), path.get_end()
    if abs(end[1] - start[1]) > abs(end[0] - start[0]):
        # a vertical arrow: lifting would push the label into the box above; it steps aside instead
        label.shift((max(point[0] for point in inside) + LABEL_LINE_GAP - label.get_left()[0]) * np.array([1, 0, 0]))
    else:
        label.shift((max(point[1] for point in inside) + LABEL_LINE_GAP - label.get_bottom()[1]) * np.array([0, 1, 0]))


def _build_edge_path(edge: dict) -> VMobject:
    points = [_point(xy) for xy in edge["points"]]
    path = VMobject(stroke_color=theme.EDGE, stroke_width=3)
    if len(points) >= 4 and (len(points) - 1) % 3 == 0:
        for index in range(0, len(points) - 1, 3):
            path.add_cubic_bezier_curve(points[index], points[index + 1], points[index + 2], points[index + 3])
    else:
        path.set_points_as_corners(points)

    return path


def _build_tip(path: VMobject, tip_xy: list[float] | None) -> VMobject:
    end = _point(tip_xy) if tip_xy else path.get_end()
    before = path.get_end() if tip_xy else path.point_from_proportion(0.97)
    direction = end - before
    angle = float(np.arctan2(direction[1], direction[0])) if np.linalg.norm(direction) > 1e-6 else 0.0
    tip = Triangle(fill_color=theme.EDGE, fill_opacity=1, stroke_width=0).scale(TIP_LENGTH / 2)
    tip.rotate(angle - np.pi / 2).move_to(end - direction / max(np.linalg.norm(direction), 1e-6) * TIP_LENGTH / 3)

    return tip


class DiagramScene(TimelineScene):
    """Objects: one per node id, group id and edge id (`A->B`)."""

    def build_objects(self, data: dict) -> None:
        self.group_children = {group["id"]: group.get("children", []) for group in data.get("groups", [])}
        self.edges_by_ends = {}
        for group in data.get("groups", []):
            box = RoundedRectangle(corner_radius=0.2, width=group["width"], height=group["height"])
            box = DashedVMobject(box.set_stroke(color=theme.GROUP_STROKE, width=2.5), num_dashes=60)
            box.move_to([group["x"], group["y"], 0])
            label = text_factory.build_text(group["label"], f"group:{group['id']}", theme.SMALL_SIZE,
                                            theme.TEXT_MUTED, max_width=group["width"] - 0.3)
            label.next_to(box.get_corner([-1, 1, 0]), [0, -1, 0], buff=0.12).align_to(box, [-1, 0, 0]).shift([0.15, 0, 0])
            item = VGroup(box, label)
            item.d2v_outline = box
            self.objects[group["id"]] = item
        for node in data.get("nodes", []):
            outline = _build_shape(node)
            # a diamond's label sits in its middle, where the outline leaves only half its width at the label's height
            # and a circle's, at its middle, the chord left beside the label's own lines
            room = node["width"] - 0.25
            if node.get("shape") == "diamond":
                room = node["width"] / 2
            elif node.get("shape") == "circle":
                square_room = max(0.0, node["width"] ** 2 - (CIRCLE_LINE_HEIGHT * len(node["lines"])) ** 2)
                room = max(0.5, square_room ** 0.5 - 0.1)
            label = text_factory.build_lines_text(node["lines"], f"node:{node['id']}", theme.LABEL_SIZE,
                                                  max_width=room)
            label.move_to(outline.get_center())
            parts = [outline, label]
            if node.get("icon"):
                # the layout made the box one icon row taller, then scaled the whole diagram to fit the frame: the
                # icon and its gap shrink with that scale, as the box did, so they never push into the label
                scale = min(1.0, float(data.get("scale", 1.0)))
                icon = icon_factory.build_icon(node["icon"], theme.find_style_stroke(node.get("style")), ICON_SIZE * scale)
                stack = VGroup(icon, label).arrange([0, -1, 0], buff=ICON_GAP * scale)
                stack.move_to(outline.get_center())
                parts.append(icon)
            item = VGroup(*parts)
            item.d2v_outline = outline
            self.objects[node["id"]] = item
        for edge in data.get("edges", []):
            path = _build_edge_path(edge)
            parts = [DashedVMobject(path, num_dashes=24) if edge.get("dashed") else path]
            if edge.get("arrow", True):
                parts.append(_build_tip(path, edge.get("tip")))
            if edge.get("label") and edge.get("label_pos"):
                label = text_factory.build_text(edge["label"], f"edge:{edge['id']}", theme.SMALL_SIZE,
                                                theme.TEXT_MUTED, max_width=3.2)
                label.move_to(_point(edge["label_pos"]))
                node_boxes = [self.objects[part["id"]].d2v_outline
                              for part in [*data.get("nodes", []), *data.get("groups", [])]]
                _lift_off_own_line(label, path)
                _move_off_boxes(label, path, node_boxes)
                parts.append(text_factory.add_backing(label))
            item = VGroup(*parts)
            item.d2v_outline = parts[0]
            item.d2v_path = path
            item.d2v_label_text = edge.get("label") or ""
            self.objects[edge["id"]] = item
            self.edges_by_ends[(edge["from"], edge["to"])] = edge["id"]
        paths = [self.objects[edge["id"]].d2v_path for edge in data.get("edges", [])]
        for group in data.get("groups", []):
            box, label = self.objects[group["id"]][0], self.objects[group["id"]][1]
            _step_aside_from_arrows(label, box, paths)

    def _expand_targets(self, targets: list[str]) -> list[str]:
        """A group shown brings its children and the edges between them, unless they are on screen already."""

        expanded = []
        for target in targets:
            expanded.append(target)
            children = self.group_children.get(target, [])
            expanded += children
            expanded += [edge_id for (start, end), edge_id in self.edges_by_ends.items()
                         if start in children and end in children]

        return list(dict.fromkeys(expanded))

    def on_show(self, event: dict) -> list[Animation]:
        animations = []
        for target in self._expand_targets(event["targets"]):
            mobject = self.find_objects([target])[0]
            if self.is_on_screen(mobject):
                continue
            if hasattr(mobject, "d2v_path"):
                animations.append(Create(mobject))
            else:
                animations.append(self.appear(mobject, FadeIn(mobject, scale=0.92)))

        return animations

    def on_connect(self, event: dict) -> list[Animation]:
        return self.on_show(event)

    def on_set_value(self, event: dict) -> list[Animation]:
        """A live value on a box's top-right corner ("3 orders"): it appears with the first set_value and changes on
        each later one, so a number the narration counts up is seen counting."""

        animations = []
        badges = self.__dict__.setdefault("value_badges", {})
        for target in event["targets"]:
            node = self.objects[target]
            badge = _build_value_badge(str(event.get("label") or ""), f"value:{target}")
            # the top-left corner: arrows leave a box from its right side or its bottom, so a badge on the top-right
            # corner hid a short outgoing arrow ("i = 2" over the arrow to Check)
            badge.move_to(node.d2v_outline.get_corner(np.array([-1, 1, 0])))
            old = badges.get(target)
            badges[target] = badge
            node.add(badge)
            if old is not None:
                # the old value leaves, then the new one comes: morphing one text into the other scrambled the
                # letters for a moment ("out: 1 2 3" garbled); the faded badge stays in the group, unseen
                animations.append(Succession(FadeOut(old, run_time=0.3), FadeIn(badge, scale=1.3)))
            else:
                animations.append(FadeIn(badge, scale=1.3))

        return animations

    def on_say(self, event: dict) -> list[Animation]:
        """A speech bubble above a box with the words it says; it leaves when the next animation starts."""

        animations = []
        for target in event["targets"]:
            bubble = _build_bubble(str(event.get("text") or ""), f"say:{target}")
            outline = self.objects[target].d2v_outline
            bubble.next_to(outline, np.array([0, 1, 0]), buff=0.08).align_to(outline, np.array([-1, 0, 0]))
            bubble.shift(np.array([outline.width * 0.45, 0, 0]))
            # kept inside the content area: a box at the right edge gets its bubble pulled in
            overflow = bubble.get_right()[0] - theme.CONTENT_HALF_WIDTH
            if overflow > 0:
                bubble.shift(np.array([-overflow, 0, 0]))
            if bubble.get_top()[1] > theme.CONTENT_TOP:
                bubble.next_to(outline, np.array([0, -1, 0]), buff=0.08)
            self.animation_bubbles.append(bubble)
            animations.append(FadeIn(bubble, scale=0.8))

        return animations

    def on_send(self, event: dict) -> list[Animation]:
        """A message token travels from one node to another, along their arrow when there is one; an arrow not drawn
        yet is drawn first, so a token never moves over empty space (as a message chart's send does)."""

        edge_id = self.edges_by_ends.get((event["from"], event["to"]))
        if edge_id is not None and not self.is_on_screen(self.objects[edge_id]):
            draw_arrow = self.on_show({"targets": [edge_id]})
            return [Succession(*draw_arrow, *self._build_travel(event, edge_id))]

        return self._build_travel(event, edge_id)

    def _build_travel(self,
                      event: dict,
                      edge_id: str | None) -> list[Animation]:
        """The token's trip from one node to the other, along their arrow, or a straight line when there is none."""

        if edge_id is not None:
            path = self.objects[edge_id].d2v_path
        else:
            start, end = self.find_objects([event["from"], event["to"]])
            path = Line(start.get_center(), end.get_center())
        token = Dot(radius=TOKEN_RADIUS, color=theme.ACCENT).move_to(path.get_start())
        arrow_label = getattr(self.objects[edge_id], "d2v_label_text", "") if edge_id is not None else ""
        # the arrow saying the same words already says them ("yes" travelling onto the arrow's "yes" read "yes ye.");
        # other words ride under the token, away from the arrow's own label above the line
        if event.get("label") and event["label"].strip().lower() != (arrow_label or "").strip().lower():
            tag = text_factory.build_text(event["label"], f"token:{event['from']}->{event['to']}", theme.SMALL_SIZE,
                                          theme.ACCENT, max_width=2.6)
            tag.next_to(token, [0, -1 if arrow_label else 1, 0], buff=0.08)
            token = VGroup(token, tag)

        return [Succession(FadeIn(token, run_time=0.15), MoveAlongPath(token, path, run_time=0.7),
                           FadeOut(token, run_time=0.15))]
