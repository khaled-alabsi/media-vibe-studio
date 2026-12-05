"""An announcer style as its file in `assets/announcer-styles/` holds it: the voice, each kind of line with its voice numbers and
shaping, and the sound cues and the music laid around the lines."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class _StyleFile(BaseModel):
    """The shape every part of a style file has: camelCase keys, and a misspelled key is an error."""

    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, extra="forbid")


class AnnouncerVoiceSpec(_StyleFile):
    """The voice engine and the stock voice the style speaks with."""

    engine: str                                               # `zonos3`: the engine that takes per-line numbers
    voice: str                                                # the stock voice's first name (`Thaddeus`)


class AnnouncerCompressSpec(_StyleFile):
    """A compressor on a line: what is louder than `threshold_db` is pulled down by `ratio`."""

    threshold_db: float
    ratio: float = Field(gt=1)


class AnnouncerEchoSpec(_StyleFile):
    """Repeats of a line: `repeats` of them, each `delay_s` later and `feedback` times as loud as the one before."""

    delay_s: float = Field(gt=0)
    feedback: float
    repeats: int = Field(ge=1)
    level: float


class AnnouncerShapeSpec(_StyleFile):
    """How a spoken line is changed after the voice: pitch, speed, loudness, compression, hall and echo."""

    pitch_semitones: float = 0.0
    tempo: float = Field(default=1.0, gt=0)
    gain_db: float = 0.0
    compress: AnnouncerCompressSpec | None = None
    reverb_wet: float = Field(default=0.0, ge=0)
    echo: AnnouncerEchoSpec | None = None


class AnnouncerKindSpec(_StyleFile):
    """One kind of line the person can give an animation (a hushed start, a shouted name) and how it is spoken."""

    id: str
    title: str                                                # what the page's menu shows
    use_for: str                                              # one line on when the kind fits
    controls: dict[str, float]                                # ZONOS3-Mini's numbers for the whole line
    seed: int                                                 # the same line comes out the same again
    span_controls: dict[str, float] = Field(default_factory=dict)   # numbers on the line's name only; none for no span
    shape: AnnouncerShapeSpec
    pause_after_s: float = Field(ge=0)                        # the quiet after the line


class AnnouncerSoundCueSpec(_StyleFile):
    """A sound of the library laid at a moment of the opening: `start`, `end`, or `<kind>#<number>.start` / `.end`, the
    line of that kind counted from 1 among the lines of its kind."""

    sound: str                                                # an id of the sound library (kind `announcer`)
    at: str
    offset_s: float = 0.0
    gain_db: float
    fade_in_s: float = Field(default=0.0, ge=0)
    fade_out_s: float = Field(default=0.0, ge=0)
    length_s: float | None = None                             # play only this much of the sound
    align: str = "start"                                      # `end`: the sound's end lands on the moment


class AnnouncerMusicCueSpec(_StyleFile):
    """The music of the style: starts at a moment, fades out at the end of the opening and ducks under the voice."""

    sound: str
    at: str
    offset_s: float = 0.0
    gain_db: float
    fade_out_s: float = Field(ge=0)
    duck_db: float = Field(le=0)


class AnnouncerStyleSpec(_StyleFile):
    """One announcer style."""

    id: str
    title: str
    place: int                                                # its place in the menu, the first is 1
    summary: str                                              # one sentence the menu shows
    who: str                                                  # who the announcer is, in plain words
    voice: AnnouncerVoiceSpec
    first_line_at_s: float = Field(ge=0)                      # the quiet before the first line
    tail_after_last_line_s: float = Field(ge=0)               # the sound left after the last line
    loudness_lufs: float = -18.0                              # how loud the finished opening is made overall (plain narration sits below it)
    kinds: list[AnnouncerKindSpec]
    sounds: list[AnnouncerSoundCueSpec]
    music: list[AnnouncerMusicCueSpec]
