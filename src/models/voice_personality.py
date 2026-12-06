"""A voice personality as its file in `assets/voice-personalities/` holds it: who the speaker is, which mood each kind of line
gets, and how each voice engine speaks every mood."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel

from models.zonos3_steer_settings import Zonos3SteerSettings

LINE_KINDS = ("greeting", "number", "question", "goodResult", "badResult", "goodbye", "fact")   # the kinds of line a personality sets a mood for


class _PersonalityFile(BaseModel):
    """The shape every part of a personality file has: camelCase keys, and a misspelled key is an error."""

    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, extra="forbid")


class PersonalityKindMoodSettings(_PersonalityFile):
    """The mood a personality gives each kind of line."""

    greeting: str
    number: str
    question: str
    good_result: str
    bad_result: str
    goodbye: str
    fact: str


class PersonalityDeliverySettings(_PersonalityFile):
    """How Chatterbox speaks one mood: `exaggeration` (higher is livelier) and `cfg_weight` (lower follows the voice's own
    pace)."""

    exaggeration: float
    cfg_weight: float


class PersonalityExampleItem(_PersonalityFile):
    """One example line of a personality, with the kind of line it is and the mood it is said in."""

    kind: str
    mood: str
    text: str


class VoicePersonalitySpec(_PersonalityFile):
    """One voice personality."""

    id: str
    title: str
    place: int                                                # its place in the menu, the first is 1
    summary: str                                              # one sentence the menu shows
    who: str                                                  # who the speaker is, in plain words
    voice_note: str                                           # which voice it was made from and what else it works with
    speed: float = Field(gt=0)                                # times the voice's own pace
    mood_by_kind: PersonalityKindMoodSettings
    rules: list[str]                                          # when each mood is used, as the people who write the lines read them
    chatterbox: dict[str, PersonalityDeliverySettings]              # per mood
    qwen3_tts: dict[str, str]                                 # per mood, the English sentence Qwen3-TTS is told ("" for none)
    zonos3: dict[str, dict[str, float]]                       # per mood, ZONOS3-Mini's emotion numbers
    zonos3_steer: Zonos3SteerSettings | None = None           # how ZONOS3-Mini's numbers are released over a line; None: the program's default
    examples: list[PersonalityExampleItem]
