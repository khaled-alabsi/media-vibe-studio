"""What the creative worker returns about a video: ideas that make it richer in content, design, structure and position,
each one aimed at the worker who owns it."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

# the worker each area belongs to: the scriptwriter owns what is said and in which order, the director what is drawn and where
SCRIPTWRITER_STAGE = "scriptwriter"
DIRECTOR_STAGE = "director"
STAGE_OF_AREA = {"content": SCRIPTWRITER_STAGE, "structure": SCRIPTWRITER_STAGE,
                 "design": DIRECTOR_STAGE, "position": DIRECTOR_STAGE}
MIN_PROPOSALS = 3                                             # fewer is kept and said, never refused
MAX_PROPOSALS = 12                                            # more is cut to the first twelve


class CreativeProposal(BaseModel):
    area: Literal["content", "design", "structure", "position"] = Field(
        description="what the idea changes: `content` (what is said or shown as a fact, a quote, a voice, a clip), `design` "
                    "(the tool or template that shows it, its look), `structure` (the order the viewer learns things in), "
                    "`position` (where on the frame the main picture and the words go)")
    scene: str = Field(description="the scene id the idea is about, unchanged; empty for an idea about the whole video")
    animation: int | None = Field(default=None, description="the animation number within that scene, when the idea is about "
                                                            "one animation; leave it out otherwise")
    idea: str = Field(description="one concrete sentence: what to add or change, naming the resource file, the tool or "
                                  "template, or the place on the screen; a content idea names the source line or resource "
                                  "it rests on")
    why: str = Field(description="one sentence: what the viewer gains")
    stage: Literal["scriptwriter", "director"] = Field(
        description="the worker who owns the idea: `scriptwriter` for content and structure, `director` for design and "
                    "position")


class CreativeRecord(BaseModel):
    proposals: list[CreativeProposal] = Field(default_factory=list,
                                              description="3 to 12 proposals, the best first; empty only when `summary` "
                                                          "says why nothing would improve the video")
    summary: str = Field(description="one sentence on what makes the video richer, or why nothing would")
