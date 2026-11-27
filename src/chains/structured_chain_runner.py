"""What a chain pipeline asks a model for: one structured answer, with the raw reply kept beside it.

`include_raw=True` is the point. A bare structured call hands back the parsed object or `None` and
throws the reply away, so a model that spent its whole reply thinking leaves nothing to log and
nothing to tell it apart from a model that chose to answer with nothing. With the raw reply in hand
the caller records how it ended, what it thought and what it cost.

A HOST DELIVERS A FUNCTION CALL IN TWO SPELLINGS, and both are read here, in one place. The usual
one is the reply's `tool_calls`. The other is the same call serialised into the reply's TEXT:
`{"name": "<schema>", "arguments": {...}}`. Measured on a local thinking model behind Ollama: a
complete, correct call arrived as text, nothing read it, and a good record was rejected at the cost
of a whole attempt. Only that exact shape, under the schema's own name, validated by the schema, is
an answer. Anything that merely resembles it is not.

A structured call can also return NO answer without raising. That case is named here, where the call
is made, so the reason reaches the call log in words and a validator rejects the attempt.

A `function_calling` call is STREAMED, its pieces joined into one reply, and the parsing done here. Unstreamed, a
reply sends nothing until it ends: a thinking model that writes the same passage over and over runs to its output
limit unseen, which took two hours where its neighbours took minutes. Streamed, the thinking so far is written to the
attempt's `thinking-live.md` as it comes, the answer so far under it, and a reply whose thinking, text or tool-call
arguments say nothing new is ended there and logged `looped`. The arguments count: an answer is written into its tool call, which streams
apart from the text, and a long answer that wrote itself again and again there was missed by a check that read only
the thinking and the text. `json_schema` and `json_mode` are still asked whole, through `with_structured_output`.

Imports nothing from `graph/`: `invoke_structured_chain(...)` works with no graph constructed.
"""

from __future__ import annotations

import json
import re
import sys
import time
from pathlib import Path
from typing import Any

import json_repair
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import BaseMessage, HumanMessage
from pydantic import BaseModel, ValidationError

from utils import chain_response_utils
from utils import message_content_utils

__all__ = ["invoke_structured_chain", "read_streamed_reply", "is_text_looping", "NOTHING_PARSED",
           "TOOL_CALL_CHANNEL", "TEXT_CHANNEL", "LIVE_THINKING_FILE", "LOOP_NOTE", "LOOPED_ERROR"]

NOTHING_PARSED = "the model returned no structured answer, and the client raised nothing"
TOOL_CALL_CHANNEL = "tool_call"
TEXT_CHANNEL = "text"
# Beside the attempt's other files: the thinking of the call still streaming, so a watcher sees what it is doing
LIVE_THINKING_FILE = "thinking-live.md"
LOOP_NOTE = "\n\n[stopped by the program: the reply repeated the same passage]\n"
LOOPED_ERROR = "the program stopped the reply because it repeated the same passage"
# The one line a `prompted` call adds to its request, before the schema: how the answer must be written. It is the
# method's own mechanics, as binding the schema as a tool is for `function_calling`.
PROMPTED_ANSWER_NOTE = ("Answer with exactly one JSON object and nothing after it: the object itself, not its schema. "
                        "It must match this JSON Schema:\n")

