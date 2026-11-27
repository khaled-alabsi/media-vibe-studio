# <!-- sync: seed/agent_client.agent_result v1 -->
"""What one agent invocation produced - process facts only, never a decision.

Its own module, and not merely tidiness: a node needs this TYPE to annotate what it holds, and it
must be able to get it without importing the runner. Otherwise the layer rule "only a service runs
an agent" cannot be asserted mechanically - every node that stores a result would trip it.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from langchain_core.messages import BaseMessage

__all__ = ["AgentRunResult", "was_cut_at_output_cap"]


# What a provider calls the way a turn ended - OpenAI-compatible hosts, then Ollama - and the value
# both spell when the max-output-tokens cap ended it.
_FINISH_KEYS = ("finish_reason", "done_reason")
_CUT_AT_CAP = "length"


@dataclass
class AgentRunResult:
    """What one agent invocation produced, as process facts only."""

    # `outcome` describes how the invocation ended, never whether the artifact is good. A validator
    # answers that, from disk, after this returns.

    outcome: str                     # completed | limit | timeout | error
    detail: str = ""
    duration_s: float = 0.0
    model_calls: int = 0
    tool_calls: int = 0
    messages: list[BaseMessage] = field(default_factory=list)
    tool_call_log: list[dict[str, Any]] = field(default_factory=list)

    def as_dict(self) -> dict[str, Any]:
        return {"outcome": self.outcome, "detail": self.detail,
                "durationS": round(self.duration_s, 1), "modelCalls": self.model_calls,
                "toolCalls": self.tool_calls}


def was_cut_at_output_cap(message: BaseMessage) -> bool:
    """Whether the provider ended this turn at its output cap - so nothing after it was generated."""

    # A thinking model spends the cap on its reasoning first, so a cut turn has no answer and no tool
    # call - which is also exactly what a worker that chose to stop looks like. The two are told
    # apart only by this field, and a caller that does not read it reports a completion of nothing.

    metadata = getattr(message, "response_metadata", None) or {}

    return any(metadata.get(key) == _CUT_AT_CAP for key in _FINISH_KEYS)
