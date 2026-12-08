"""The item phase: one scene per invocation, finished by ONE model call per attempt.

Advances `cursor` by exactly one, so the loop-back edge is the graph's cycle and no `for` loop hides
in this node. An item that exhausts its retry budget is marked `blocked` and the loop moves on: a
blocked item is a reported finding, never a stopped run.

After every accepted item the phase's numbered file is rebuilt IN CODE from the records the store
calls written. It is written as it changes, so a run killed at item forty leaves a file holding
thirty-nine, and the next phase can already read it.

PERFORMANCE: every item writes its line to `performance.jsonl` the moment it ends
(`services/performance_log_service.py`), and the node that empties the queue, or drains it, writes the phase's line.

WHAT TO FILL IN: `_build_inputs`, when a call needs more than the item itself.
"""

from __future__ import annotations

import json
from pathlib import Path

from langchain_core.runnables import RunnableConfig

import config as app_config
from graph.graph_state import RunState
from graph.nodes.chain_attempt_loop import chain_attempt_loop_runner
from graph.nodes.retry_loop import attempt_request_builder
from models import output_contract
from models.attempt_request import AttemptRequest
from models.job_retry_context import JobRetryContext, JobRetryOutcome
from models.run_context import RunContext
from services import animation_cue_check_service
from services import call_log_service
from services import chain_dispatch_service
from services import character_face_service
from services import dry_run_service
from services import performance_log_service
from services import phase_file_service
from services import record_file_service
from services import run_input_service
from services import scene_build_service
from services import screen_filter_service
from services import subtitle_image_service
from services import validation_service
from services import video_format_service
from utils import chain_response_utils
from utils import json_store_utils
from validators import scene_validator

PHASE = "work"
PHASE_NUMBER = output_contract.PHASE_NUMBERS[PHASE]

# Which message builder, schema, record writer and validator this step uses. NOT the phase.
WORK_KIND = "visualize"

# The role whose model this step calls.
WORK_ROLE = "storyboarder"

# The scene files an attempt writes beside its record, kept in the attempt's own directory by the capture node.
SCENE_ATTEMPT_FILES = ("timeline.json", "custom_scene.py", "render.log", scene_validator.COMPILE_REPORT_FILE,
                       scene_validator.RENDER_REPORT_FILE, scene_validator.LAYOUT_REPORT_FILE, scene_validator.REVIEW_FILE,
                       scene_validator.EDIT_REPORT_FILE, animation_cue_check_service.TIMES_FILE)

# An attempt after a refusal, with the scene's last spec on disk, asks for edits to that spec instead of a new one.
REPAIR_KIND = "enhance"
REDO_REQUEST_CODE = "REDO_REQUEST"                            # the finding a `--item --reason` redo opens with
MOTION_TEMPLATE = "motion"                                    # the template whose designer stands things on a place


def _snapshot_targets(ctx: RunContext,
                      slug: str) -> list[Path]:
    """Every file one attempt writes. The capture node copies them into the attempt's own directory,
    which is what keeps a rejected attempt's call log after the next attempt has overwritten it."""

    scene_dir = scene_build_service.build_scene_dir(ctx, slug)

    return [record_file_service.build_record_path(ctx.paths, slug),
            call_log_service.build_call_log_path(ctx.paths, slug),
            *(scene_dir / name for name in SCENE_ATTEMPT_FILES)]


def _list_earlier_accepted_slugs(ctx: RunContext,
                                 slug: str) -> list[str]:
    """The accepted scenes before this one, in the outline's order."""

    # the scenes' order is the outline's, and a scene counts as accepted when this run wrote it or the scenes file lists
    # it: a run of phase 6 alone holds no scene in its own store, and the final review sending the last scene back
    # crashed the assembly on its lookup ("'s05-protecting-value' is not in list")
    items = ctx.store.list_items()
    outline = json.loads(ctx.paths.loop_items.read_text(encoding="utf-8"))
    order = [item["slug"] for item in outline["items"]]
    accepted = {name for name, item in items.items() if item.get("status") == "written"}
    work_phase = output_contract.PHASE_NUMBERS["work"]
    if phase_file_service.has_phase_file(ctx.paths, work_phase):
        accepted |= {record["slug"] for record in phase_file_service.read_phase_file(ctx.paths, work_phase)["records"]}

    return [name for name in order[:order.index(slug)] if name in accepted]