# A loop is the last `_LOOP_WINDOW` characters met `_LOOP_REPEATS` times within the last `_LOOP_SPAN`, with the same
# text between each two of them, or met `_LOOP_ANY_REPEATS` times whatever lies between. Six, not four: a batch of three
# items of one page drafts that page once per item and once more while checking, four honest copies, and was ended.
# The same text between: honest drafts of pages that share a block (a site's menu outlined on every page) have each
# page's own text between the copies, and eight such pages were ended as a loop until it was required.
_LOOP_WINDOW = 400
_LOOP_REPEATS = 6
_LOOP_SPAN = 40_000
_LOOP_ANY_REPEATS = 18
# Whatever shape its repeats take, a text whose recent part says nothing new is a loop: of the runs of
# `_OLD_GRAM_WORDS` words ending in its last `_OLD_WINDOW` characters, `_OLD_SHARE` or more stood earlier in it. A
# draft written again and again with two closing sentences taking turns ran 30 minutes past the passage test above.
# Measured over 1,108 thinkings, answers and tool arguments of 12,000 characters or more: an honest critique peaked
# at 0.96
_OLD_GRAM_WORDS = 6
_OLD_WINDOW = 12_000
_OLD_SHARE = 0.97
# Fewer word runs than this in the window are too few to judge (a window of long tokens: a table, a hash)
_OLD_LEAST_GRAMS = 200
# A list's counter at a line's start is compared as one: a thinking that numbers its passes repeats in all but the number
_LIST_COUNTER = re.compile(r"(?m)^(\s*)\d+\.(?=\s)")
# How much new text is streamed between two writes of the live file and two loop checks
_CHECK_EVERY_CHARS = 2_000
# The clock a streamed reply is timed by; a test puts a fake one here and restores it
CLOCK = time.monotonic
# Where the live file's answer so far starts, under the thinking
_LIVE_ANSWER_HEADING = "\n\n[the answer so far]\n"


def _parse_call_written_as_text(text: str,
                                schema: type[BaseModel]) -> BaseModel | None:
    """The schema's object, when `text` is exactly one call to it in the host's own spelling."""

    try:
        payload = json.loads(text.strip())
    except ValueError:
        return None
    if not isinstance(payload, dict) or payload.get("name") != schema.__name__:
        return None
    if not isinstance(payload.get("arguments"), dict):
        return None
    try:
        return schema.model_validate(payload["arguments"])
    except ValidationError:
        return None


def _is_recent_text_old(text: str) -> bool:
    """Whether `_OLD_SHARE` or more of the word runs ending in the last `_OLD_WINDOW` characters stood earlier in the
    text."""

    if len(text) < _OLD_WINDOW:
        return False
    counted = _LIST_COUNTER.sub(r"\g<1>0.", text)
    words = [(match.group(0).lower(), match.end()) for match in re.finditer(r"\S+", counted)]
    window_start = len(counted) - _OLD_WINDOW
    seen, old, recent = set(), 0, 0
    for index in range(len(words) - _OLD_GRAM_WORDS + 1):
        gram = tuple(word for word, _ in words[index:index + _OLD_GRAM_WORDS])
        if words[index + _OLD_GRAM_WORDS - 1][1] > window_start:
            recent += 1
            old += gram in seen
        seen.add(gram)

    return recent >= _OLD_LEAST_GRAMS and old >= _OLD_SHARE * recent


def is_text_looping(text: str) -> bool:
    """Whether the text's recent part says nothing new, or its last passage stands in its recent text often enough to
    be a loop."""

    if _is_recent_text_old(text):
        return True
    tail = text[-_LOOP_WINDOW:]
    recent = text[-_LOOP_SPAN:]
    if len(tail) < _LOOP_WINDOW or recent.count(tail) < _LOOP_REPEATS:
        return False
    starts = [index for index in range(len(recent) - _LOOP_WINDOW + 1) if recent.startswith(tail, index)]
    between = {recent[first:second] for first, second in zip(starts[-_LOOP_REPEATS:], starts[-_LOOP_REPEATS + 1:])}

    return len(between) == 1 or len(starts) >= _LOOP_ANY_REPEATS


def _read_answer_text(reply: BaseMessage) -> str:
    """The answer streamed so far: its text, and the arguments of its tool calls, which stream apart from it."""

    arguments = "".join(str(chunk.get("args") or "") for chunk in getattr(reply, "tool_call_chunks", None) or [])

    return message_content_utils.read_message_text(reply.content) + arguments


