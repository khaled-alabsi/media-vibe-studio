"""What the picture critic returns about one picture's description: accept it, send it back, or refuse the picture."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class PictureCritiqueRecord(BaseModel):
    decision: Literal["accept", "revise", "refuse"] = Field(
        description="accept: good enough to draw; revise: fix the points listed; refuse: the picture does not belong "
                    "in this video or this shot")
    missing: list[str] = Field(default_factory=list, description="what the description must add, one point each")
    out_of_context: list[str] = Field(default_factory=list,
                                      description="what does not fit the video or the shot, and what fits instead")
    reason: str = Field(description="one or two sentences: why this decision; for a refusal, what the scene designer "
                                    "should choose instead")