def _find_previous_spec(ctx: RunContext,
                        slug: str) -> dict | None:
    """The accepted spec of the scene just before this one, so names and styles carry over."""

    earlier = _list_earlier_accepted_slugs(ctx, slug)

    return record_file_service.read_record(ctx.paths, earlier[-1]) if earlier else None


def _list_earlier_places(ctx: RunContext,
                         slug: str) -> list[dict]:
    """Every place an earlier `motion` scene of this video stood on, once each in the order first shown: its words as
    that scene wrote them, the scene, and the picture its render used. A scene designer who never saw the kitchen photo
    stood a person in its sink, and a later scene about the same room had no room at all."""

    place_list: list[dict] = []
    for earlier_slug in _list_earlier_accepted_slugs(ctx, slug):
        record = record_file_service.read_record(ctx.paths, earlier_slug)
        word_list = [scenery["src"] for scenery in ((record or {}).get("web_data") or {}).get("sceneries") or []]
        timeline_path = scene_build_service.build_scene_dir(ctx, earlier_slug) / "timeline.json"
        if not word_list or not timeline_path.is_file():
            continue
        # the render's timeline holds each scenery as the file it was fetched into, in the spec's order
        drawn_list = (json_store_utils.read_json(timeline_path).get("data") or {}).get("sceneries") or []
        for words, drawn in zip(word_list, drawn_list):
            is_new_place = words not in {place["words"] for place in place_list}
            if is_new_place and Path(drawn.get("src") or "").is_file():
                place_list.append({"words": words, "slug": earlier_slug, "path": drawn["src"]})

    return place_list


def fill_planned_fields(outline: dict,
                        slug: str,
                        item: dict) -> dict:
    """Give me `item` with the planner's own entry for the scene under it. A run that only joins the video (`--phase 6`)
    holds each scene's status and no planner fields, so the final review's send-back of a scene crashed on its missing
    title (round 17)."""

    planned = next((scene for scene in (outline.get("items") or outline.get("scenes") or [])
                    if scene.get("slug") == slug), {})

    return {**planned, **item}


def _build_inputs(ctx: RunContext,
                  slug: str,
                  item: dict) -> dict:
    """What this scene's messages, post-call build and validator need. Data only, so what was asked can be logged."""

    timing = phase_file_service.read_phase_file(ctx.paths, output_contract.PHASE_NUMBERS["narrate"])
    script = phase_file_service.read_phase_file(ctx.paths, output_contract.PHASE_NUMBERS["script"])
    scene_timing = next(scene for scene in timing["scenes"] if scene["slug"] == slug)
    outline = json.loads(ctx.paths.loop_items.read_text(encoding="utf-8"))
    direction = phase_file_service.read_phase_file(ctx.paths, output_contract.PHASE_NUMBERS["direct"])
    scene_direction = next(scene for scene in direction["scenes"] if scene["id"] == slug)
    item = fill_planned_fields(outline, slug, item)

    run_input = run_input_service.read_run_input(ctx.paths.output_root)
    # the agenda scene draws the planner's stops: the program writes their names, the designer chooses the look
    agenda_stops = []
    if scene_direction["template"] == app_config.AGENDA_TEMPLATE:
        agenda_stops = [stop["label"] for stop in (outline.get("agenda") or {}).get("stops", [])]

    # a scene of a studio project has the avatar its owner chose: none keeps its whole picture free, a look other than
    # d2v's own presenter place is told to the render as its own place
    avatar_look = run_input["studioAvatars"].get(slug)
    presenter = run_input.get("presenter") or ""
    if run_input["studioAvatars"]:
        presenter = (avatar_look or {}).get("face") or ""
    custom_look = avatar_look if avatar_look and not avatar_look.get("isDefault") and presenter else None

    return {"slug": slug, "item": item, "video_title": outline["title"],
            "output_kind": run_input["outputKind"], "language": run_input.get("language") or "en",
            "owner_request": run_input["request"],
            "video_format": video_format_service.read_format(run_input),
            # whether the finished video writes each spoken line on the picture: a film shown whole keeps above them
            "captions_burnt": subtitle_image_service.should_burn_captions(
                run_input=run_input, kind=run_input["outputKind"], video_settings=app_config.settings.video,
                video_format_name=video_format_service.read_format(run_input)),
            "presenter": presenter, "avatar_look": custom_look,
            "opening_image": ((outline.get("introduction") or {}).get("opening_image") or ""
                              if item.get("role") == "intro" else ""),
            "timing": scene_timing,
            # the script's characters a face shows on screen who speak in this scene: each talks in its own place
            "character_faces": character_face_service.list_scene_characters(
                character_list=script.get("characters") or [], scene_timing=scene_timing),
            "previous_spec": _find_previous_spec(ctx, slug),
            "earlier_places": (_list_earlier_places(ctx, slug)
                               if scene_direction["template"] == MOTION_TEMPLATE else []),
            "style": scene_direction.get("style") or direction.get("style") or "dark",
            "screen_filter": screen_filter_service.pick_filter(project_filter=direction.get("screen_filter"),
                                                               scene_filter=scene_direction.get("screen_filter")),
            "plan": {"template": scene_direction["template"], "cast": direction["cast"],
                     "shots": scene_direction["shots"], "agenda_stops": agenda_stops}}


