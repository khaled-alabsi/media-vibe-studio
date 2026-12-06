"""One animation of speech asked of a voice engine: what is said, in which voice, and how."""

from __future__ import annotations

from dataclasses import dataclass

from models.zonos3_steer_settings import Zonos3SteerSettings


@dataclass(frozen=True)
class SpeechRequest:
    engine: str                                               # the voice engine's name (`kokoro`, `piper`, `chatterbox`, ...)
    voice: str                                                # the engine's voice name
    text: str                                                 # the words the voice is given
    speed: float                                              # 1.0 is the voice's own pace
    language: str                                             # `en`, `de`, `tr`
    mood: str                                                 # an animation's mood, which an engine that acts moods follows
    exaggeration: float | None = None                         # Chatterbox's delivery; None: the mood's setting is used
    cfg_weight: float | None = None                           # Chatterbox's delivery; None: the mood's setting is used
    personality: str = ""                                     # a voice personality (`iri`) whose settings speak the mood; "": the default table
    controls: dict[str, float] | None = None                  # ZONOS3-Mini's numbers for this line, in place of its mood's; None: the mood's
    seed: int | None = None                                   # ZONOS3-Mini's seed for this line; None: the program's own
    control_spans: list[dict] | None = None                   # ZONOS3-Mini's numbers on some words: [{start, end, controls}] by character place
    steer: Zonos3SteerSettings | None = None                  # ZONOS3-Mini's release of its numbers over the line; None: none sent
