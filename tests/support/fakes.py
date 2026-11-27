# <!-- sync: seed/support.fakes v1 -->
"""Scripted models for the test suite.

**Why this file exists rather than using a shipped fake.** `GenericFakeChatModel`,
`FakeMessagesListChatModel` and every other fake in
`langchain_core.language_models.fake_chat_models` inherit `bind_tools` from `BaseChatModel`, which
raises `NotImplementedError`. `create_agent` always binds its tools, so any agent test built on a
shipped fake fails inside the first model call - and, because a failed worker leaves nothing on disk,
the validator then rejects for "the artifact was not written" and the test PASSES for entirely the
wrong reason. That is the exact trap this suite has to avoid: a green test over a worker that never
ran.

`ScriptedChatModel` implements `bind_tools` and emits a scripted sequence, so a test can drive a real
agent loop - tool call, tool result, next message - deterministically and offline.
"""

from __future__ import annotations

import itertools
from typing import Any, Sequence

from langchain_core.callbacks import CallbackManagerForLLMRun
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.outputs import ChatGeneration, ChatResult

__all__ = ["ScriptedChatModel", "tool_call", "says", "cut_off", "writes_artifact"]


_call_seq = itertools.count(1)


def tool_call(name: str, **args: Any) -> AIMessage:
    """An assistant turn that calls one tool."""

    # The id must be UNIQUE per call. `add_messages` merges messages by id, so a fixed id like
    # `c_read_file` makes every repeated call to the same tool collapse into one - which silently caps
    # any loop a test is trying to build, and makes a second call to one tool look already answered.

    return AIMessage(content="", tool_calls=[{"name": name, "args": args,
                                              "id": f"call_{next(_call_seq)}",
                                              "type": "tool_call"}])


def says(text: str) -> AIMessage:
    """An assistant turn that just talks - which ends the agent loop."""

    return AIMessage(content=text)


def cut_off(thinking: str = "") -> AIMessage:
    """An assistant turn the provider ended at its output cap - thinking, and nothing after it."""

    # `finish_reason: length` is what an OpenAI-compatible host reports when `max_tokens` ran out. A
    # thinking model spends the cap on its reasoning first, so the answer and the tool call never came
    # - which is also exactly what a worker that chose to stop looks like.

    return AIMessage(content="", additional_kwargs={"reasoning_content": thinking},
                     response_metadata={"finish_reason": "length"})


def writes_artifact(relpath: str, content: str) -> AIMessage:
    """The common case: the worker writes its artifact."""

    return tool_call("write_artifact", relpath=relpath, content=content)


class ScriptedChatModel(BaseChatModel):
    """Replays `script` one entry per model call. The last entry repeats if the script runs out."""

    # `bind_tools` returns self and ignores the tools: the script already decides what is called, and
    # validating the tool schema is the framework's job, not this fake's.

    script: list[BaseMessage] = []
    calls: list[list[BaseMessage]] = []

    def bind_tools(self, tools: Sequence[Any], **kwargs: Any) -> "ScriptedChatModel":
        return self

    def _generate(self,
                  messages: list[BaseMessage],
                  stop: list[str] | None = None,
                  run_manager: CallbackManagerForLLMRun | None = None,
                  **kwargs: Any) -> ChatResult:
        index = len(self.calls)
        self.calls.append(list(messages))
        if not self.script:
            message: BaseMessage = says("")
        else:
            message = self.script[min(index, len(self.script) - 1)]

        return ChatResult(generations=[ChatGeneration(message=message)])

    @property
    def _llm_type(self) -> str:
        return "scripted"

    @property
    def call_count(self) -> int:
        return len(self.calls)


def scripted(*script: BaseMessage) -> ScriptedChatModel:
    """A fresh model per test - `calls` accumulates, so instances are never shared."""

    return ScriptedChatModel(script=list(script), calls=[])
