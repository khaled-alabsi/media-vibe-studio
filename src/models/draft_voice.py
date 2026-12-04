"""The measured pace of an expensive final voice: the fast Kokoro voice that speaks its draft, and how many times as long the
final voice speaks the same words."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class DraftVoiceSpec:
    voice: str                                                # the final voice's id without its speed (`chatterbox-copy`)
    engine: str                                               # the engine that speaks it (`chatterbox`): the same id under another engine is another voice
    kokoro_voice: str                                         # the fast voice the draft is spoken in
    pace: float                                               # times as long the final voice speaks the same words as `kokoro_voice` at speed 1.0
    measured_speed: float                                     # the speed the final voice spoke at in that measure; a project at another speed rescales `pace`
    line_count: int                                           # how many lines the pace was measured on
    source_run: str                                           # the run folder whose `03_audio` was measured
