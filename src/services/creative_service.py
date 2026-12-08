"""After the script is accepted: ask the creative worker once for richer ideas, keep them in `02_ideas.json`, and give each
stage its own part of them. A worker that gives no answer finds nothing: the script goes on as it was accepted."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from models import output_contract
from models.attempt_request import AttemptRequest
from models.run_context import RunContext
from schemas import creative_record
from services import call_log_service
from services import chain_dispatch_service
from services import run_input_service
from utils import json_store_utils

CREATIVE_ROLE = "creative"                                    # the role whose model finds the ideas
CREATIVE_KIND = "creative"                                    # its message builder and answer structure
IDEAS_SCHEMA_VERSION = 1
# what became of the scriptwriter's part of the proposals, kept in the ideas file so a resume never asks twice
REVISION_NONE = "none"                                        # no proposal is the scriptwriter's, so no revision is asked
REVISION_PENDING = "pending"                                  # the scriptwriter's proposals wait for their one revision
REVISION_DONE = "done"                                        # the revised script passed the checks and is the script
REVISION_KEPT = "kept"                                        # the revision was refused, so the accepted script stays

__all__ = ["find_ideas", "build_creative_request", "clean_creative_answer", "build_script_hash", "pick_proposals",
           "read_ideas", "write_script_revision", "CREATIVE_ROLE", "CREATIVE_KIND", "REVISION_PENDING", "REVISION_DONE",
           "REVISION_KEPT", "REVISION_NONE"]


def _is_creative_skipped(run_input: dict) -> bool:
    """Is this run's script the owner's own? A studio project's scenes and words are made by hand, so no worker changes them."""

    return bool(run_input.get("isStudioProject") or run_input.get("isWorkerFree"))


def clean_creative_answer(parsed: dict,
                          scene_animation_counts: dict[str, int]) -> tuple[list[dict], list[str]]:
    """Give me the proposals worth keeping, and a note for each thing I changed or found short: a scene the video has not is
    dropped, an animation the scene has not is left unnamed, the stage follows the area, and no more than 12 are kept."""

    kept_list = []
    note_list = []
    for proposal in parsed["proposals"]:
        scene = proposal["scene"]
        if scene and scene not in scene_animation_counts:
            note_list.append(f"dropped a proposal for scene {scene!r}, which the video does not have")
            continue
        animation = proposal.get("animation")
        if animation is not None and (not scene or not 1 <= animation <= scene_animation_counts[scene]):
            note_list.append(f"left animation {animation} unnamed in a proposal for {scene or 'the whole video'}: "
                             f"there is no such animation")
            animation = None
        stage = creative_record.STAGE_OF_AREA[proposal["area"]]
        if stage != proposal["stage"]:
            note_list.append(f"set the stage of a {proposal['area']} proposal to {stage}, as its area says")
        kept_list.append({**proposal, "animation": animation, "stage": stage})
    if len(kept_list) > creative_record.MAX_PROPOSALS:
        note_list.append(f"kept the first {creative_record.MAX_PROPOSALS} of {len(kept_list)} proposals")
        kept_list = kept_list[:creative_record.MAX_PROPOSALS]
    if 0 < len(kept_list) < creative_record.MIN_PROPOSALS:
        note_list.append(f"only {len(kept_list)} proposal(s), fewer than {creative_record.MIN_PROPOSALS}")
    if not kept_list and not str(parsed.get("summary") or "").strip():
        note_list.append("no proposal and no summary saying why nothing would improve the video")

    return kept_list, note_list


def read_ideas(output_root: Path) -> dict | None:
    """Give me the ideas file as the creative step wrote it; None when the run has none."""

    ideas_path = output_root / output_contract.IDEAS_FILE
    if not ideas_path.is_file() or ideas_path.stat().st_size == 0:
        return None

    return json_store_utils.read_json(ideas_path)


def pick_proposals(ideas: dict | None,
                   stage: str) -> list[dict]:
    """Give me the proposals the worker of `stage` owns; none for a run with no ideas file."""

    return [proposal for proposal in (ideas or {}).get("proposals", []) if proposal["stage"] == stage]


