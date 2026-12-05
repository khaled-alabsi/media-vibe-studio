"""A function plot: axes, curves sampled by the compile step, points, tangents, and a dot that traces a curve."""

from __future__ import annotations

from manim import Animation, Axes, Create, Dot, FadeIn, Line, MoveAlongPath, Succession, VGroup, VMobject

import text_factory
import theme
from base_scene import TimelineScene

AXES_WIDTH = 10.5                                             # the plot area's width in Manim units
AXES_HEIGHT = 5.2                                             # the plot area's height in Manim units
AXES_CENTER = [0.3, -0.15, 0]                                 # leaves room left for the y label
TALL_AXES_MARGIN = 1.2                                        # a tall frame's plot is this much narrower than its content
CURVE_COLORS = ("#38bdf8", "#a78bfa", "#4ade80", "#fb923c")   # sky, violet, green, orange: curve i takes colour i


class PlotScene(TimelineScene):
    """Objects: `axes`, one per function id, point id and tangent id."""

    def build_objects(self, data: dict) -> None:
        spec = data["axes"]
        # the wide frame has 2.7 units beside the plot for the labels; a tall frame is too narrow to spare them, so the
        # plot takes the content's width less a margin and the x label stands above the axis' end instead
        is_tall = theme.is_tall_frame()
        axes_width = 2 * theme.CONTENT_HALF_WIDTH - TALL_AXES_MARGIN if is_tall else AXES_WIDTH
        axes_center = [0.0, AXES_CENTER[1], 0] if is_tall else AXES_CENTER
        self.axes = Axes(x_range=spec["x_range"], y_range=spec["y_range"], x_length=axes_width, y_length=AXES_HEIGHT,
                         axis_config={"color": theme.EDGE, "include_numbers": True, "font_size": 30},
                         tips=False).move_to(axes_center)
        parts = [self.axes]
        if spec.get("x_label"):
            x_label = text_factory.build_text(spec["x_label"], "axis:x", theme.SMALL_SIZE, theme.TEXT_MUTED, max_width=3)
            if is_tall:
                x_label.next_to(self.axes.x_axis.get_end(), [0, 1, 0], buff=0.15, aligned_edge=[1, 0, 0])
            else:
                x_label.next_to(self.axes.x_axis.get_end(), [1, 0, 0], buff=0.25)
            parts.append(x_label)
        if spec.get("y_label"):
            y_label = text_factory.build_text(spec["y_label"], "axis:y", theme.SMALL_SIZE, theme.TEXT_MUTED, max_width=3)
            y_label.next_to(self.axes.y_axis.get_end(), [0, 1, 0], buff=0.15)
            parts.append(y_label)
        self.objects["axes"] = VGroup(*parts)
        self.curves = {}
        for index, function in enumerate(data.get("functions", [])):
            curve = VMobject(stroke_color=CURVE_COLORS[index % len(CURVE_COLORS)], stroke_width=4)
            curve.set_points_smoothly([self.axes.c2p(x, y) for x, y in function["samples"]])
            self.curves[function["id"]] = (curve, function["samples"])
            item = VGroup(curve)
            if function.get("label"):
                label = text_factory.build_text(function["label"], f"function:{function['id']}", theme.SMALL_SIZE,
                                                CURVE_COLORS[index % len(CURVE_COLORS)], max_width=3.5)
                if is_tall:                       # no room beside the curve's end: the label stands over it, ending there
                    label.next_to(curve.get_end(), [0, 1, 0], buff=0.1, aligned_edge=[1, 0, 0])
                else:
                    label.next_to(curve.get_end(), [1, 0, 0], buff=0.1)
                item.add(label)
            item.d2v_outline = curve
            self.objects[function["id"]] = item
        for point in data.get("points", []):
            dot = Dot(self.axes.c2p(point["x"], point["y"]), radius=0.1, color=theme.ACCENT)
            item = VGroup(dot)
            if point.get("label"):
                label = text_factory.build_text(point["label"], f"point:{point['id']}", theme.SMALL_SIZE, theme.ACCENT,
                                                max_width=3)
                label.next_to(dot, [0, 1, 0], buff=0.12)
                item.add(label)
            self.objects[point["id"]] = item
        for tangent in data.get("tangents", []):
            half = tangent.get("half_width", 1.0)
            start = self.axes.c2p(tangent["x"] - half, tangent["y"] - half * tangent["slope"])
            end = self.axes.c2p(tangent["x"] + half, tangent["y"] + half * tangent["slope"])
            line = Line(start, end, color=theme.ACCENT, stroke_width=3)
            line.d2v_outline = line
            self.objects[tangent["id"]] = line

    def on_plot(self, event: dict) -> list[Animation]:
        animations = []
        for mobject in self.find_objects(event["targets"]):
            if not self.is_on_screen(mobject):
                animations.append(Create(mobject))

        return animations

    def on_trace(self, event: dict) -> list[Animation]:
        """A dot runs along a curve from `x_from` to `x_to`, the way a value changes as x moves."""

        _, samples = self.curves[event["function"]]
        low, high = sorted([event["x_from"], event["x_to"]])
        section_points = [self.axes.c2p(x, y) for x, y in samples if low <= x <= high]
        if not section_points:
            raise ValueError(f"the dot on `{event['function']}` has no sampled point between x {low} and x {high}")
        if event["x_from"] > event["x_to"]:
            section_points.reverse()
        path = VMobject()
        if len(section_points) > 2:
            path.set_points_smoothly(section_points)
        else:
            path.set_points_as_corners(section_points)
        dot = Dot(section_points[0], radius=0.12, color=theme.ACCENT)
        self.objects[f"tracer:{event['function']}"] = dot

        return [Succession(FadeIn(dot, run_time=0.1), MoveAlongPath(dot, path, run_time=0.9))]