def _render_live_text(thinking: str,
                      answer: str,
                      is_looping: bool) -> str:
    """The live file's text: the thinking so far, the answer so far under it, and why it stopped when it looped."""

    # The answer is written under the thinking: an answer streamed for 25 minutes after its thinking ended, and a live
    # file of the thinking alone showed nothing of it
    answer_part = f"{_LIVE_ANSWER_HEADING}{answer}" if answer else ""

    return thinking + answer_part + (LOOP_NOTE if is_looping else "")


def read_streamed_reply(model: Any,
                        messages: list[BaseMessage],
                        live_path: Path | None = None) -> BaseMessage:
    """The reply streamed and its pieces added into one message: text, thinking, tool calls, how it ended and its
    token counts join as in one unstreamed reply. A model that cannot stream yields its whole reply as one piece.
    Every `_CHECK_EVERY_CHARS` new characters of thinking or of answer, the thinking and the answer under it are
    written to `live_path` and the loop check runs, on each apart; a reply that loops is ended there and marked
    `looped`. The seconds until the first thought or word, and of the whole stream, are kept on the reply."""

    reply = None
    checked_thinking = checked_answer = 0
    started = CLOCK()
    first_token_s = None
    for piece in model.stream(messages):
        reply = piece if reply is None else reply + piece
        thinking = message_content_utils.read_reasoning(reply) or ""
        answer = _read_answer_text(reply)
        if first_token_s is None and (thinking or answer):
            first_token_s = CLOCK() - started
        is_answer_due = len(answer) - checked_answer >= _CHECK_EVERY_CHARS
        is_thinking_due = len(thinking) - checked_thinking >= _CHECK_EVERY_CHARS
        if not is_answer_due and not is_thinking_due:
            continue
        if is_answer_due:
            checked_answer = len(answer)
        if is_thinking_due:
            checked_thinking = len(thinking)
        is_looping = (is_answer_due and is_text_looping(answer)) or (is_thinking_due and is_text_looping(thinking))
        if live_path is not None:
            live_path.write_text(_render_live_text(thinking=thinking, answer=answer, is_looping=is_looping),
                                 encoding="utf-8")
        if is_looping:
            chain_response_utils.mark_reply_looped(reply)
            break
    if reply is None:
        return model.invoke(messages)
    chain_response_utils.mark_reply_timing(message=reply,
                                           first_token_s=first_token_s,
                                           stream_s=CLOCK() - started)

    return reply


def _read_streamed_answer(model: BaseChatModel,
                           schema: type[BaseModel],
                           messages: list[BaseMessage],
                           live_path: Path | None) -> dict[str, Any]:
    """The reply of a `function_calling` call, streamed, and the schema's object read from its tool call."""

    # The one tool forced by its name, as `with_structured_output` forces it for this method on every provider; the
    # OpenAI-compatible client sends that as "required", the form every such host accepts.
    raw = read_streamed_reply(model.bind_tools([schema], tool_choice=schema.__name__), messages, live_path)
    # A stopped reply has no answer: its tool call's arguments end mid-string, and the client's partial-JSON reading
    # closes them into a record that validates, which would be written as this attempt's
    if chain_response_utils.read_finish_reason(raw) == chain_response_utils.LOOPED:
        return {"raw": raw, "parsed": None, "parsing_error": LOOPED_ERROR}
    calls =[call for call in getattr(raw, "tool_calls", None) or [] if call.get("name") == schema.__name__]
    if not calls:
        return {"raw": raw, "parsed": None, "parsing_error": ""}
    try:
        return {"raw": raw, "parsed": schema.model_validate(calls[0].get("args") or {}), "parsing_error": ""}
    except ValidationError as refused:
        return {"raw": raw, "parsed": None, "parsing_error": str(refused)}


