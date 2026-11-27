"""What the vision reviewer returns about one scene's keyframes: the visual faults it sees, by animation."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class ReviewIssue(BaseModel):
    animation: int = Field(description="the animation number the message names before the still the fault is seen in")
    kind: Literal["overlap", "cut_off", "unreadable", "empty", "mismatch", "clutter", "generic", "other"]
    severity: Literal["minor", "major"] = Field(description="major: a viewer cannot follow the picture")
    detail: str = Field(description="what is wrong and where on the frame, one sentence")


class ReviewRecord(BaseModel):
    issues: list[ReviewIssue] = Field(default_factory=list, description="empty when every frame is clear")
    summary: str = Field(description="one sentence on how well the frames show the narration")
