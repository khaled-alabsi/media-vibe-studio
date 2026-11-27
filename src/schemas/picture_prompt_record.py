"""What the picture writer returns: the detailed description an image model draws one picture from."""

from __future__ import annotations

from pydantic import BaseModel, Field


class PicturePromptRecord(BaseModel):
    description: str = Field(description="the whole description: the first sentence names the thing and its look in "
                                         "under 20 words, then its parts, materials, colours, size, angle, light, "
                                         "counts and any writing word for word")
    note: str = Field(default="", description="one sentence when you changed or questioned the designer's words; "
                                              "empty otherwise")
