"""What the voice-line check found for one spoken animation, and what it knows about its server during a narration pass."""

from __future__ import annotations

from dataclasses import dataclass

# the three outcomes, each its own word: a check that never ran is not a check that passed
STATE_PASSED = "passed"                                       # the words heard match the line
STATE_FAILED = "failed"                                       # the words heard still did not match after every re-speaking
STATE_NOT_RUN = "not_run"                                     # nobody wrote the line down: no server named, or it did not answer


@dataclass(frozen=True)
class VoiceLineCheckResult:
    state: str                                                # STATE_PASSED, STATE_FAILED or STATE_NOT_RUN
    attempt_count: int                                        # how many times the line was spoken; 1 is the first saying alone
    match_share: float                                        # the share of the line's words heard in order; 0.0 when not run
    extra_share: float                                        # the words heard beyond the line, as a share of its words
    heard_text: str                                           # what the server wrote down from the last saying; "" when not run
    detail: str                                               # the words missed when failed, why it did not run when not run


@dataclass
class VoiceCheckRunState:
    not_run_detail: str = ""                                  # why no line of this narration pass can be checked, once known
