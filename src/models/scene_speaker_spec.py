"""Who speaks a scene's animations, and in which voice and language."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class SceneSpeakerSpec:
    voices: dict[str, str] = field(default_factory=dict)      # speaker id -> the voice that says its animations; "narrator" is the default
    languages: dict[str, str] = field(default_factory=dict)   # speaker id -> the language its animations are said in; the scene's when absent
    personality: str = ""                                     # the voice personality whose settings speak every mood; "": the default table
