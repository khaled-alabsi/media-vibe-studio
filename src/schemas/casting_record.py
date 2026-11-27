"""What the casting agent returns: for each picture it was shown, whether a viewer would name what it stands for."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class LookDecision(BaseModel):
    id: str = Field(description="the id the request gives the picture, unchanged")
    decision: Literal["keep", "recast"] = Field(description="keep: a viewer with the sound off would name what it "
                                                            "stands for; recast: they would not")
    critique: str = Field(description="what a viewer sees in the picture, and why it does or does not show the thing, "
                                      "one sentence")
    new_look: str = Field(default="", description="for a recast: `object:<everyday words>` (a thing, or a "
                                                  "person as `object:<who> <tone> skin`), "
                                                  "`photo:<2 to 4 plain words>`, `make:<1 to 4 plain words>` (a "
                                                  "common thing an image model draws, never numbers or text), "
                                                  "`icon:<name>`, or \"\" for no picture; \"\" for a keep")


class CastingRecord(BaseModel):
    looks: list[LookDecision] = Field(description="one entry per picture shown, in the request's order")
