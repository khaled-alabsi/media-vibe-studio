"""The voice numbers one line is spoken with: ZONOS3-Mini's controls, the seed, and the controls of some of the line's words."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ControlledLineSpec:
    controls: dict[str, float]                                # the voice's numbers for the whole line (`speaking_rate`, `pitch_std`, ...)
    seed: int                                                 # the same text, voice and seed give the same saying
    control_spans: list[dict] | None = None                   # {start, end, controls} by character place, for a word that is stressed
