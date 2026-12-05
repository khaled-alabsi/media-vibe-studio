"""Before a picture is drawn: the picture writer describes it in full from the video's context, and the picture critic,
who reads the whole video, accepts the description, sends it back once with its points, or refuses the picture.

The owner asked for it: the scene designer's few words (`make:price tag`) gave pictures that "make no sense", and a
detailed, reasoned description lets the image model draw the thing the video means. Each picture's description is kept
in the run folder (`pictures/`), so a thing drawn in two scenes is described, and drawn, once."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Callable

from models import output_contract
from models.attempt_request import AttemptRequest
from models.image_generation_errors import PictureRefusedError
from models.run_context import RunContext
from services import call_log_service
from services import chain_dispatch_service
from services import run_input_service
from utils import json_store_utils

WRITER_ROLE = "illustrator"                                   # the role whose model describes the pictures
CRITIC_ROLE = "critic"                                        # the critic's model judges them, as it judges the facts
WRITER_KIND = "picture-prompt"                                # their message builders and answer schemas
CRITIC_KIND = "picture-critique"
MAX_WRITES = 2                                                # the first description, and one after the critic's points
PICTURES_DIR_NAME = output_contract.PICTURES_DIR_NAME          # in the run folder: one record per picture

__all__ = ["build_describer", "PICTURES_DIR_NAME", "WRITER_KIND", "CRITIC_KIND", "WRITER_ROLE"]


def _read_video_context(ctx: RunContext) -> dict:
    """The whole video as both workers read it: its title and audience, and every scene's title, narration and shots."""

    output_root = ctx.paths.output_root
    outline = json.loads(ctx.paths.loop_items.read_text(encoding="utf-8"))
    script = json_store_utils.read_json(output_root / output_contract.SCRIPT_FILE)
    direction_path = output_root / output_contract.DIRECTION_FILE
    direction = json_store_utils.read_json(direction_path) if direction_path.is_file() else {"scenes": []}
    title_dict = {item["slug"]: item["title"] for item in outline["items"]}
    shot_dict = {scene["id"]: scene.get("shots", []) for scene in direction["scenes"]}
    scene_list = [{"id": scene["id"], "title": title_dict.get(scene["id"], scene["id"]),
                   "narration": " ".join(animation["text"] for animation in scene["animations"]),
                   "shots": [{"animation": shot["animation"], "action": shot.get("action", "")}
                             for shot in shot_dict.get(scene["id"], [])]}
                  for scene in script["scenes"]]
    run_input = run_input_service.read_run_input(output_root)

    return {"video": {"title": outline["title"], "audience": outline.get("audience")}, "scenes": scene_list,
            "language": run_input.get("language") or "en", "output_kind": run_input["outputKind"]}


def _build_record_path(output_root: Path,
                       draws: str,
                       words: str) -> Path:
    """Where one picture's description and its critiques are kept: one file per kind of picture and words."""

    name = "-".join(re.findall(r"[a-z0-9]+", words.lower()))[:80] or "picture"

    return output_root / PICTURES_DIR_NAME / f"{draws}-{name}.json"


def _call(ctx: RunContext,
          kind: str,
          role: str,
          inputs: dict,
          attempt: int,
          scene_id: str | None) -> dict | None:
    """One call of the writer or the critic; give me its answer, or None when it gave none."""

    request = AttemptRequest(job_kind=kind, attempt=attempt, repository=ctx.repository, module=ctx.module,
                             paths=ctx.paths, ignore=ctx.ignore, inputs=inputs)
    result = chain_dispatch_service.invoke_chain(ctx.model, role, kind, chain_dispatch_service.build_messages(request))
    where = {"phase": "work", "slug": scene_id, "attempt": attempt, "kind": kind}
    call_log_service.append_sub_call_metrics(ctx.run_dir, where, result)
    if result.parsed is None:
        reason = call_log_service.record_unanswered_sub_call(run_dir=ctx.run_dir, where=where, result=result)
        ctx.log.warning(f"      picture   {kind} gave no answer ({reason})")

    return result.parsed


def _raise_refusal(words: str,
                   reason: str) -> None:
    raise PictureRefusedError(detail=f"the picture critic refused the picture `{words}`: {reason}",
                              fix="choose another picture for this shot, one the critic's reason allows, or show the "
                                  "idea with a picture of a library")


def _describe(ctx: RunContext,
              video_context: dict,
              scene_id: str | None,
              words: str,
              draws: str,
              can_call_model: bool) -> str | None:
    """Give me the description to draw `words` from, written and judged now or read from an earlier scene's record;
    None when the writer gave no answer, or no record exists and `can_call_model` is False (the designer's words are
    drawn as they are). Raises PictureRefusedError."""

    record_path = _build_record_path(output_root=ctx.paths.output_root, draws=draws, words=words)
    record = json_store_utils.read_json(record_path) if record_path.is_file() else None
    # the file name keeps only a-z and 0-9 of the words, so two different words (köpek, kopek) can share one name: a record
    # is used only when it was written for exactly these words and this kind of picture
    if record is not None and record.get("words") == words and record.get("draws") == draws:
        if record["decision"] == "refuse":
            _raise_refusal(words=words, reason=record["reason"])
        return record["description"]
    if not can_call_model:
        return None
    # the video is read once, at the first picture that needs the workers: a scene with nothing to draw reads nothing
    if not video_context:
        video_context.update(_read_video_context(ctx))
    inputs = {**video_context, "scene_id": scene_id, "words": words, "purpose": draws}
    rounds, critique, description = [], None, None

    # 1. the writer describes; the critic judges; a description sent back is written once more with the critic's points
    for attempt in range(1, MAX_WRITES + 1):
        writer_inputs = {**inputs, "critique": critique, "previous_description": description}
        written = _call(ctx=ctx, kind=WRITER_KIND, role=WRITER_ROLE, inputs=writer_inputs, attempt=attempt,
                        scene_id=scene_id)
        if written is None:
            return description
        description = written["description"]
        critique = _call(ctx=ctx, kind=CRITIC_KIND, role=CRITIC_ROLE, inputs={**inputs, "description": description},
                         attempt=attempt, scene_id=scene_id)
        rounds.append({"description": description, "note": written.get("note", ""), "critique": critique})
        if critique is None or critique["decision"] != "revise":
            break

    # 2. the record every later scene reads: accepted, refused, or the last description still sent back, drawn as it is
    decision = critique["decision"] if critique is not None else "accept"
    reason = critique["reason"] if critique is not None else "the critic gave no answer"
    json_store_utils.write_json(record_path, {"words": words, "draws": draws, "scene": scene_id,
                                              "decision": decision, "reason": reason,
                                              "description": description, "rounds": rounds})
    ctx.log.info(f"      picture   `{words}`: {decision} after {len(rounds)} description(s); {reason}")
    if decision == "refuse":
        _raise_refusal(words=words, reason=reason)

    return description


def build_describer(ctx: RunContext,
                    scene_id: str | None,
                    can_call_model: bool = True) -> Callable[[str, str], str | None]:
    """Give me the describer the image model asks for each picture of this scene (`scene_id`), or of the whole cast
    (None): `describer(words, draws)` gives the description, or raises PictureRefusedError. With `can_call_model`
    False it only reads the descriptions already written (`render-scene`, which promises no model call)."""

    video_context: dict = {}                                  # filled at the first picture that needs the workers

    def describe(words: str,
                 draws: str) -> str | None:
        return _describe(ctx=ctx, video_context=video_context, scene_id=scene_id, words=words, draws=draws,
                         can_call_model=can_call_model)

    return describe
