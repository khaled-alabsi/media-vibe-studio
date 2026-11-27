"""A plain text card: the stand-in for a scene whose visuals could not be made, showing its narration as text."""

from __future__ import annotations

import text_factory
import theme
from base_scene import TimelineScene

BODY_MAX_WIDTH = 11.5                                         # the body wraps inside the content area


class CardScene(TimelineScene):
    """Objects: `body`. The header carries the scene title."""

    def build_objects(self, data: dict) -> None:
        body = text_factory.build_wrapped_text(data["body"], "body", theme.BODY_SIZE,
                                                theme.fit_width(BODY_MAX_WIDTH))
        if body.height > theme.CONTENT_TOP - theme.CONTENT_BOTTOM:
            body.scale_to_fit_height(theme.CONTENT_TOP - theme.CONTENT_BOTTOM)
        body.move_to([0, (theme.CONTENT_TOP + theme.CONTENT_BOTTOM) / 2, 0])
        self.objects["body"] = body
