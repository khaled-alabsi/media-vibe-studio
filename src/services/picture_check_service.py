"""The pictures of one built scene read against the sentences they are shown with, by two workers of
`context_map.json`: the picture reader (`picture-read`, instruction `picture_read.md`) sees each sentence with the
picture on screen as it ends and writes what the picture shows; the picture critic (`picture-check`, instruction
`picture_check.md`) sees no picture and judges those descriptions against the sentences.

Two workers, since a model that reads pictures described them rightly and then argued every fault away, while a
stronger model without pictures found the faults in its descriptions. This module builds both requests and reads both
answers; its caller (`mvs check-pictures`) cuts the pictures and sends the requests to the language host its own
settings name."""

from __future__ import annotations

import base64
import json

from models.picture_check_errors import PictureCheckAnswerError, PictureCheckInputError
from prompts import system_prompt_builder

READER_WORKER = "picture-read"                            # the picture reader's name in context_map.json
CRITIC_WORKER = "picture-check"                           # the picture critic's name in context_map.json
ALWAYS_MAJOR_KINDS = {"other_subject", "wrong_text", "cut_subject"}   # picture_check.md: "always `major`"
ISSUE_KINDS = ["other_subject", "held", "repeated", "empty_frame", "wrong_text", "cut_subject", "other"]   # picture_check.md's kinds of fault
DECISIONS = ["fits", "fault", "unsure"]                   # what the critic says of each pair
NOTHING_CUT = "nothing cut"                               # picture_read.md: what the reader writes when every head and the main thing are whole
MAX_READER_TOKENS = 6_000                                 # the pairs test: 22 pictures were described in 598 tokens, 15 in 681
MAX_CRITIC_TOKENS = 6_000                                 # the pairs test: 15 descriptions were judged in 835 tokens, 22 in 655
READER_SHAPE = ("Answer with JSON only, in this shape: {\"pictures\": [[1, \"what the picture shows\", \"what you can read "
                "on it\", \"how the frame cuts it\"]]}.")
CRITIC_SHAPE = ("Answer with JSON only, in this shape: {\"rows\": [[1, \"the moment the sentence tells\", \"the moment "
                "the picture shows\", \"fits\"], [2, \"...\", \"...\", \"fault\"]], \"issues\": "
                "[{\"sentence\": 2, \"kind\": \"...\", \"severity\": \"major\", \"detail\": \"...\"}]}.")


READER_SCHEMA = {                                         # the host holds each answer to its shape, so no bracket goes missing
    "type": "object",
    "properties": {"pictures": {"type": "array", "items": {"type": "array", "minItems": 4, "maxItems": 4,
                                                           "prefixItems": [{"type": "integer"}, {"type": "string"},
                                                                           {"type": "string"}, {"type": "string"}]}}},
    "required": ["pictures"],
}
CRITIC_SCHEMA = {
    "type": "object",
    "properties": {
        # the two moments come before the decision: the story check's rows with the decision first were decided before they were reasoned
        "rows": {"type": "array", "items": {"type": "array", "minItems": 4, "maxItems": 4,
                                            "prefixItems": [{"type": "integer"}, {"type": "string"}, {"type": "string"},
                                                            {"enum": DECISIONS}]}},
        "issues": {"type": "array", "items": {"type": "object",
                                              "properties": {"sentence": {"type": "integer"}, "kind": {"enum": ISSUE_KINDS},
                                                             "severity": {"enum": ["major", "minor"]},
                                                             "detail": {"type": "string"}},
                                              "required": ["sentence", "kind", "severity", "detail"]}},
    },
    "required": ["rows", "issues"],
}


def _build_chat_request(model: str,
                        worker: str,
                        user_content: list[dict] | str,
                        max_tokens: int,
                        schema_name: str,
                        schema: dict) -> dict:
    """Give me a chat request to `model` as `worker`, with thinking off and the answer held to `schema`."""

    return {"model": model, "temperature": 0, "max_tokens": max_tokens, "reasoning_effort": "none",
            "chat_template_kwargs": {"enable_thinking": False},
            "response_format": {"type": "json_schema", "json_schema": {"name": schema_name, "schema": schema}},
            "messages": [{"role": "system", "content": system_prompt_builder.build_system_prompt(phase=worker)},
                         {"role": "user", "content": user_content}]}