def build_scene_job(ctx: RunContext,
                    slug: str) -> JobRetryContext:
    """One scene's attempt described as data: the role, the kind, what it writes, what it is built from, and that a
    refused answer on disk is repaired. The final critic sends a scene back through the same job."""

    return JobRetryContext(role=WORK_ROLE,
                           phase=PHASE,
                           job_kind=WORK_KIND,
                           snapshot_targets=_snapshot_targets(ctx, slug),
                           inputs=_build_inputs(ctx, slug, ctx.store.get_item(slug)),
                           repair_kind=REPAIR_KIND,
                           repair_target=record_file_service.build_record_path(ctx.paths, slug))


def rebuild_phase_file(ctx: RunContext) -> None:
    """The item phase's numbered file, from every record the store calls written: each scene's spec and its clip."""

    records = record_file_service.list_accepted_records(ctx.paths, ctx.store.list_items())
    scenes = [{"slug": slug, "template": record.get("template"), "header": record.get("header"),
               "clip": str((scene_build_service.build_scene_dir(ctx, slug) / "video.mp4").relative_to(ctx.paths.output_root))}
              for slug, record in records.items()]
    # `records` is the key the resume service reads to adopt scenes already done (`run_resume_service`)
    phase_file_service.write_phase_file(ctx.paths, PHASE_NUMBER, {"schemaVersion": 1, "records": scenes})


def _record_outcome(ctx: RunContext,
                    slug: str,
                    outcome) -> dict:
    """Write the decision to the store, and return this node's own state update. `written` means
    the ORCHESTRATOR validated bytes on disk."""

    if outcome.is_accepted:
        ctx.store.set_item_status(slug, "written", attempts=outcome.attempts)
        rebuild_phase_file(ctx)

        return {"written": [slug]}

    ctx.store.set_item_status(slug, "blocked", attempts=outcome.attempts,
                              blockedReason=outcome.summary,
                              blockedFindings=outcome.findings)
    ctx.log.warning(f"  blocked after {outcome.attempts} attempt(s): {outcome.summary}")

    return {"blocked": [slug]}


