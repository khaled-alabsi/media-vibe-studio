"""What the author returns: the book a video is made from, its story, its people and its sections of paragraphs."""

from __future__ import annotations

from pydantic import BaseModel, Field


class ContentPerson(BaseModel):
    name: str = Field(description="the person's name, as the story says it")
    who: str = Field(description="who they are and what they want, one sentence")


class ContentSection(BaseModel):
    heading: str = Field(description="what the section is about, a few words")
    paragraphs: list[str] = Field(min_length=1, description="one fact, step or example per paragraph, in plain words")


class ContentRecord(BaseModel):
    title: str = Field(description="the book's title, which can be the video's")
    audience: str = Field(description="who the video is for, a few words")
    story: str = Field(description="who meets the subject, where, and why it matters to them; a few sentences")
    people: list[ContentPerson] = Field(default_factory=list, description="the people the story names; empty for none")
    sections: list[ContentSection] = Field(min_length=1, description="the whole content, in the order a newcomer "
                                                                     "needs it")
