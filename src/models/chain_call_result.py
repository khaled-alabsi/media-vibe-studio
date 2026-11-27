"""What one chain call produced, as process facts only.

The chain loop's counterpart of the agent loop's run result: `outcome` says how the CALL ended, never
whether the record is good. A validator answers that, from the call log and the record on disk, after
the call has returned.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

__all__ = ["ChainCallResult"]


@dataclass
class ChainCallResult:
    outcome: str                                # completed | error
    detail: str = ""                            # the exception, when the call raised
    duration_s: float = 0.0
    parsed: dict[str, Any] | None = None        # the structured answer, or None when nothing parsed
    text: str = ""                              # what the model SAID, outside any tool call
    thinking: str = ""                          # what it thought, when the client kept it
    finish_reason: str = ""                     # `stop`, `length`, ... as the host reported it
    parsing_error: str = ""
    answer_channel: str = ""                    # `tool_call` or `text`: which spelling the answer came in
    prompt_tokens: int | None = None
    output_tokens: int | None = None
    prompt_duration_s: float | None = None
    output_duration_s: float | None = None
    first_token_s: float | None = None          # seconds until the first thought or word streamed
    is_output_estimated: bool = False           # the output tokens are counted from the streamed words, not the host's
    model: str = ""                             # the model that answered, as `provider:name`

    @staticmethod
    def _compute_rate(tokens: int | None,
                      seconds: float | None) -> float | None:
        """Tokens per second, or `None` where a count or a time is missing."""

        if tokens is None or not seconds or seconds <= 0:
            return None

        return round(tokens / seconds, 1)

    def as_speed_dict(self) -> dict[str, Any]:
        """Which model answered and how fast, for each line of `calls.jsonl`."""

        return {"model": self.model, "promptTokens": self.prompt_tokens, "outputTokens": self.output_tokens,
                "outputTokensEstimated": self.is_output_estimated,
                "promptDurationS": self.prompt_duration_s, "outputDurationS": self.output_duration_s,
                "firstTokenS": self.first_token_s,
                "promptTokPerS": self._compute_rate(tokens=self.prompt_tokens, seconds=self.prompt_duration_s),
                "outputTokPerS": self._compute_rate(tokens=self.output_tokens, seconds=self.output_duration_s)}

    def as_dict(self) -> dict[str, Any]:
        """The process facts the run store keeps per attempt. The bodies stay in the call log."""

        return {"outcome": self.outcome, "detail": self.detail, "durationS": round(self.duration_s, 1),
                "modelCalls": 1, "toolCalls": 0, "finishReason": self.finish_reason,
                "promptTokens": self.prompt_tokens, "outputTokens": self.output_tokens}

    def as_call_log(self) -> dict[str, Any]:
        """Everything the host returned that the client kept, for the call log a validator reads."""

        return {"outcome": self.outcome, "detail": self.detail, "parsed": self.parsed, "text": self.text,
                "thinking": self.thinking, "finishReason": self.finish_reason,
                "parsingError": self.parsing_error, "answerChannel": self.answer_channel,
                "durationS": round(self.duration_s, 1), **self.as_speed_dict()}