def _render_owner_spec(ctx: RunContext,
                       job: JobRetryContext) -> list[dict]:
    """Draw the scene from the spec the owner's studio project wrote, judge it with the scene step's own checks and
    let the reviewer look at it; give me the findings that refuse it, none when the owner's scene stands."""

    request = AttemptRequest(job_kind=WORK_KIND, attempt=0, repository=ctx.repository, module=ctx.module,
                             paths=ctx.paths, ignore=ctx.ignore, inputs=job.inputs)
    outcome = scene_build_service.render_scene_from_record(ctx, request)
    if outcome is not None:
        scene_build_service.review_rendered_scene(ctx, request, outcome)
    report = validation_service.validate_rerendered_scene(ctx, request)

    return [] if report.is_acceptable else [finding.as_dict() for finding in report.findings]


def work_node(state: RunState,
              config: RunnableConfig) -> dict:
    ctx: RunContext = config["configurable"]["ctx"]

    # STEP 1: take the item at the cursor, or do nothing if the queue is empty
    cursor = state.get("cursor", 0)
    queue = state.get("queue", [])
    # Both edges into this node are guarded by an emptiness check (see routing.py). This is the belt.
    if cursor >= len(queue):
        return {}
    slug = queue[cursor]
    item = ctx.store.get_item(slug)

    # STEP 2: honour an operator signal. Between items is the one point where that is safe.
    signal = ctx.control_check() if ctx.control_check else None
    if signal == "drain":
        ctx.log.info(f"  draining: {len(queue) - cursor} item(s) still pending, each keeping its full retry budget")
        performance_log_service.record_phase(ctx, PHASE, "drained", None)

        return {"is_drained": True}

    # STEP 3: on a dry run, render what the model WOULD be sent, and advance without calling it
    if state.get("is_dry_run"):
        messages = chain_dispatch_service.build_messages(
            attempt_request_builder.build_standalone_request(ctx, WORK_KIND, inputs=_build_inputs(ctx, slug, item)))
        system_text, human_text = chain_response_utils.render_prompt_as_text(messages)
        dry_run_service.describe_dry_run(ctx, PHASE, slug, system_text, human_text)

        return {"cursor": cursor + 1}

    # STEP 4: describe the attempt as data: the role, the kind, what it writes, what it is built from. Starting the
    # unit names the item on the console, and recording it prints its outcome under that name.
    handles = performance_log_service.start_unit(ctx, PHASE, slug)
    job = build_scene_job(ctx, slug)
    # a redo the person gave a reason for edits the accepted spec, as a scene the final critic sends back does
    if ctx.redo_reason and slug in ctx.selected_slugs and job.repair_target.is_file():
        job.first_findings = [{"code": REDO_REQUEST_CODE, "detail": ctx.redo_reason,
                               "fix": f"change the scene so that: {ctx.redo_reason}"}]

    # STEP 5: a scene of a followed studio project is drawn from the owner's spec as it is, and no worker writes it;
    # only a refusal by the checks or the reviewer sends it to the worker, with the findings, to edit that spec
    outcome = None
    is_followed = run_input_service.read_run_input(ctx.paths.output_root)["isStudioProject"]
    if is_followed and not job.first_findings and job.repair_target.is_file():
        job.first_findings = _render_owner_spec(ctx, job)
        if not job.first_findings:
            ctx.log.info("      drawn from the owner's spec, as built")
            outcome = JobRetryOutcome(is_accepted=True, attempts=1, summary="the owner's spec stands", decision="accepted")

    # STEP 6: call the model, asking again until the record validates or the budget is spent
    if outcome is None:
        outcome = chain_attempt_loop_runner.run_chain_attempt_loop(
            ctx, job, slug=slug, label=slug,
            max_attempts=ctx.store.read_budget("maxAttempts", app_config.settings.budgets.max_attempts))

    # STEP 7: record the decision: written, or blocked and reported, never a stopped run, and the item's time
    update = {"cursor": cursor + 1, **_record_outcome(ctx, slug, outcome)}
    performance_log_service.record_unit(ctx, handles, "item", "written" if update.get("written") else "blocked", [slug])

    # STEP 8: the node that empties the queue ends the phase, and writes its performance line
    if update["cursor"] >= len(queue):
        performance_log_service.record_phase(ctx, PHASE,
                                             "blocked" if ctx.store.count_by_status().get("blocked") else "complete",
                                             None)

    return update
