"""What the scriptwriter returns: every scene's narration, cut into beats, each beat with what should appear."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

# the moods a voice can speak a beat in: the five emotion tags of the Turkish voice that has them, and the levels of
# expression the others are given
BeatMood = Literal["calm", "happy", "surprised", "sad", "angry", "warm", "excited", "serious", "curious"]


class ScriptBeat(BaseModel):
    """One or two spoken sentences, the picture that goes with them, and the mood they are spoken in."""

    text: str = Field(description="what the narrator says: one spoken thought, at most 40 words in up to 4 short "
                                  "sentences")
    cue: str = Field(description="what appears or moves on screen while it is said, at most 15 words")
    mood: BeatMood = Field(default="calm", description="how the voice says it: calm, happy, surprised, sad, angry, warm, excited, "
                                                             "serious or curious")
    speaker: str = Field(default="narrator", description="who says it: `narrator`, or the id of one of the "
                                                         "`characters`, who speaks in a voice of their own")
    term: str = Field(default="", description="the new technical term this beat names for the first time, exactly "
                                              "as written in `text`, 1 to 3 words; the voice says it deeper, louder "
                                              "and with an echo; empty for a beat that names none")
    repeat: int = Field(default=1, ge=1, le=3, description="how many times the beat is said, with a pause between "
                                                           "for the viewer to say it along: 2 for a word or sentence "
                                                           "a learner repeats after a native; 1 for every other beat")
    hold: float = Field(default=0.0, ge=0.0, le=3.0, description="seconds of quiet after the beat's words, while what "
                                                                 "it wrote stays on the screen, so the viewer takes in "
                                                                 "a step before the next one: about 1.5 after each "
                                                                 "worked step of a calculation or a new rule; 0 for "
                                                                 "every other beat")


class ScriptCharacter(BaseModel):
    """A person (or a talking thing) who says some beats in a voice of their own, besides the narrator."""

    id: str = Field(description="a short lowercase id the beats name as their `speaker`, such as `ayse`")
    name: str = Field(description="the character's name as the viewer knows it, such as `Ayşe`")
    voice: Literal["female", "male"] = Field(description="which kind of voice speaks them")
    language: str = Field(default="", description="the language this character speaks when it is not the video's, as "
                                                  "a code such as `de`: a native who says the words a language "
                                                  "lesson teaches; its beats are written in that language and "
                                                  "spoken by its own voice; empty: the video's language")
    face: str = Field(default="", description="the face of the request's list that shows this character on screen, "
                                              "talking while it speaks, such as `young-woman-mia`; its voice and its "
                                              "sex give the character's voice; empty: no face, the narrator's "
                                              "picture shows them")


class ScriptScene(BaseModel):
    id: str = Field(description="the scene id from the outline, unchanged")
    beats: list[ScriptBeat]


class ScriptRecord(BaseModel):
    """The scriptwriter's whole answer: one entry per outline scene, in outline order."""

    characters: list[ScriptCharacter] = Field(default_factory=list, description="0 to 3 characters who talk besides "
                                                                                "the narrator; empty when only the "
                                                                                "narrator speaks")
    scenes: list[ScriptScene]
