"""Reading one chat reply, and rendering one prompt as text. Pure functions, no I/O.

Hosts spell the same fact differently, so each fact is read in ONE function that checks the known
spellings in a fixed order and returns the first that is present. A reader that knows one spelling
reports "nothing there" against every other host, which looks exactly like the fact being absent.
"""

from __future__ import annotations

from typing import Any

from langchain_core.messages import BaseMessage

from utils import message_content_utils

__all__ = ["read_finish_reason", "mark_reply_looped", "mark_reply_timing", "read_token_usage",
           "render_message_as_text", "render_prompt_as_text", "ESTIMATED_CHARS_PER_TOKEN", "LOOPED"]

ESTIMATED_CHARS_PER_TOKEN = 4                                 # English text and JSON: about 4 characters a token

# Ollama says `done_reason`, an OpenAI-compatible host says `finish_reason`. Both use `length` for a
# reply the output cap ended.
_FINISH_KEYS = ("done_reason", "finish_reason")
# How a reply ended that the PROGRAM stopped mid-stream because it kept writing the same passage
# (`chains/structured_chain_runner.py`). No host writes this word.
LOOPED = "looped"
_NANOSECONDS = 1_000_000_000
# What the program measured on a streamed reply, for a host that reports no timing of its own (LM Studio's
# OpenAI-compatible route): seconds until the first word came, which is the prompt's reading, and seconds of the whole
# stream
_FIRST_TOKEN_KEY = "d2v_first_token_s"
_STREAM_KEY = "d2v_stream_s"


def _read_seconds(metadata: dict[str, Any],
                  key: str) -> float | None:
    value = metadata.get(key)

    return round(value / _NANOSECONDS, 3) if isinstance(value, (int, float)) else None


def read_finish_reason(message: BaseMessage) -> str:
    """How the host says this reply ended. Empty when it did not say."""

    metadata = getattr(message, "response_metadata", None) or {}
    for key in _FINISH_KEYS:
        if metadata.get(key):
            return str(metadata[key])

    return ""


def mark_reply_looped(message: BaseMessage) -> None:
    """The reply ends as a loop under every key `read_finish_reason` reads, so no key the host set can hide it."""

    for key in _FINISH_KEYS:
        message.response_metadata[key] = LOOPED


def mark_reply_timing(message: BaseMessage,
                      first_token_s: float | None,
                      stream_s: float) -> None:
    """Keep on the reply how long the first word took and how long the whole stream took, as the program measured."""

    message.response_metadata[_FIRST_TOKEN_KEY] = round(first_token_s, 3) if first_token_s is not None else None
    message.response_metadata[_STREAM_KEY] = round(stream_s, 3)


def read_token_usage(message: BaseMessage) -> dict[str, Any]:
    """Prompt and output tokens, and where the time went. `None` where neither the host nor the stream told."""

    usage = getattr(message, "usage_metadata", None) or {}
    metadata = getattr(message, "response_metadata", None) or {}
    prompt_tokens = usage.get("input_tokens", metadata.get("prompt_eval_count"))
    output_tokens = usage.get("output_tokens", metadata.get("eval_count"))
    # A reply the program ended early (a loop) never receives the stream's last chunk, which holds the host's counts, so
    # its speed was lost for exactly the slow calls. The words streamed are counted instead, at about 4 characters a
    # token, and the call line says it is an estimate.
    is_output_estimated = output_tokens is None and metadata.get(_STREAM_KEY) is not None
    if is_output_estimated:
        streamed_text = message_content_utils.read_message_text(message.content) + (
            message_content_utils.read_reasoning(message) or "")
        output_tokens = max(1, round(len(streamed_text) / ESTIMATED_CHARS_PER_TOKEN))
    prompt_duration_s = _read_seconds(metadata, "prompt_eval_duration")
    output_duration_s = _read_seconds(metadata, "eval_duration")
    first_token_s = metadata.get(_FIRST_TOKEN_KEY)
    stream_s = metadata.get(_STREAM_KEY)
    # The host's own timing wins; without it, the prompt's reading is the wait for the first word and the writing is
    # the rest of the stream
    if prompt_duration_s is None and first_token_s is not None:
        prompt_duration_s = first_token_s
    if output_duration_s is None and first_token_s is not None and stream_s is not None:
        output_duration_s = round(stream_s - first_token_s, 3)

    return {"prompt_tokens": prompt_tokens, "output_tokens": output_tokens,
            "prompt_duration_s": prompt_duration_s, "output_duration_s": output_duration_s,
            "first_token_s": first_token_s, "is_output_estimated": is_output_estimated}


def render_message_as_text(message: BaseMessage) -> str:
    """One message as the text a reader can check. An image is named by its size, never pasted."""

    content = message.content
    if isinstance(content, str):
        return content
    parts = []
    for part in content:
        if isinstance(part, dict) and part.get("type") == "text":
            parts.append(str(part.get("text", "")))
        elif isinstance(part, dict) and part.get("type") == "image_url":
            url = str((part.get("image_url") or {}).get("url", ""))
            parts.append(f"[image: {len(url)} characters of data URI]")
        else:
            parts.append(f"[{part.get('type', 'part') if isinstance(part, dict) else 'part'}]")

    return "\n\n".join(parts)


def render_prompt_as_text(messages: list[BaseMessage]) -> tuple[str, str]:
    """The system text and the human text of one call, for the attempt log and the dry run."""

    system_text = "\n\n".join(render_message_as_text(m) for m in messages if m.type == "system")
    human_text = "\n\n".join(render_message_as_text(m) for m in messages if m.type != "system")

    return system_text, human_text
