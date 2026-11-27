"""What the final critic returns about the joined video: what breaks at each cut between two scenes."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class CutIssue(BaseModel):
    cut: int = Field(description="the cut's number, as numbered in the request")
    kind: Literal["jump", "renamed", "recoloured", "repeat", "other"]
    severity: Literal["minor", "major"] = Field(description="major: a viewer loses the thread at this cut")
    scene_to_redo: str = Field(description="the scene id, of the two at this cut, whose picture should change")
    detail: str = Field(description="what breaks at the cut, one sentence")
    fix: str = Field(description="what that scene's picture should do instead, one sentence")


class FinalReviewRecord(BaseModel):
    issues: list[CutIssue] = Field(default_factory=list, description="empty when every cut flows")
    summary: str = Field(description="one sentence on how well the scenes follow each other")
