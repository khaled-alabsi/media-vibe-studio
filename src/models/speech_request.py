"""One animation of speech asked of a voice engine: what is said, in which voice, and how."""

from __future__ import annotations

from dataclasses import dataclass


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