def build_script_hash(output_root: Path) -> str:
    """Give me the fingerprint of the script file as it is on disk now."""

    return hashlib.sha256((output_root / output_contract.SCRIPT_FILE).read_bytes()).hexdigest()


def write_script_revision(output_root: Path,
                          ideas: dict,
                          status: str) -> dict:
    """Give me the ideas with the scriptwriter's part marked `status`, written back to the ideas file together with the
    fingerprint of the script as it is now: the ideas belong to the script they were last written beside."""

    revised = {**ideas, "scriptRevision": status, "scriptHash": build_script_hash(output_root)}
    json_store_utils.write_json(output_root / output_contract.IDEAS_FILE, revised)

    return revised


def build_creative_request(ctx: RunContext) -> AttemptRequest:
    """The creative worker's request for this run's accepted script, outline and input."""

    output_root = ctx.paths.output_root
    inputs = {"run_input": run_input_service.read_run_input(output_root),
              "outline": json.loads(ctx.paths.loop_items.read_text(encoding="utf-8")),
              "script": json_store_utils.read_json(output_root / output_contract.SCRIPT_FILE)}

    return AttemptRequest(job_kind=CREATIVE_KIND, attempt=1, repository=ctx.repository, module=ctx.module,
                          paths=ctx.paths, ignore=ctx.ignore, inputs=inputs)


def find_ideas(ctx: RunContext) -> dict | None:
    """Give me the run's ideas: read from `02_ideas.json` when it is there, else asked of the creative worker once and
    written there. None when the run's script is the owner's own, or the worker gave no answer."""

    output_root = ctx.paths.output_root
    if not (output_root / output_contract.SCRIPT_FILE).is_file():
        return None
    ideas = read_ideas(output_root)
    if ideas is not None and ideas.get("scriptHash") == build_script_hash(output_root):
        ctx.log.info(f"      creative: the ideas are read from {output_contract.IDEAS_FILE}; the worker is not asked again")
        return ideas
    if ideas is not None:
        ctx.log.info(f"      creative: the ideas in {output_contract.IDEAS_FILE} were made for another script; "
                     f"the worker is asked again")
    if _is_creative_skipped(run_input_service.read_run_input(output_root)):
        ctx.log.info("      creative skipped: the scenes and words of this video are the owner's own")
        return None
    request = build_creative_request(ctx)
    result = chain_dispatch_service.invoke_chain(ctx.model, CREATIVE_ROLE, CREATIVE_KIND,
                                                 chain_dispatch_service.build_messages(request))
    where = {"phase": "script", "slug": None, "attempt": ctx.store.count_attempts("script"), "kind": CREATIVE_KIND}
    call_log_service.append_sub_call_metrics(ctx.run_dir, where, result)
    if result.parsed is None:
        reason = call_log_service.record_unanswered_sub_call(run_dir=ctx.run_dir, where=where, result=result)
        ctx.log.warning(f"      creative no answer ({reason}); the script goes on as accepted")
        return None
    scene_animation_counts = {scene["id"]: len(scene["animations"]) for scene in request.inputs["script"]["scenes"]}
    proposal_list, note_list = clean_creative_answer(parsed=result.parsed, scene_animation_counts=scene_animation_counts)
    for note in note_list:
        ctx.log.warning(f"      creative: {note}")
    scriptwriter_count = len([proposal for proposal in proposal_list
                              if proposal["stage"] == creative_record.SCRIPTWRITER_STAGE])
    ideas = {"schemaVersion": IDEAS_SCHEMA_VERSION, "proposals": proposal_list, "summary": result.parsed.get("summary", ""),
             "scriptRevision": REVISION_PENDING if scriptwriter_count else REVISION_NONE,
             "scriptHash": build_script_hash(output_root)}
    json_store_utils.write_json(output_root / output_contract.IDEAS_FILE, ideas)
    ctx.log.info(f"      creative: {len(proposal_list)} proposal(s) in {output_contract.IDEAS_FILE}, {scriptwriter_count} "
                 f"for the scriptwriter and {len(proposal_list) - scriptwriter_count} for the director")

    return ideas
