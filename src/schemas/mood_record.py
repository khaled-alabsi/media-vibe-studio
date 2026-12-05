"""What the mood director returns: for each line it was asked about, what kind of line it is and the mood it is said in."""

from __future__ import annotations

from pydantic import BaseModel, Field


class LineMood(BaseModel):
    id: str = Field(description="the id the request gives the line, unchanged")
    kind: str = Field(description="what kind of line it is: `greeting`, `number`, `question`, `goodResult`, `badResult`, "
                                  "`goodbye` or `fact`")
    mood: str = Field(description="the mood the voice personality says this line in: calm, happy, surprised, sad, angry, "
                                  "warm, excited, serious, curious or unsure")


class MoodRecord(BaseModel):
    moods: list[LineMood] = Field(description="one entry for each line the request lists, in the request's order")
