"""What the fact critic returns about a script: the wrong facts and the unclear or missing steps it finds, by animation."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class FactIssue(BaseModel):
    scene: str = Field(description="the scene id the animation belongs to")
    animation: int = Field(description="the animation number within that scene")
    kind: Literal["wrong_fact", "unclear_step", "missing_step", "other"]
    severity: Literal["minor", "major"] = Field(description="major: a viewer would learn something false, or could "
                                                            "not follow the explanation")
    detail: str = Field(description="what is wrong, one sentence")
    fix: str = Field(description="what the animation should say instead, one sentence")


class FactCheckRecord(BaseModel):
    issues: list[FactIssue] = Field(default_factory=list, description="empty when the narration is right and clear")
    summary: str = Field(description="one sentence on how right and clear the narration is")
