"""What the planner returns: the video's title and its scenes, each with what it teaches and how it is shown."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

import config

# the web templates are named by their contract files, so a new one is offered without a change here
VisualKind = Literal[config.TEMPLATE_NAMES]


class OutlineScene(BaseModel):
    """One scene of the outline."""

    id: str = Field(description="s01-intro style: `s`, two digits in order, a dash, a few kebab-case words")
    title: str = Field(description="the scene's heading as the viewer reads it, at most 48 characters")
    role: Literal["intro", "agenda", "body", "summary"] = Field(description="intro first, agenda (if any) right after it, "
                                                                            "summary last, body between")
    goal: str = Field(description="what the viewer understands after this scene, one sentence")
    context: str = Field(default="", description="what the viewer already knows when this scene starts that makes it "
                                                 "make sense, and the earlier scene it follows from, one sentence")
    visual_kind: VisualKind = Field(description="the template that shows it best")
    target_seconds: float = Field(description="how long the scene should speak, in seconds")
    key_terms: list[str] = Field(default_factory=list, description="terms this scene introduces")
    source_refs: list[str] = Field(default_factory=list,
                                   description="for a document input: the paragraph ids (p001...) this scene uses")


class IntroductionPlan(BaseModel):
    """How the video opens, planned before any scene: what makes the viewer want to watch, and what they will get."""

    question: str = Field(description="a question to the viewer about something from their life, ending in ?")
    situation: str = Field(description="the everyday situation where the viewer meets it, one sentence")
    topic: str = Field(description="the field and the thing by their real names, with the terms the video will use")
    promise: str = Field(description="what this video will follow and show, one compact sentence")
    opening_image: str = Field(default="", description="the picture the video opens on, one sentence an image model "
                                                       "can draw: what the topic looks like in life, with no text "
                                                       "or letters in it")


class AgendaStop(BaseModel):
    """One stop of the video's route: a few words, and the scenes that make it."""

    label: str = Field(description="the stop's name in a few words, at most 24 characters")
    scenes: list[str] = Field(description="the ids of the scenes this stop covers, in order")


class AgendaPlan(BaseModel):
    """Where the video goes, shown as a route after the intro and again, briefly, at the start of each later stop."""

    stops: list[AgendaStop] = Field(description="3 to 5 stops (one per body scene when there are only one or two) "
                                                "that cover every body scene once, in order")


class OutlineRecord(BaseModel):
    """The planner's whole answer."""

    title: str = Field(description="the video's title")
    audience: str = Field(description="who the video is for, in a few words")
    presenter: str = Field(default="", description="the name of the presenter's face from the request's presenter "
                                                   "list (the face also decides the voice the narration is spoken "
                                                   "in), the face the request names, or \"\" when the video has none")
    learning_goals: list[str] = Field(description="two to four things the viewer can do or explain afterwards")
    introduction: IntroductionPlan | None = Field(default=None,
                                                  description="how the intro scene opens the video; required when "
                                                              "the outline has an intro scene")
    agenda: AgendaPlan | None = Field(default=None,
                                      description="the video's stops, shown by the agenda scene; required when the "
                                                  "outline has an agenda scene")
    scenes: list[OutlineScene]
