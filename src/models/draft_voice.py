"""The voices a draft stands in for: an expensive final voice, the fast Kokoro voice that speaks its draft, and how many
times as long the final voice speaks the same words."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class DraftVoiceSpec:
    kokoro_voice: str                                         # the fast voice the draft is spoken in
    pace: float                                               # times as long the final voice speaks the same words as `kokoro_voice` at 1.0
    measured_speed: float                                     # the speed the final voice spoke at in that measure; a project at another speed rescales `pace`


# Each pace is measured with `scripts/measure_voice_pace.py`: the spoken seconds (silences over 0.25 s left out) of a
# finished video's lines divided by the same lines spoken by the Kokoro voice at speed 1.0. A voice with no entry here
# has no measured pace and no stand-in: the draft speaks it as it is.
DRAFT_VOICES = {
    # 40 lines of the finished video `qwen-flash-speed-lab/full/video-2`: 302.5 s of Chatterbox against 272.7 s of
    # Kokoro bf_isabella, ratio 1.109 (per line 0.86 to 1.40); Chatterbox spoke at its default speed 1.25
    "chatterbox-copy": DraftVoiceSpec(kokoro_voice="bf_isabella", pace=1.109, measured_speed=1.25),
}
