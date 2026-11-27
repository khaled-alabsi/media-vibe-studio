"""Which output kind a request's own words ask for: a fixed word rule, never a model call."""

from __future__ import annotations

import re

from models import output_kind

# Checked in this order, so "an animation without voice" is an animation; words that match none ask for a video.
ANIMATION_WORDS = re.compile(r"\b(?:animation|animate|animated|animiert|gif)\b", re.IGNORECASE)
SILENT_WORDS = re.compile(r"\b(?:without (?:a )?voice|without narration|without sound|no voice|no narration|silent|"
                          r"mute|ohne stimme|ohne ton|ohne sprecher|stumm)\b", re.IGNORECASE)
# An image is asked for only by a request that OPENS with the ask: "a video about kafka with diagrams" is a video.
IMAGE_OPENING = re.compile(r"^\s*(?:(?:create|make|draw|generate|give me)\s+(?:a|an|one)\s+"
                           r"(?:diagram|image|picture|illustration|infographic|still|png)|"
                           r"erstelle\s+ein(?:e|en)?\s+(?:bild|diagramm)|zeichne)\b", re.IGNORECASE)
KIND_RULES = ((output_kind.ANIMATION, ANIMATION_WORDS),
              (output_kind.SILENT, SILENT_WORDS),
              (output_kind.IMAGE, IMAGE_OPENING))


def detect_output_kind(text: str) -> tuple[str, str]:
    """Give me the kind the request's words ask for, and the words that chose it; a video and "" when none do."""

    for kind, pattern in KIND_RULES:
        match = pattern.search(text)
        if match:
            matched_words = " ".join(match.group(0).split())

            return kind, matched_words

    return output_kind.DEFAULT_OUTPUT_KIND, ""
