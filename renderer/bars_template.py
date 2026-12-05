"""A bar chart that tells its point: each bar grows from the baseline when shown, its value on top, its label under."""

from __future__ import annotations

from manim import DOWN, UP, Animation, FadeIn, GrowFromEdge, Line, Rectangle, VGroup

import text_factory
import theme
from base_scene import TimelineScene

CHART_WIDTH = 11.0                                            # inside the content width
BASELINE_Y = -2.2                                             # where every bar stands
MAX_BAR_HEIGHT = 4.4                                          # the tallest bar, leaving room for its value above
# the lowest a bar is drawn, about 30 px: bars of 20 and 1 beside a million were 5 px lines on the baseline with their
# values sitting on them; a visible bar with its value above it reads as "small", the scale cannot show smaller
MIN_BAR_HEIGHT = 0.22
BAR_SHARE = 0.6                                               # of each bar's slot; the rest is the gap
BAR_STYLES = ("primary", "secondary", "success", "warning", "muted")  # bar colours, left to right, cycling


def _rush_to_full(progress: float) -> float:
    """A growth that is almost done in its first few percent: a scene's first sampled frame lies a fraction of a second
    in, and with an even or a gentler curve the bars stood a third high and the frame checked 13% to 41% of a tall
    screen."""

    return 1.0 - (1.0 - progress) ** 40


def _format_value(value: float) -> str:
    return f"{value:,.0f}" if value == int(value) else f"{value:,.2f}".rstrip("0").rstrip(".")


class BarsScene(TimelineScene):
    """Objects: one per bar id: the bar, its value above it and its label under the baseline."""

    def build_objects(self, data: dict) -> None:
        bars = data["bars"]
        chart_width = theme.fit_width(CHART_WIDTH)
        slot = chart_width / len(bars)
        tallest = max(max(bar["amount"] for bar in bars), 1e-9)
        baseline = Line([-chart_width / 2, BASELINE_Y, 0], [chart_width / 2, BASELINE_Y, 0], color=theme.EDGE,
                        stroke_width=3)
        self.add(baseline)
        if data.get("unit"):
            unit = text_factory.build_text(data["unit"], "unit", theme.SMALL_SIZE, theme.TEXT_MUTED)
            unit.next_to(baseline, DOWN, buff=0.75)
            self.add(unit)
        for index, bar in enumerate(bars):
            x = -chart_width / 2 + slot * (index + 0.5)
            height = max(MIN_BAR_HEIGHT, MAX_BAR_HEIGHT * bar["amount"] / tallest)
            colour = theme.find_style_stroke(BAR_STYLES[index % len(BAR_STYLES)])
            block = Rectangle(width=slot * BAR_SHARE, height=height, stroke_width=0)
            block.set_fill(colour, opacity=0.9).move_to([x, BASELINE_Y + height / 2, 0])
            value = text_factory.build_text(bar.get("amount_label") or _format_value(bar["amount"]),
                                            f"value:{bar['id']}", theme.LABEL_SIZE, weight="BOLD",
                                            max_width=slot - 0.1)
            value.next_to(block, UP, buff=0.12)
            label = text_factory.build_text(bar["label"], f"bar:{bar['id']}", theme.SMALL_SIZE, theme.TEXT_MUTED,
                                            max_width=slot - 0.1)
            label.next_to([x, BASELINE_Y, 0], DOWN, buff=0.18)
            item = VGroup(block, value, label)
            item.d2v_outline = block
            item.d2v_parts = (block, value, label)
            self.objects[bar["id"]] = item

    def on_show(self, event: dict) -> list[Animation]:
        """A bar grows up from the baseline; its label and value fade in with it."""

        animations = []
        for mobject in self.find_objects(event["targets"]):
            if self.is_on_screen(mobject):
                continue
            block, value, label = mobject.d2v_parts
            # a fast start: with an even growth over the whole animation, the scene's first half-second showed bars a few pixels
            # high and the frame covered 13% of a tall screen; with this curve they stand at about 80% by then
            rate = _rush_to_full
            animations += [GrowFromEdge(block, DOWN, rate_func=rate), FadeIn(value, shift=0.2 * UP, rate_func=rate),
                           FadeIn(label, rate_func=rate)]
            self.add(mobject)

        return animations