def _decode_answer(answer_text: str,
                   what: str) -> dict:
    """Give me the JSON object in a model's answer; `what` names the reading in the error when there is none."""

    try:
        decoded = json.loads(answer_text[answer_text.index("{"):answer_text.rindex("}") + 1])
    except ValueError as error:                           # no JSON object in the answer: the caller asks again
        raise PictureCheckAnswerError(f"The model did not answer with {what}. Try again.") from error
    if not isinstance(decoded, dict):
        raise PictureCheckAnswerError(f"The model did not answer with {what}. Try again.")

    return decoded


def list_sentence_text(sentence_list: list[dict]) -> str:
    """Give me the sentences as both workers read them, one numbered line each."""

    return "\n".join(f"Sentence {sentence['number']}: {sentence['words']}" for sentence in sentence_list)


def build_reader_request(sentence_list: list[dict],
                         picture_list: list[bytes],
                         model: str) -> dict:
    """Give me the chat request that shows `model` each sentence ({"number", "words"}) followed by its JPEG picture."""

    if not sentence_list:
        raise PictureCheckInputError("The scene has no sentence in that range, so there is no picture to read.")
    part_list = [{"type": "text", "text": "These are the pairs of one scene, in order: a sentence, then the picture "
                                          f"on screen as that sentence ends.\n\n{READER_SHAPE}"}]
    for sentence, picture in zip(sentence_list, picture_list, strict=True):
        part_list.append({"type": "text", "text": f"Sentence {sentence['number']}: {sentence['words']}\n"
                                                  f"Picture {sentence['number']}:"})
        picture_text = base64.b64encode(picture).decode("ascii")
        part_list.append({"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{picture_text}"}})

    return _build_chat_request(model=model, worker=READER_WORKER, user_content=part_list, max_tokens=MAX_READER_TOKENS,
                               schema_name="picture_read", schema=READER_SCHEMA)


def read_description_list(answer_text: str) -> list[dict]:
    """Give me what the reader saw: one {"number", "shows", "reads", "cuts"} for each picture it described; `cuts` says
    which edge of the frame cuts off a head or the picture's main thing, and is empty when nothing is cut."""

    decoded = _decode_answer(answer_text=answer_text, what="what the pictures show")
    description_list = []
    for row in decoded.get("pictures") or []:
        if not isinstance(row, list) or len(row) < 2:
            continue
        cut_words = str(row[3]).strip() if len(row) > 3 else ""
        description_list.append({"number": row[0], "shows": str(row[1]).strip(),
                                 "reads": str(row[2]).strip() if len(row) > 2 else "",
                                 "cuts": "" if cut_words.lower().rstrip(".") == NOTHING_CUT else cut_words})
    if not description_list:
        raise PictureCheckAnswerError("The model described no picture. Try again.")

    return description_list


def build_critic_request(sentence_list: list[dict],
                         description_list: list[dict],
                         model: str) -> dict:
    """Give me the chat request that asks `model` to judge the reader's descriptions against the sentences."""

    seen_line_list = []
    for description in description_list:
        read_text = f"; on it one can read: {description['reads']}" if description["reads"] else ""
        cut_text = f"; how the frame cuts it: {description['cuts']}" if description.get("cuts") else ""
        seen_line_list.append(f"Picture {description['number']}: {description['shows']}{read_text}{cut_text}")
    seen_text = "\n".join(seen_line_list)
    user_text = (f"The sentences of one scene, in order:\n{list_sentence_text(sentence_list=sentence_list)}\n\n"
                 f"What the picture reader saw on screen as each sentence ended:\n{seen_text}\n\n{CRITIC_SHAPE}")

    return _build_chat_request(model=model, worker=CRITIC_WORKER, user_content=user_text, max_tokens=MAX_CRITIC_TOKENS,
                               schema_name="picture_check", schema=CRITIC_SCHEMA)


def read_result(answer_text: str) -> dict:
    """Give me the critic's judgement: its decision for each pair, and every fault with its sentence, kind and weight."""

    decoded = _decode_answer(answer_text=answer_text, what="its judgement of the pictures")
    row_list = [{"number": row[0], "told": str(row[1]).strip(), "shown": str(row[2]).strip(), "decision": str(row[3]).strip()}
                for row in decoded.get("rows") or [] if isinstance(row, list) and len(row) >= 4]
    issue_list = [issue for issue in decoded.get("issues") or [] if isinstance(issue, dict)]
    for issue in issue_list:
        if issue.get("kind") in ALWAYS_MAJOR_KINDS:
            issue["severity"] = "major"

    return {"rows": row_list, "issues": issue_list}
