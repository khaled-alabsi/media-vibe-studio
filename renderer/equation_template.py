"""An equation worked step by step: each step is LaTeX, written, transformed into the next, and boxed to emphasise."""

from __future__ import annotations

from manim import Animation, FadeIn, FadeOut, MathTex, SurroundingRectangle, TransformMatchingTex, VGroup, Write

import tall_card
import theme
from base_scene import TimelineScene
from layout_probe import TEXT_ID_ATTRIBUTE

EQUATION_SIZE = 60                                            # Manim font size of a step
TALL_MAX_SCALE = 2.2                                          # a tall frame: the most a step is made larger
EQUATION_MAX_WIDTH = 12.0                                     # a long step is scaled down to fit
STEP_Y = 0.4                                                  # every step is drawn on this line
NOTE_GAP = 0.6                                                # a step's note sits this far under it


class EquationScene(TimelineScene):
    """Objects: one per step id. All steps share one line; `transform` turns the shown one into the next."""

    def build_objects(self, data: dict) -> None:
        is_tall = theme.is_tall_frame()
        step_y = (theme.CONTENT_TOP + theme.CONTENT_BOTTOM) / 2 if is_tall else STEP_Y
        formula_list = [MathTex(step["latex"], font_size=EQUATION_SIZE, color=theme.TEXT) for step in data["steps"]]
        # tall: every step is scaled by one factor, so the widest fills the card's width (at most TALL_MAX_SCALE times
        # its size) and the steps stay one size as they turn into each other; at 60 one step filled 18% of the
        # screen's height
        tall_scale = 1.0
        if is_tall:
            self.add(tall_card.build_tall_card())
            tall_scale = min(TALL_MAX_SCALE, tall_card.measure_inner_width() / max(formula.width for formula in formula_list))
        for step, formula in zip(data["steps"], formula_list):
            if is_tall:
                formula.scale(tall_scale)
            elif formula.width > theme.fit_width(EQUATION_MAX_WIDTH):
                formula.scale_to_fit_width(theme.fit_width(EQUATION_MAX_WIDTH))
            formula.move_to([0, step_y, 0])
            setattr(formula, TEXT_ID_ATTRIBUTE, f"step:{step['id']}")
            formula.d2v_text = step["latex"]
            formula.d2v_line_count = 1
            self.objects[step["id"]] = formula

    def on_write(self, event: dict) -> list[Animation]:
        return [Write(formula) for formula in self.find_objects(event["targets"]) if not self.is_on_screen(formula)]

    def on_transform(self, event: dict) -> list[Animation]:
        """Turn the step on screen into the next one, keeping the symbols they share in place."""

        source, target = self.find_objects([event["from"], event["to"]])
        animations = [TransformMatchingTex(source, target)]
        box = self.objects.pop(f"box:{event['from']}", None)
        if box is not None:
            animations.append(FadeOut(box))

        return animations

    def on_box(self, event: dict) -> list[Animation]:
        """Draw an accent box around a step, the way a teacher circles a result."""

        boxes = []
        for target, formula in zip(event["targets"], self.find_objects(event["targets"])):
            box = SurroundingRectangle(formula, color=theme.ACCENT, buff=0.2, corner_radius=0.1)
            self.objects[f"box:{target}"] = box
            boxes.append(box)

        return [FadeIn(VGroup(*boxes))] if boxes else []
