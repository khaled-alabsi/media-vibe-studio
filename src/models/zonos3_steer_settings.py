"""How ZONOS3-Mini's emotion numbers are released over one line: full strength at the start, then a ramp down to a share of it."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class Zonos3SteerSettings(BaseModel):
    """Zyphra's "steer then hold": the emotion numbers run at full strength for `onset_seconds` of speech, fall in a straight
    line to `hold` times their strength over `ramp_seconds`, and stay there. A number left out is Zyphra's own default for it
    (onset 4 s, ramp 1 s, hold 0.35)."""

    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, extra="forbid", frozen=True)

    hold: float | None = Field(default=None, ge=0, le=1)                   # the share of the emotion that stays; 1 is no release
    onset_seconds: float | None = Field(default=None, ge=0, le=600)        # seconds of speech at full strength
    ramp_seconds: float | None = Field(default=None, ge=0, le=600)         # seconds the fall to `hold` takes; 0 is a step
