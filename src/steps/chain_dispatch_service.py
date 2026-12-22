"""Hand ONE unit of work to ONE model call, and report what the call did.

The chain loop's counterpart of the agent dispatch. A job kind names three things, each in its own
table: the builder that turns the request into messages, the schema the answer must parse into, and
the writer that puts the parsed answer on disk. A job stays data, a kind and its inputs, and the
behaviour is looked up here, so what was asked can be logged, compared across attempts and diffed.

Nothing here decides whether the work was done. A validator answers that, from the call log and the
record on disk, after this returns.

An unknown kind RAISES in every lookup. A job wired to a row that does not exist would otherwise
send the wrong prompt or write nothing, and both read as a bad model rather than as bad wiring.
"""

from __future__ import annotations

import json
import re
import time
from pathlib import Path
from typing import Any, Callable

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import BaseMessage
from langchain_core.messages import SystemMessage
from pydantic import BaseModel

from chains import structured_chain_runner
from models import output_contract
from models.attempt_request import AttemptRequest
from models.chain_call_result import ChainCallResult
from prompts import casting_messages
from prompts import content_messages
from prompts import creative_messages
from prompts import direction_messages
from prompts import enhance_messages
from prompts import fact_check_messages
from prompts import final_review_messages
from prompts import mood_messages
from prompts import outline_messages
from prompts import picture_messages
from prompts import review_messages
from prompts import script_messages
from prompts import visual_messages
from schemas import casting_record
from schemas import content_record
from schemas import creative_record
from schemas import direction_record
from schemas import fact_check_record
from schemas import final_review_record
from schemas import mood_record
from schemas import outline_record
from schemas import picture_critique_record
from schemas import picture_prompt_record
from schemas import review_record
from schemas import script_record
from schemas import spec_edit_record
from schemas import visual_spec
from services import chat_model_service
from services import phase_file_service
from services import record_file_service
from services import spec_edit_service
from services import workflow_compile_service
from utils import chain_response_utils
from utils import json_store_utils
from utils import message_content_utils
from utils import spoken_term_utils
from validators import direction_validator
from validators import outline_validator

__all__ = ["MESSAGE_BUILDERS", "SCHEMAS", "RECORD_WRITERS", "build_messages", "invoke_chain", "write_record"]


STOP_LABEL_JOINERS = frozenset({"and", "&", "or", "the", "a", "an", "of", "to", "for", "with", "in", "on", "then"})


def shorten_stop_labels(agenda: dict[str, Any] | None,
                        max_chars: int) -> dict[str, Any] | None:
    """Give me the agenda with every stop's label cut to `max_chars` at a word boundary ("Final Assembly & Safety Nets"
    to "Final Assembly & Safety"): the label stands in two short lines under its mark, and a planner that wrote 28
    characters twice refused a whole outline for it."""

    if not agenda:
        return agenda
    stops = []
    for stop in agenda.get("stops") or []:
        label = str(stop.get("label") or "").strip()
        words = label.split()
        while len(label) > max_chars and len(words) > 1:
            words.pop()
            # a name must not end on a joining word ("Voice, Direction and")
            while len(words) > 1 and words[-1].lower().strip(",") in STOP_LABEL_JOINERS:
                words.pop()
            label = " ".join(words).rstrip(" &,-:")
        stops.append({**stop, "label": label[:max_chars].strip() or stop.get("label")})

    return {**agenda, "stops": stops}


def _write_outline(request: AttemptRequest,
                   parsed: dict[str, Any]) -> Path:
    """The planner's answer as phase 1's file: the scenes become the items every later phase loops over."""

    items = [{"slug": scene["id"], "index": position, "role": scene["role"], "title": scene["title"],
              "goal": scene["goal"], "context": scene.get("context") or "", "kind": scene["visual_kind"], "targetSeconds": scene["target_seconds"],
              "keyTerms": scene.get("key_terms", []), "sourceRefs": scene.get("source_refs", [])}
             for position, scene in enumerate(parsed["scenes"], start=1)]
    payload = {"schemaVersion": output_contract.LOOP_ITEMS_SCHEMA_VERSION, "title": parsed["title"],
               "audience": parsed["audience"], "presenter": parsed.get("presenter") or "",
               "learningGoals": parsed["learning_goals"],
               "introduction": parsed.get("introduction"),
               "agenda": shorten_stop_labels(parsed.get("agenda"), outline_validator.MAX_STOP_CHARS),
               "items": items}

    return phase_file_service.write_phase_file(request.paths, output_contract.PHASE_NUMBERS["enumerate"], payload)


