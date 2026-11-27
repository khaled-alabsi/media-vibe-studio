"""The enhancer's call for one refused scene: the scene, its last spec with the source lines numbered, the findings."""

from __future__ import annotations

import json
import typing
from typing import Any

from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage
from pydantic import BaseModel

from models.attempt_request import AttemptRequest
from prompts import retry_messages
from prompts import system_prompt_builder
from prompts import visual_messages
from schemas.visual_spec import VisualSpec
from services import record_file_service

PHASE = "enhance"                                             # the `context_map.json` key of the enhancer's instruction
NUMBER_WIDTH = 3                                              # source line numbers padded to this width

__all__ = ["build_enhance_messages", "PHASE"]


def _collect_aliases(model: type[BaseModel],
                     aliases: dict[str, str]) -> dict[str, str]:
    """Every field the answer schema spells differently from the record (`from_id` is answered as `from`), found in
    the schema itself and every model nested in it."""

    for name, field in model.model_fields.items():
        if field.alias and field.alias != name:
            aliases[name] = field.alias
        for nested in typing.get_args(field.annotation) or (field.annotation,):
            for inner in typing.get_args(nested) or (nested,):
                if isinstance(inner, type) and issubclass(inner, BaseModel) and inner is not model:
                    _collect_aliases(inner, aliases)

    return aliases


ANSWER_ALIASES = _collect_aliases(VisualSpec, {})


def _render_as_answered(record_part: Any) -> Any:
    """A part of the record as the answer schema spells it, with every empty field left out at every level, so an
    event reads as the enhancer would write it and not as 15 empty fields."""

    if isinstance(record_part, dict):
        cleaned = {ANSWER_ALIASES.get(key, key): _render_as_answered(item) for key, item in record_part.items()}
        return {key: item for key, item in cleaned.items() if item not in (None, [], {}, "")}
    if isinstance(record_part, list):
        return [_render_as_answered(item) for item in record_part]

    return record_part


def _render_last_spec(last_spec: dict) -> str:
    """The spec as the enhancer edits it: every field but the source as JSON, the source with its lines numbered."""

    fields = _render_as_answered({key: value for key, value in last_spec.items() if key != "diagram_source"})
    text = "Your last spec for this scene:\n" + json.dumps(fields, indent=1, ensure_ascii=False)
    if last_spec.get("diagram_source"):
        numbered = [f"{number:>{NUMBER_WIDTH}} | {line}"
                    for number, line in enumerate(last_spec["diagram_source"].split("\n"), start=1)]
        text += "\n\nIts `diagram_source`, line by line (the numbers are not part of the source):\n" + "\n".join(numbered)

    return text


def build_enhance_messages(request: AttemptRequest) -> list[BaseMessage]:
    """The system message and the human message of one enhancer call."""

    prompt_item = visual_messages.build_prompt_item(request)
    system_text = system_prompt_builder.build_system_prompt(phase=PHASE, item=prompt_item)
    last_spec = record_file_service.read_record(request.paths, str(request.inputs["slug"]))
    part_list = [visual_messages.render_scene_brief(request)]
    owner_text = visual_messages.render_owner_block(request).strip()
    if owner_text:
        part_list.append(owner_text)
    part_list += [_render_last_spec(last_spec), retry_messages.render_previous_findings(request, is_repair=True),
                  "Answer with the edits that fix every finding above, and change nothing else."]
    human_text = "\n\n".join(part_list)

    return [SystemMessage(content=system_text), HumanMessage(content=human_text)]
