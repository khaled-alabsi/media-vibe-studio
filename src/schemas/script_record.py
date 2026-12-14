"""What the scriptwriter returns: every scene's narration, cut into animations, each animation with what should appear."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

# the moods a voice can speak an animation in: the five emotion tags of the Turkish voice that has them, and the levels of
# expression the others are given
AnimationMood = Literal["neutral", "calm", "happy", "surprised", "sad", "angry", "warm", "excited", "serious", "curious", "unsure"]


class ScriptAnimation(BaseModel):
    """One or two spoken sentences, the picture that goes with them, and the mood they are spoken in."""

    text: str = Field(description="what the narrator says: one spoken thought, at most 40 words in up to 4 short "
                                  "sentences")
    cue: str = Field(description="what appears or moves on screen while it is said, at most 15 words")
    mood: AnimationMood = Field(default="calm", description="how the voice says it: neutral (no mood at all), calm, happy, surprised, sad, angry, warm, excited, "
                                                             "serious, curious or unsure (hesitant, reluctantly accepting a result)")
    speaker: str = Field(default="narrator", description="who says it: `narrator`, or the id of one of the "
                                                         "`characters`, who speaks in a voice of their own")
    term: str = Field(default="", description="always empty")
    repeat: int = Field(default=1, ge=1, le=3, description="how many times the animation is said, with a pause between "
                                                           "for the viewer to say it along: 2 for a word or sentence "
                                                           "a learner repeats after a native; 1 for every other animation")
    hold: float = Field(default=0.0, ge=0.0, le=3.0, description="seconds of quiet after the animation's words, while what "
                                                                 "it wrote stays on the screen, so the viewer takes in "
                                                                 "a step before the next one: about 1.5 after each "
                                                                 "worked step of a calculation or a new rule; 0 for "
                                                                 "every other animation")
    recording: str = Field(default="", pattern=r"^(resource:[^@\s]+@\d+(\.\d+)?-\d+(\.\d+)?)?$",
                           description="the real person's own voice instead of a spoken voice: a cut of one of the "
                                       "request's sound or video files, as `resource:<file>@<from>-<to>` in seconds "
                                       "into the file, at most 20 s long, such as "
                                       "`resource:audio-norris-2007.m4a@12.5-19.0`; `text` is then the exact words "
                                       "heard in that cut, for the subtitles; empty for every animation the voice says")
    subtitle: str = Field(default="", description="the words shown as subtitles instead of `text`, when the video is "
                                                  "read in another language than it is spoken in; empty for every "
                                                  "other animation")


class ScriptCharacter(BaseModel):
    """A person (or a talking thing) who says some animations in a voice of their own, besides the narrator."""

    id: str = Field(description="a short lowercase id the animations name as their `speaker`, such as `ayse`")
    name: str = Field(description="the character's name as the viewer knows it, such as `Ayşe`")
    voice: Literal["female", "male"] = Field(description="which kind of voice speaks them")
    language: str = Field(default="", description="the language this character speaks when it is not the video's, as "
                                                  "a code such as `de`: a native who says the words a language "
                                                  "lesson teaches; its animations are written in that language and "
                                                  "spoken by its own voice; empty: the video's language")
    face: str = Field(default="", description="the face of the request's list that shows this character on screen, "
                                              "talking while it speaks, such as `young-woman-mia`; its voice and its "
                                              "sex give the character's voice; empty: no face, the narrator's "
                                              "picture shows them")


class ScriptScene(BaseModel):
    id: str = Field(description="the scene id from the outline, unchanged")
    animations: list[ScriptAnimation]


class ScriptRecord(BaseModel):
    """The scriptwriter's whole answer: one entry per outline scene, in outline order."""

    characters: list[ScriptCharacter] = Field(default_factory=list, description="0 to 3 characters who talk besides "
                                                                                "the narrator; empty when only the "
                                                                                "narrator speaks")
    scenes: list[ScriptScene]
