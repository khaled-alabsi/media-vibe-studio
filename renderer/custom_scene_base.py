"""The base LLM-written scene code builds on: it returns animations per animation, and the harness plays them in time."""

from __future__ import annotations

from manim import Animation, AnimationGroup, Succession

import text_factory
import theme
from base_scene import TimelineScene


class SnapshotStep(AnimationGroup):
    """One step of a custom animation that, when it ends and before the next step begins, has the scene note its texts."""

    def __init__(self,
                 *animations: Animation,
                 recording_scene: TimelineScene,
                 animation_index: int):
        super().__init__(*animations)
        self.recording_scene = recording_scene
        self.animation_index = animation_index

    def finish(self) -> None:
        super().finish()
        # an animation's steps play as one animation, so its end was the only moment checked: two counters drawn over each
        # other through a whole step ("Looks: 2" on "Looks: 3") passed
        self.recording_scene.record_event_snapshot(animation_index=self.animation_index)


class CustomScene(TimelineScene):
    """Fill `setup_scene` (optional) and `animation_1`, `animation_2`, ... each returning a list of animations.

    A flat list plays together; a list of lists plays its groups one after another. `self.label(...)` makes a text in
    the theme's font that the layout check can see."""

    def build_objects(self, data: dict) -> None:
        setup = getattr(self, "setup_scene", None)
        if setup is not None:
            setup()

    def label(self, text: str, size: float = theme.BODY_SIZE, color: str | None = None, max_width: float | None = None):
        # 12 units of the wide frame's 13.2 wide content; a tall frame's content is narrower, so the same share of it
        wrap_width = max_width if max_width is not None else theme.fit_width(12.0)
        return text_factory.build_wrapped_text(text, f"custom:{len(text)}:{text[:12]}", size, wrap_width, color)

    def on_custom_animation(self, event: dict) -> list[Animation]:
        steps = getattr(self, f"animation_{event['index']}")() or []
        if all(isinstance(step, Animation) for step in steps):
            return [AnimationGroup(*steps)] if steps else []
        step_lists = [list(step) if isinstance(step, (list, tuple)) else [step] for step in steps]
        # every step but the last notes its texts as it ends; the last step's picture is the animation-end snapshot
        groups = [SnapshotStep(*step_list, recording_scene=self, animation_index=event["animation"])
                  for step_list in step_lists[:-1]]
        last_step = steps[-1]
        groups.append(AnimationGroup(*last_step) if isinstance(last_step, (list, tuple)) else last_step)

        return [Succession(*groups)]