def _append_note(messages: list[BaseMessage],
                 note: str) -> list[BaseMessage]:
    """The messages with `note` added to the end of the last one, text or a multimodal part list alike."""

    last = messages[-1]
    if isinstance(last.content, list):
        content = [*last.content, {"type": "text", "text": note}]
    else:
        content = f"{last.content}\n\n{note}"

    return [*messages[:-1], HumanMessage(content=content)]


def _extract_json_object(text: str) -> tuple[dict | None, str]:
    """The one JSON object a prompted reply holds, from its first `{` to its last `}`, fenced or not; else why not."""

    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end <= start:
        return None, "the reply holds no JSON object"
    try:
        payload = json.loads(text[start:end + 1])
    except ValueError as broken:
        # one misplaced bracket in a 12,000-token director's answer cost a whole 10-minute retry; a repair that gives
        # an object is used, and the answer's schema still judges it
        payload = json_repair.loads(text[start:end + 1])
        if not isinstance(payload, dict) or not payload:
            return None, f"the reply's JSON does not parse: {broken}"
        print(f"note: the reply's JSON did not parse ({broken}); it was repaired before it was read", file=sys.stderr)
    if not isinstance(payload, dict):
        return None, "the reply's JSON is not an object"

    return payload, ""


def _read_prompted_answer(model: BaseChatModel,
                          schema: type[BaseModel],
                          messages: list[BaseMessage],
                          live_path: Path | None) -> dict[str, Any]:
    """The reply of a `prompted` call: the JSON Schema sent as text, the reply streamed, its object validated here."""

    schema_text = json.dumps(schema.model_json_schema(), separators=(",", ":"))
    raw = read_streamed_reply(model, _append_note(messages, PROMPTED_ANSWER_NOTE + schema_text), live_path)
    if chain_response_utils.read_finish_reason(raw) == chain_response_utils.LOOPED:
        return {"raw": raw, "parsed": None, "parsing_error": LOOPED_ERROR}
    payload, problem = _extract_json_object(message_content_utils.read_message_text(raw.content))
    if payload is None:
        return {"raw": raw, "parsed": None, "parsing_error": problem}
    try:
        return {"raw": raw, "parsed": schema.model_validate(payload), "parsing_error": ""}
    except ValidationError as refused:
        return {"raw": raw, "parsed": None, "parsing_error": str(refused)}


def invoke_structured_chain(model: BaseChatModel,
                            schema: type[BaseModel],
                            method: str,
                            messages: list[BaseMessage],
                            live_path: Path | None = None) -> dict[str, Any]:
    """`{"raw", "parsed", "parsing_error", "answer_channel"}` for one call. `answer_channel` says
    which spelling the answer came in, and is empty when there was no answer. With `live_path`, a streamed call
    writes its thinking there as it comes."""

    # The method is the ROLE's setting, never the library default: which of the three a host handles
    # correctly is a measurement, and on a local model the default is the one that fails.

    if method == "function_calling":
        reply = _read_streamed_answer(model, schema, messages, live_path)
    elif method == "prompted":
        reply = _read_prompted_answer(model, schema, messages, live_path)
    else:
        reply = model.with_structured_output(schema, method=method, include_raw=True).invoke(messages)
    raw = reply.get("raw")
    parsed = reply.get("parsed")
    if parsed is not None:
        # a prompted answer is the reply's own text; only the other methods bind the schema as a tool
        channel = TEXT_CHANNEL if method == "prompted" else TOOL_CALL_CHANNEL
        return {"raw": raw, "parsed": parsed, "parsing_error": "", "answer_channel": channel}

    written_as_text = _parse_call_written_as_text(message_content_utils.read_message_text(raw.content), schema)
    if written_as_text is not None:
        return {"raw": raw, "parsed": written_as_text, "parsing_error": "", "answer_channel": TEXT_CHANNEL}

    return {"raw": raw, "parsed": None, "parsing_error": str(reply.get("parsing_error") or "") or NOTHING_PARSED,
            "answer_channel": ""}