def clear_unspoken_terms(scenes: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Give me the scenes with `term` emptied in every animation whose text never says it, and in every animation that marks a term
    an earlier animation of the video already marked: the voice says a term deeper, louder and with an echo, and that is for
    its first use only (the owner, on round 13's video: the term device only the first time, never every time). An
    unspoken mark refused whole scripts in rounds 12 and 13, though it only picks which word the voice stresses."""

    cleaned, seen = [], set()
    for scene in scenes:
        animations = []
        for animation in scene.get("animations") or []:
            term = str(animation.get("term") or "").strip()
            is_unspoken = bool(term) and spoken_term_utils.split_at_term(text=str(animation.get("text", "")), term=term) is None
            is_repeated = bool(term) and term.lower() in seen
            if term and not is_unspoken:
                seen.add(term.lower())
            animations.append({**animation, "term": ""} if is_unspoken or is_repeated else animation)
        cleaned.append({**scene, "animations": animations})

    return cleaned


def _write_script(request: AttemptRequest,
                  parsed: dict[str, Any]) -> Path:
    payload = {"schemaVersion": 1, "characters": parsed.get("characters") or [],
               "scenes": clear_unspoken_terms(parsed["scenes"])}

    return phase_file_service.write_phase_file(request.paths, output_contract.PHASE_NUMBERS["script"], payload)


def _clear_cast_from_scene_without_cast(scene: dict[str, Any]) -> dict[str, Any]:
    """Give me the scene with `on_screen` emptied in every shot when its template draws no cast members: the director
    may list parts there, the template cannot draw them, and the shot's action says what appears."""

    if scene.get("template") in direction_validator.CAST_TEMPLATES:
        return scene

    return {**scene, "shots": [{**shot, "on_screen": []} for shot in scene.get("shots") or []]}


def clean_cast_ids(cast: list[dict[str, Any]],
                   scenes: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Give me the cast and the scenes with every cast id of letters, digits and `_`: the director wrote `d2v-system` and
    `worker-icon` (22 ids refused) because the scene ids it sees are kebab-case. A hyphen or a space becomes `_`; the
    shots follow the new id. An id that would collide with another stays as written, and the check names it."""

    new_ids = {}
    for member in cast:
        old_id = str(member.get("id", ""))
        new_id = re.sub(r"[^A-Za-z0-9_]+", "_", old_id).strip("_")
        if new_id and not new_id[0].isalpha():
            new_id = f"c{new_id}"
        new_ids[old_id] = new_id or old_id
    if len(set(new_ids.values())) != len(cast):
        return cast, scenes
    new_cast = [{**member, "id": new_ids[str(member.get("id", ""))]} for member in cast]
    new_scenes = [{**scene, "shots": [{**shot, "on_screen": [new_ids.get(str(one), one) for one in shot.get("on_screen") or []]}
                                      for shot in scene.get("shots") or []]} for scene in scenes]

    return new_cast, new_scenes


def _write_direction(request: AttemptRequest,
                     parsed: dict[str, Any]) -> Path:
    scenes = [_clear_cast_from_scene_without_cast(scene) for scene in parsed["scenes"]]
    cast, scenes = clean_cast_ids(parsed["cast"], scenes)
    payload = {"schemaVersion": 1, "style": parsed.get("style") or "dark", "music": parsed.get("music") or "",
               "cast": cast,
               "scenes": scenes}
    if parsed.get("screen_filter"):
        payload["screen_filter"] = parsed["screen_filter"]         # a filter over every scene, such as "old_screen"
    if parsed.get("sound_set"):
        payload["soundSet"] = parsed["sound_set"]                  # the video's sound effects, such as "game"; the assembly reads `soundSet`

    return phase_file_service.write_phase_file(request.paths, output_contract.PHASE_NUMBERS["direct"], payload)


def _build_edit_report_path(request: AttemptRequest) -> Path:
    slug = str(request.inputs.get("slug") or "")

    return Path(request.paths.output_root) / output_contract.SCENES_DIR_NAME / slug / spec_edit_service.EDIT_REPORT_FILE


def _write_visual_spec(request: AttemptRequest,
                       parsed: dict[str, Any]) -> Path:
    _build_edit_report_path(request).unlink(missing_ok=True)  # a whole spec leaves no refused edit standing

    return record_file_service.write_record(request.paths, str(request.inputs.get("slug") or ""), parsed)


def _apply_spec_edits(request: AttemptRequest,
                      parsed: dict[str, Any]) -> Path:
    """The enhancer's edits applied to the scene's last spec, written as the new spec; refused edits leave the last
    spec as it was and are written where the scene check reads them."""

    slug = str(request.inputs.get("slug") or "")
    record_path = record_file_service.build_record_path(request.paths, slug)
    last_spec = json_store_utils.read_json(record_path)
    animation_count = len((request.inputs.get("timing") or {}).get("animations") or last_spec.get("animations", []))
    edited, findings = spec_edit_service.apply_spec_edits(spec=last_spec, edits=parsed["edits"], animation_count=animation_count)
    report_path = _build_edit_report_path(request)
    if edited is None:
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(json.dumps({"findings": findings}, indent=1), encoding="utf-8")
        return record_path
    report_path.unlink(missing_ok=True)

    return record_file_service.write_record(request.paths, slug, edited)


# A job kind whose `context_map.json` entry, which a workflow's step names among its workers, has another name.
PHASE_BY_JOB_KIND = {"outline": "enumerate", "visualize": "work"}

# kind -> request -> the messages of one call. In phase order. Each row is one dispatch site in
# `graph/nodes/`, and a test may register a kind of its own to drive the loop with no phase behind it.
MESSAGE_BUILDERS: dict[str, Callable[[AttemptRequest], list[BaseMessage]]] = {
    "content": content_messages.build_content_messages,
    "outline": outline_messages.build_outline_messages,
    "script": script_messages.build_script_messages,
    "mood": mood_messages.build_mood_messages,
    "fact-check": fact_check_messages.build_fact_check_messages,
    "creative": creative_messages.build_creative_messages,
    "direct": direction_messages.build_direction_messages,
    "casting": casting_messages.build_casting_messages,
    "visualize": visual_messages.build_visual_messages,
    "enhance": enhance_messages.build_enhance_messages,
    "picture-prompt": picture_messages.build_picture_prompt_messages,
    "picture-critique": picture_messages.build_picture_critique_messages,
    "review": review_messages.build_review_messages,
    "final-review": final_review_messages.build_final_review_messages,
}

# kind -> the structure the answer must parse into.
SCHEMAS: dict[str, type[BaseModel]] = {
    "content": content_record.ContentRecord,
    "outline": outline_record.OutlineRecord,
    "script": script_record.ScriptRecord,
    "mood": mood_record.MoodRecord,
    "fact-check": fact_check_record.FactCheckRecord,
    "creative": creative_record.CreativeRecord,
    "direct": direction_record.DirectionRecord,
    "casting": casting_record.CastingRecord,
    "visualize": visual_spec.VisualSpec,
    "enhance": spec_edit_record.SpecEditRecord,
    "picture-prompt": picture_prompt_record.PicturePromptRecord,
    "picture-critique": picture_critique_record.PictureCritiqueRecord,
    "review": review_record.ReviewRecord,
    "final-review": final_review_record.FinalReviewRecord,
}

# Kinds called inside another kind's post-call step, never as an attempt of their own: they have no record writer and
# no validator, because the program writes their answer beside the calling kind's files and that kind's validator
# reads it (the review's answer is read by the scene validator, the casting agent's by the director's phase and the
# scene validator, the mood director's by the narration phase, the creative worker's by the script phase's revision and
# the director's phase). The author's `content` is asked before any run, by a
# project made step by step, which writes its answer as the project's `content.md` (`content_writer_service.py`).
SUB_CALL_KINDS = frozenset({"review", "fact-check", "final-review", "casting", "picture-prompt", "picture-critique",
                            "content", "mood", "creative"})

# kind -> (request, parsed) -> the file the PROGRAM wrote. No model is ever handed a path.
RECORD_WRITERS: dict[str, Callable[[AttemptRequest, dict[str, Any]], Path]] = {
    "outline": _write_outline,
    "script": _write_script,
    "direct": _write_direction,
    "visualize": _write_visual_spec,
    "enhance": _apply_spec_edits,
}


def _get_kind_row(table: dict[str, Any],
                  job_kind: str,
                  what: str) -> Any:
    if job_kind not in table:
        raise KeyError(f"no {what} for chain job kind {job_kind!r}")

    return table[job_kind]


def _read_reply(reply: dict[str, Any],
                duration_s: float) -> ChainCallResult:
    """What the client KEPT of one reply: the parsed answer, the text, the thinking, how it ended."""

    raw = reply.get("raw")
    parsed = reply.get("parsed")
    usage = chain_response_utils.read_token_usage(raw)

    return ChainCallResult(outcome="completed",
                           duration_s=duration_s,
                           parsed=parsed.model_dump() if parsed is not None else None,
                           text=message_content_utils.read_message_text(raw.content),
                           thinking=message_content_utils.read_reasoning(raw),
                           finish_reason=chain_response_utils.read_finish_reason(raw),
                           parsing_error=str(reply.get("parsing_error") or ""),
                           answer_channel=str(reply.get("answer_channel") or ""),
                           **usage)


def build_messages(request: AttemptRequest) -> list[BaseMessage]:
    """The messages of one attempt, rendered from the request, with the text the run's workflow gives its step (the
    concept's, the style's and the taste's parts) at the end of the system message."""

    message_list = _get_kind_row(MESSAGE_BUILDERS, request.job_kind, "message builder")(request)
    workflow = workflow_compile_service.read_run_workflow(output_root=request.paths.output_root)
    if workflow is None or not message_list or not isinstance(message_list[0], SystemMessage):
        return message_list
    phase = PHASE_BY_JOB_KIND.get(request.job_kind, request.job_kind)
    guidance = workflow_compile_service.render_step_guidance(workflow=workflow, phase=phase)
    if not guidance:
        return message_list
    system_message = SystemMessage(content=f"{message_list[0].content}\n\n{guidance}")

    return [system_message, *message_list[1:]]


def write_record(request: AttemptRequest,
                 parsed: dict[str, Any]) -> Path:
    return _get_kind_row(RECORD_WRITERS, request.job_kind, "record writer")(request, parsed)


def invoke_chain(model: BaseChatModel | None,
                 role: str,
                 job_kind: str,
                 messages: list[BaseMessage],
                 attempt_dir: Path | None = None) -> ChainCallResult:
    """Run one structured call for `role`, and report process facts only. With `attempt_dir`, a streamed call writes
    its thinking there as it comes."""

    # `model` is injected by tests. `None` means resolve the role's configured model, and its
    # configured structured-output method with it.

    schema = _get_kind_row(SCHEMAS, job_kind, "schema")
    chat_model = model if model is not None else chat_model_service.get_model(role)
    # every call line names the model that answered, so a run's speeds can be compared model by model
    model_name = chat_model_service.find_role_spec(role) if model is None else type(model).__name__
    started = time.monotonic()
    try:
        reply = structured_chain_runner.invoke_structured_chain(
            chat_model, schema, chat_model_service.resolve_structured_method(role), messages,
            attempt_dir / structured_chain_runner.LIVE_THINKING_FILE if attempt_dir is not None else None)
    except Exception as exc:  # noqa: BLE001 (a host that refused is a rejected attempt, not a dead run)
        return ChainCallResult(outcome="error", detail=f"{type(exc).__name__}: {exc}",
                               duration_s=time.monotonic() - started, model=model_name)
    result = _read_reply(reply, time.monotonic() - started)
    result.model = model_name

    return result
