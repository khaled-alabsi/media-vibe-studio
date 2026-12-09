"""The phase nodes and the small pieces around them, each called directly. No graph is compiled
to exercise one step: a node is a flat function of `(state, config)`.

What is under test is the phase-file mechanism: a phase that is asked for RUNS, a phase that is not
is READ from its file, and a file that is not there is refused by name, never read as empty.
"""

import argparse
import dataclasses
import json
import logging
import os
import tempfile
from pathlib import Path

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessageChunk, HumanMessage
from langchain_core.outputs import ChatGenerationChunk
from PIL import Image
from pydantic import BaseModel

from support import fakes
from support import fixtures as fx
from support import harness
from support import pipeline_fakes

from agent_client import path_sandbox
from agent_client.agent_errors import SandboxError
from agent_client.attempt_budget import AttemptBudget
from chains import structured_chain_runner
from cli import run_command
from cli import setup_commands
from graph import graph_state
from graph import routing
from graph.nodes import enumerate_items_node
from graph.nodes import finalize_run_node
from graph.nodes import work_one_node
from graph.nodes import write_script_node
from graph.nodes.chain_attempt_loop import chain_attempt_loop_graph
from graph.nodes.chain_attempt_loop.nodes import invoke_chain_node
from graph.nodes.retry_loop import attempt_request_builder
from models import output_contract
from models.chain_call_result import ChainCallResult
from models.job_retry_context import JobRetryContext, JobRetryHandles
from models.run_context import RunContext
from models.run_identity import RunIdentity
from models.run_input_request import RunInputRequest
from prompts import visual_messages
from services import attempt_log_service
from services import call_log_service
from services import chain_dispatch_service
from services import phase_file_service
from services import record_file_service
from services import run_input_service
from services import run_resume_service
from agent_client.agent_errors import ControlStop
from services import scene_build_service
from services.ignore_list_service import IgnoreList
from services.run_store_service import RunStore
from utils import chain_response_utils
from utils import message_content_utils
from validators import loop_items_validator

ENUMERATE, WORK, FINALIZE = (output_contract.PHASE_NUMBERS[name] for name in ("enumerate", "work", "finalize"))
ANSWERS = json.loads(pipeline_fakes.ANSWERS_FILE.read_text(encoding="utf-8"))
SLUGS = [scene["id"] for scene in ANSWERS["outline"]["scenes"]]   # the rehearsal outline's four scenes, in order
ITEMS = {"schemaVersion": output_contract.LOOP_ITEMS_SCHEMA_VERSION,
         "items": [{"slug": "item-001"}, {"slug": "item-002"}]}   # a bare item list, for the shape checks alone


class WorkRecord(BaseModel):
    """A one-field answer schema for the structured-call tests; its name is the tool name the fakes call."""

    todo: str


def _write_outline(ctx) -> None:
    """The run input and the outline a planner's answer becomes, written by the production record writer."""

    request = RunInputRequest(topic="How a coffee order flows", document=None, duration_s=48.0, language="en",
                              output_file=ctx.paths.output_root / "video.mp4")
    run_input_service.write_run_input(ctx.paths.output_root, request)
    request = attempt_request_builder.build_standalone_request(ctx, "outline")
    chain_dispatch_service.RECORD_WRITERS["outline"](request, ANSWERS["outline"])


def _load_run_context(model=None) -> RunContext:
    tmp = Path(tempfile.mkdtemp())
    paths = fx.make_paths(tmp)
    run_dir = tmp / "run"
    run_dir.mkdir(parents=True, exist_ok=True)
    store = RunStore.create(run_dir / "run.json",
                            RunIdentity(run_id="t", repository=str(paths.repository), module=paths.module,
                                        output_root=str(paths.output_root)),
                            budgets={"maxAttempts": 2}, models=[])

    return RunContext(repository=paths.repository, module=paths.module, paths=paths, store=store,
                      run_dir=run_dir, log=logging.getLogger("test"), budget=AttemptBudget(10, 30, 40, 60),
                      ignore=IgnoreList(), model=model)


def _bind(ctx: RunContext) -> dict:
    return {"configurable": {"ctx": ctx}}


def test_a_scene_sent_back_in_a_phase_6_run_finds_the_accepted_scene_before_it_defect():
    # Defect: round 16's `--phase 6` run crashed when its final review sent the last scene back: the lookup of the
    # scene before it took the order from the run's own store, which a phase-6 run fills with no scene ("is not in
    # list"). Fix: the order is the outline's, and the scenes file says which scenes were accepted.
    ctx = _load_run_context()
    _write_outline(ctx)
    record_file_service.write_record(ctx.paths, SLUGS[0], {"template": "title", "header": "First"})
    phase_file_service.write_phase_file(ctx.paths, WORK, {"schemaVersion": 1, "records": [{"slug": SLUGS[0]}]})
    previous = work_one_node._find_previous_spec(ctx, SLUGS[2])
    harness.check("the accepted first scene is the previous spec, though the store holds no scene",
                  previous == {"template": "title", "header": "First"}, str(previous))


def test_a_scene_sent_back_in_a_phase_6_run_has_the_planners_title_defect():
    # Defect: round 17's `--phase 6` run crashed with KeyError 'title' when its final review sent a scene back for repair:
    # the run's store held the scene's status and none of the planner's fields. Fix: the planner's entry fills them in,
    # and the store's own fields win where both have one.
    outline = {"items": [{"slug": "s02-b", "title": "Why People Move", "role": "body", "goal": "g"}]}
    item = work_one_node.fill_planned_fields(outline, "s02-b", {"slug": "s02-b", "status": "written", "attempts": 2})
    harness.check("the title, role and goal come from the outline and the status stays",
                  item["title"] == "Why People Move" and item["role"] == "body" and item["status"] == "written"
                  and item["attempts"] == 2, str(item))
    own = work_one_node.fill_planned_fields(outline, "s02-b", {"slug": "s02-b", "role": "summary"})
    harness.check("a field the store holds wins", own["role"] == "summary", str(own))
    harness.check("a scene the outline lacks is returned as it is",
                  work_one_node.fill_planned_fields(outline, "s09-x", {"slug": "s09-x"}) == {"slug": "s09-x"})


def _write_motion_scene(ctx: RunContext,
                        slug: str,
                        word_list: list[str],
                        colour: str) -> None:
    """An accepted `motion` scene standing on the places `word_list` names, its render's timeline holding each place as
    the photo it was fetched into, as phase 5 writes them."""

    record_file_service.write_record(ctx.paths, slug, {"template": "motion", "header": slug, "web_data": {
        "sceneries": [{"src": words, "animation": 1} for words in word_list], "objects": []}})
    scene_dir = scene_build_service.build_scene_dir(ctx, slug)
    scene_dir.mkdir(parents=True, exist_ok=True)
    drawn_list = []
    for index, _words in enumerate(word_list):
        photo_path = scene_dir / f"place-{index}.jpg"
        Image.new("RGB", (1600, 1064), colour).save(photo_path)
        drawn_list.append({"src": str(photo_path), "animation": 1})
    (scene_dir / "timeline.json").write_text(json.dumps({"template": "motion", "data": {"sceneries": drawn_list}}),
                                             encoding="utf-8")


def test_a_motion_designer_sees_every_place_an_earlier_scene_stood_on_defect():
    # Defect: a motion scene's designer placed people on a kitchen photo it never saw, so a person stood in the sink and
    # on an office desk; and a later scene about the same room was told only the scene just before it, so it stood on
    # an empty page. Fix: a motion designer's request shows every place earlier scenes stood on, by its words and its
    # picture, with how to stand people on the floor it shows.
    ctx = _load_run_context()
    _write_outline(ctx)
    _write_motion_scene(ctx, SLUGS[0], ["scenery:bright kitchen with a window"], "#c08040")
    _write_motion_scene(ctx, SLUGS[1], ["scenery:small office desk", "scenery:bright kitchen with a window"], "#4080c0")
    phase_file_service.write_phase_file(ctx.paths, WORK, {"schemaVersion": 1,
                                                          "records": [{"slug": SLUGS[0]}, {"slug": SLUGS[1]}]})
    place_list = work_one_node._list_earlier_places(ctx, SLUGS[3])
    harness.check("each earlier place once, in the order first shown, with the scene that showed it",
                  [(place["words"], place["slug"]) for place in place_list]
                  == [("scenery:bright kitchen with a window", SLUGS[0]), ("scenery:small office desk", SLUGS[1])],
                  str(place_list))
    request = type("Request", (), {})()
    request.findings = []                                         # a first attempt: nothing refused yet
    request.inputs = {"slug": SLUGS[3], "item": {"title": "Back home", "role": "body", "goal": "g"},
                      "plan": {"template": "motion", "cast": [], "agenda_stops": [],
                               "shots": [{"animation": 1, "on_screen": [], "action": "she comes home"}]},
                      "timing": {"slug": SLUGS[3], "duration": 4.0,
                                 "animations": [{"index": 1, "start": 0.0, "end": 4.0, "seconds": 4.0, "text": "Home."}]},
                      "output_kind": "video", "video_title": "Days", "earlier_places": place_list}
    human = visual_messages.build_visual_messages(request)[1].content
    text_list = [part["text"] for part in human if part["type"] == "text"]
    image_list = [part["image_url"]["url"] for part in human if part["type"] == "image_url"]
    harness.check("the request shows both places' pictures, each after its words",
                  len(image_list) == 2 and all(url.startswith("data:image/jpeg;base64,") for url in image_list)
                  and "`scenery:small office desk`, the place of scene" in text_list[-1], str(text_list[-3:]))
    harness.check("and says to stand people on the floor the picture shows, never on a desk",
                  visual_messages.EARLIER_PLACES_NOTE in text_list
                  and "feet on the floor you see, never on a desk" in visual_messages.EARLIER_PLACES_NOTE,
                  str(text_list[:2]))
    plain = dict(request.inputs, earlier_places=[])
    request.inputs = plain
    harness.check("a scene with no earlier place gets the plain text request as before",
                  isinstance(visual_messages.build_visual_messages(request)[1].content, str))


def test_a_new_run_state_carries_the_phase_range_it_was_asked_for():
    state = graph_state.new_run_state(2, 3, is_dry_run=True)
    harness.check("the range and the dry-run flag are in the state",
                  (state["first_phase"], state["last_phase"], state["is_dry_run"]) == (2, 3, True), str(state))
    harness.check("and the loop starts empty", (state["queue"], state["cursor"]) == ([], 0), str(state))


def test_a_phase_that_was_not_asked_for_is_read_from_its_file():
    ctx = _load_run_context()
    _write_outline(ctx)
    update = enumerate_items_node.enumerate_node(graph_state.new_run_state(WORK, FINALIZE), _bind(ctx))
    harness.check("phase 1 completes from disk", update["phases"]["enumerate"] == "complete", str(update))
    harness.check("and hands the loop the scenes the file holds", update["queue"] == SLUGS, str(update))


def test_a_phase_that_was_not_asked_for_and_has_no_file_is_refused():
    ctx = _load_run_context()
    update = enumerate_items_node.enumerate_node(graph_state.new_run_state(WORK, FINALIZE), _bind(ctx))
    harness.check("a missing phase-1 file fails the phase", update["phases"]["enumerate"] == "failed", str(update))
    harness.check("and the run stops there", routing.route_after_enumerate({**update, "first_phase": WORK,
                                                                         "last_phase": FINALIZE}) == "failed")


def test_a_run_that_never_enters_the_loop_does_not_demand_the_item_list():
    ctx = _load_run_context()
    update = enumerate_items_node.enumerate_node(graph_state.new_run_state(FINALIZE, FINALIZE), _bind(ctx))
    harness.check("a run of the last phase alone is not refused for a file it would never read",
                  update == {"phases": {"enumerate": "complete"}, "queue": []}, str(update))


def test_a_resume_does_not_reset_the_items_it_already_finished():
    ctx = _load_run_context()
    _write_outline(ctx)
    enumerate_items_node.enumerate_node(graph_state.new_run_state(WORK, FINALIZE), _bind(ctx))
    ctx.store.set_item_status(SLUGS[0], "written")
    update = enumerate_items_node.enumerate_node(graph_state.new_run_state(WORK, FINALIZE), _bind(ctx))
    harness.check("a second pass keeps the finished item finished",
                  ctx.store.get_item(SLUGS[0])["status"] == "written", str(ctx.store.list_items()))
    harness.check("and queues only what is left", update["queue"] == SLUGS[1:], str(update))



def _write_records(ctx: RunContext,
                   slugs: tuple[str, ...]) -> None:
    phase_file_service.write_phase_file(ctx.paths, WORK, {"schemaVersion": 1,
                                                          "records": [{"slug": slug} for slug in slugs]})


def test_the_finished_phases_are_read_off_the_files_the_folder_holds():
    ctx = _load_run_context()
    phase_file_service.write_phase_file(ctx.paths, ENUMERATE, ITEMS)
    _write_records(ctx, ("item-001",))
    harness.check("an item phase with an item left without its record is not finished",
                  run_resume_service.list_finished_phase_numbers(ctx.paths) == [ENUMERATE])
    harness.check("the item with its record is listed", run_resume_service.list_written_slugs(ctx.paths) == ["item-001"])
    _write_records(ctx, ("item-001", "item-002"))
    harness.check("the scene phase does not count while the phases before it have no files",
                  run_resume_service.describe_finished_phases(ctx.paths) == {"enumerate": "complete"})
    phase_file_service.write_phase_file(ctx.paths, output_contract.PHASE_NUMBERS["script"], {"scenes": []})
    phase_file_service.write_phase_file(ctx.paths, output_contract.PHASE_NUMBERS["narrate"], {"scenes": []})
    harness.check("nor while the director's plan is missing",
                  "work" not in run_resume_service.describe_finished_phases(ctx.paths))
    phase_file_service.write_phase_file(ctx.paths, output_contract.PHASE_NUMBERS["direct"], {"cast": [], "scenes": []})
    finished = run_resume_service.describe_finished_phases(ctx.paths)
    harness.check("every item recorded, after the phases before it, is the item phase finished, in the store's words",
                  finished == {"enumerate": "complete", "script": "complete", "narrate": "complete",
                               "direct": "complete", "work": "complete"}, str(finished))


def test_the_scene_phase_file_lists_its_scenes_under_the_key_the_resume_reads_defect():
    # Defect: phase 4 wrote its scenes under `scenes`, so a resume read no finished scene from the file.
    # Fix: the file keeps the engine's `records` key, which `run_resume_service` reads.
    ctx = _load_run_context()
    _write_outline(ctx)
    enumerate_items_node.enumerate_node(graph_state.new_run_state(WORK, FINALIZE), _bind(ctx))
    ctx.store.set_item_status(SLUGS[0], "written")
    record_file_service.write_record(ctx.paths, SLUGS[0], ANSWERS["visuals"][SLUGS[0]])
    work_one_node.rebuild_phase_file(ctx)
    harness.check("the written scene is read back as written", run_resume_service.list_written_slugs(ctx.paths) == SLUGS[:1],
                  str(phase_file_service.read_phase_file(ctx.paths, WORK)))


def test_a_resume_adopts_the_items_whose_records_are_on_disk_though_its_store_says_pending():
    ctx = _load_run_context()
    _write_outline(ctx)
    enumerate_items_node.enumerate_node(graph_state.new_run_state(WORK, FINALIZE), _bind(ctx))
    _write_records(ctx, (SLUGS[0],))
    update = enumerate_items_node.enumerate_node(graph_state.new_run_state(WORK, FINALIZE), _bind(ctx))
    harness.check("the item whose record is in the item phase's file is written, never asked again",
                  ctx.store.get_item(SLUGS[0])["status"] == "written", str(ctx.store.list_items()))
    harness.check("and only the items without a record are queued", update["queue"] == SLUGS[1:], str(update))


def test_a_plain_resume_of_a_run_begun_at_the_last_phase_never_rebuilds_the_items_or_asks_an_item():
    ctx = _load_run_context()
    _write_outline(ctx)
    _write_records(ctx, (SLUGS[0],))
    before = (ctx.paths.output_root / output_contract.LOOP_ITEMS_FILE).read_bytes()
    records_before = phase_file_service.build_phase_file_path(ctx.paths, WORK).read_bytes()
    args = argparse.Namespace(is_resuming=False, is_dry_run=False, max_attempts=None, logger=logging.getLogger("t"))
    started = run_command._open_run(ctx.paths, args)
    started.data["phases"] = {"work": "complete", "finalize": "blocked"}     # `--from 2`, over item-002 left without a record
    started.save()
    store = run_command._open_run(ctx.paths, argparse.Namespace(**{**vars(args), "is_resuming": True}))
    ctx = dataclasses.replace(ctx, store=store)
    update = enumerate_items_node.enumerate_node(graph_state.new_run_state(ENUMERATE, FINALIZE), _bind(ctx))
    harness.check("the same run is continued", store.path == started.path, str(store.path))
    harness.check("phase 1 is taken from its file", update["phases"]["enumerate"] == "complete", str(update))
    harness.check("the item list is left byte for byte",
                  (ctx.paths.output_root / output_contract.LOOP_ITEMS_FILE).read_bytes() == before)
    harness.check("and so is the item phase's file",
                  phase_file_service.build_phase_file_path(ctx.paths, WORK).read_bytes() == records_before)
    harness.check("no item is queued: the item phase stays as the run recorded it", update["queue"] == [], str(update))
    harness.check("the last phase's block stands, so the resume goes on there", store.get_phase("finalize") == "blocked")

def test_a_script_refused_to_the_end_is_kept_under_its_refused_name_defect():
    # Defect: the scriptwriter's last refused answer stayed on disk as `02_script.json`, the name of an accepted
    # script, so a later `--phase 3` could speak a script the checks had refused.
    model = pipeline_fakes.build_pipeline_model()
    model.answers["script"]["scenes"][2]["animations"][0]["text"] = "The cashier takes 12 orders."
    ctx = _load_run_context(model)
    _write_outline(ctx)
    script_number = output_contract.PHASE_NUMBERS["script"]
    update = write_script_node.write_script_node(graph_state.new_run_state(script_number, script_number), _bind(ctx))
    script_path = phase_file_service.build_phase_file_path(ctx.paths, script_number)
    harness.check("the phase failed", update["phases"]["script"] == "failed", str(update))
    harness.check("no file under the accepted name", not script_path.exists())
    harness.check("the refused answer is kept beside it",
                  (ctx.paths.output_root / "02_script.refused.json").is_file())


def test_a_script_refused_once_is_never_left_as_the_accepted_one_when_the_run_stops_defect():
    # Defect: a run stopped while it waited for the scriptwriter's next attempt; the attempt the fact critic had refused
    # stayed on disk as `02_script.json`, the resume read it as the finished script, and the video spoke its wrong
    # fact. Fix: a refused script leaves the accepted name at once, before the next attempt is asked.
    model = pipeline_fakes.build_pipeline_model()
    model.answers["script"]["scenes"][2]["animations"][0]["text"] = "The cashier takes 12 orders."
    ctx = _load_run_context(model)
    _write_outline(ctx)
    checks = iter([None, "stop"])
    stopping_ctx = dataclasses.replace(ctx, control_check=lambda: next(checks, "stop"))
    script_number = output_contract.PHASE_NUMBERS["script"]
    try:
        write_script_node.write_script_node(graph_state.new_run_state(script_number, script_number), _bind(stopping_ctx))
        harness.check("the run stopped before the second attempt", False, "no stop")
    except ControlStop:
        pass
    script_path = phase_file_service.build_phase_file_path(ctx.paths, script_number)
    harness.check("the refused first attempt is not under the accepted name", not script_path.exists())
    harness.check("a resume finds no finished script",
                  script_number not in run_resume_service.list_finished_phase_numbers(ctx.paths))


def test_the_assembly_refuses_by_name_when_the_narration_timing_is_missing():
    ctx = _load_run_context()
    refused = finalize_run_node.finalize_node(graph_state.new_run_state(FINALIZE, FINALIZE), _bind(ctx))
    harness.check("no timing file fails the last phase", refused["phases"]["finalize"] == "failed", str(refused))


def test_a_resume_naming_accepted_scenes_redoes_every_named_scene_defect():
    # Defect: a Chuck Norris `--resume --item` line naming six scenes redid only the two not yet accepted; a scene an
    # earlier life of the run had marked written was dropped from the queue though named. Fix: a named scene is queued
    # whatever its status, and a resume naming none still queues only the unfinished ones.
    ctx = _load_run_context()
    _write_outline(ctx)
    enumerate_items_node.enumerate_node(graph_state.new_run_state(WORK, FINALIZE), _bind(ctx))
    for slug in SLUGS[:3]:
        ctx.store.set_item_status(slug, "written")
    _write_records(ctx, tuple(SLUGS[:3]))
    ctx.store.set_item_status(SLUGS[3], "blocked")
    named = [SLUGS[0], SLUGS[2], SLUGS[3]]
    named_ctx = dataclasses.replace(ctx, selected_slugs=named)
    update = enumerate_items_node.enumerate_node(graph_state.new_run_state(WORK, WORK), _bind(named_ctx))
    harness.check("every named scene is queued, the accepted ones included", update["queue"] == named, str(update))
    plain = enumerate_items_node.enumerate_node(graph_state.new_run_state(WORK, WORK), _bind(ctx))
    harness.check("a resume naming no scene queues only the unfinished ones", plain["queue"] == SLUGS[3:], str(plain))


def _write_finished_assembly(ctx: RunContext,
                             slug: str) -> tuple[Path, Path]:
    """A run whose video was joined: the scene phase's file naming one clip, the clip, the report, and the store
    saying phase 6 is complete. Give me the clip and the report."""

    clip_path = ctx.paths.output_root / "scenes" / slug / "video.mp4"
    clip_path.parent.mkdir(parents=True, exist_ok=True)
    clip_path.write_bytes(b"clip")
    phase_file_service.write_phase_file(ctx.paths, WORK, {"schemaVersion": 1,
                                                          "records": [{"slug": slug, "clip": f"scenes/{slug}/video.mp4"}]})
    report_path = phase_file_service.write_phase_file(ctx.paths, FINALIZE, {"kind": "video"})
    ctx.store.set_phase("finalize", "complete")

    return clip_path, report_path


def _set_older(path: Path,
               than: Path) -> None:
    older_ns = than.stat().st_mtime_ns - 10**9
    os.utime(path, ns=(older_ns, older_ns))


def test_a_phase_6_run_after_a_scene_was_redone_joins_the_scenes_again_defect():
    # Defect: a Chuck Norris `--resume --phase 6` after redone scenes said "already complete; not rewriting it" and kept
    # the old video. Fix: phase 6 is joined again when the scene phase's file or a scene's clip is newer than its report.
    # The folder has no narration timing, so reaching the assembly shows as its refusal of that missing file.
    ctx = _load_run_context()
    clip_path, report_path = _write_finished_assembly(ctx, SLUGS[0])
    _set_older(clip_path, than=report_path)
    _set_older(phase_file_service.build_phase_file_path(ctx.paths, WORK), than=report_path)
    current = finalize_run_node.finalize_node(graph_state.new_run_state(FINALIZE, FINALIZE), _bind(ctx))
    harness.check("a video joined after its last scene is not joined again",
                  current["phases"]["finalize"] == "complete", str(current))
    _set_older(report_path, than=phase_file_service.build_phase_file_path(ctx.paths, WORK))
    _set_older(clip_path, than=report_path)
    redone = finalize_run_node.finalize_node(graph_state.new_run_state(FINALIZE, FINALIZE), _bind(ctx))
    harness.check("a scene record newer than the video sends phase 6 to the assembly",
                  redone["phases"]["finalize"] == "failed", str(redone))


def test_a_phase_6_run_after_a_scene_was_drawn_again_joins_the_scenes_again_defect():
    # Defect: `render-scene` draws an accepted scene's clip again and says to run `--phase 6`, which then kept the old
    # video. Fix: a clip newer than the report makes phase 6 due, though the scene phase's file did not change.
    ctx = _load_run_context()
    clip_path, report_path = _write_finished_assembly(ctx, SLUGS[0])
    _set_older(report_path, than=clip_path)
    _set_older(phase_file_service.build_phase_file_path(ctx.paths, WORK), than=report_path)
    redrawn = finalize_run_node.finalize_node(graph_state.new_run_state(FINALIZE, FINALIZE), _bind(ctx))
    harness.check("a clip newer than the video sends phase 6 to the assembly",
                  redrawn["phases"]["finalize"] == "failed", str(redrawn))


class _FallbackCardRecorder:
    """Stands in for the text card's Manim render, and keeps the header each card was asked for."""

    def __init__(self) -> None:
        self.header_dict: dict[str, str] = {}

    def render(self,
               output_root: Path,
               scene_timing: dict,
               header: str) -> Path:

        self.header_dict[scene_timing["slug"]] = header

        return output_root / f"{scene_timing['slug']}-card.mp4"


def test_a_phase_5_run_alone_joins_the_scenes_phase_4_accepted_defect():
    # Defect: `run --phase 5` alone turned every scene into a text card, because phase 5 asked the run store which
    # scenes were accepted, and a run of phase 5 alone starts with an empty store.
    # Fix: phase 5 reads the accepted scenes from phase 4's file on disk, and a card's header from the outline.
    ctx = _load_run_context()
    _write_outline(ctx)
    enumerate_items_node.enumerate_node(graph_state.new_run_state(WORK, FINALIZE), _bind(ctx))
    ctx.store.set_item_status(SLUGS[0], "written")
    record_file_service.write_record(ctx.paths, SLUGS[0], ANSWERS["visuals"][SLUGS[0]])
    work_one_node.rebuild_phase_file(ctx)
    clip = scene_build_service.build_scene_dir(ctx, SLUGS[0]) / "video.mp4"
    clip.parent.mkdir(parents=True, exist_ok=True)
    clip.write_bytes(b"")
    identity = RunIdentity(run_id="phase-5-alone", repository=str(ctx.paths.repository), module=ctx.paths.module,
                           output_root=str(ctx.paths.output_root))
    empty_store = RunStore.create(ctx.run_dir / "phase-5-alone.json", identity, budgets={"maxAttempts": 2}, models=[])
    phase_5_ctx = dataclasses.replace(ctx, store=empty_store)
    timing = {"scenes": [{"slug": slug} for slug in SLUGS[:2]]}
    outline_title = json.loads(ctx.paths.loop_items.read_text(encoding="utf-8"))["items"][1]["title"]
    recorder = _FallbackCardRecorder()
    real_render = scene_build_service.render_fallback_card
    scene_build_service.render_fallback_card = recorder.render
    try:
        clips = finalize_run_node._collect_clips(phase_5_ctx, timing)
    finally:
        scene_build_service.render_fallback_card = real_render
    harness.check("the scene phase 4 accepted is joined as its own render",
                  clips[0] == {"slug": SLUGS[0], "path": str(clip), "isFallback": False}, str(clips))
    harness.check("the scene with no accepted render is a text card", clips[1]["isFallback"] is True, str(clips))
    harness.check("and the card is headed by the scene's title from the outline",
                  recorder.header_dict == {SLUGS[1]: outline_title}, str(recorder.header_dict))


def test_a_blocked_scene_that_was_drawn_shows_its_drawing_not_a_text_card_defect():
    # Defect: round 17's video showed four text cards of words only, which the owner never allows, while three of those
    # scenes had been drawn and refused for a detail (small numbers, no place under them). Fix: a blocked scene's last
    # drawing is shown; a text card is left only for a scene that was never drawn.
    ctx = _load_run_context()
    _write_outline(ctx)
    enumerate_items_node.enumerate_node(graph_state.new_run_state(WORK, FINALIZE), _bind(ctx))
    drawn = scene_build_service.build_scene_dir(ctx, SLUGS[0]) / "video.mp4"
    drawn.parent.mkdir(parents=True, exist_ok=True)
    drawn.write_bytes(b"")
    timing = {"scenes": [{"slug": slug} for slug in SLUGS[:2]]}
    recorder = _FallbackCardRecorder()
    real_render = scene_build_service.render_fallback_card
    scene_build_service.render_fallback_card = recorder.render
    try:
        clips = finalize_run_node._collect_clips(ctx, timing)
    finally:
        scene_build_service.render_fallback_card = real_render
    harness.check("the blocked scene that was drawn shows its drawing",
                  clips[0] == {"slug": SLUGS[0], "path": str(drawn), "isFallback": False, "isRefusedDrawing": True},
                  str(clips))
    harness.check("only the scene never drawn is a text card",
                  clips[1]["isFallback"] is True and list(recorder.header_dict) == [SLUGS[1]], str(clips))
    review = {"issues": [{"severity": "major", "scene_to_redo": SLUGS[0]}]}
    harness.check("the final critic's repair leaves a refused drawing alone",
                  finalize_run_node._find_major_issue(review, clips) is None, str(clips))


def test_the_item_list_is_checked_before_anything_is_built_on_it():
    paths = fx.make_paths()
    phase_file_service.write_phase_file(paths, ENUMERATE, {**ITEMS, "items": []})
    harness.check("an empty enumeration is C_EMPTY",
                  "C_EMPTY" in harness.codes(loop_items_validator.validate_loop_items(paths)))
    phase_file_service.write_phase_file(paths, ENUMERATE, {**ITEMS, "items": [{"slug": "Not A Slug"}]})
    harness.check("a slug that cannot be a file name is C_SLUG",
                  "C_SLUG" in harness.codes(loop_items_validator.validate_loop_items(paths)))
    phase_file_service.write_phase_file(paths, ENUMERATE, ITEMS)
    harness.check("a legal item list passes", loop_items_validator.validate_loop_items(paths).ok)


def test_the_call_node_logs_the_call_and_writes_the_record():
    answer = fakes.says(json.dumps(ANSWERS["review"]))
    answer.response_metadata.update({"finish_reason": "stop"})
    ctx = _load_run_context(fakes.scripted(answer))
    chain_dispatch_service.RECORD_WRITERS["review-fixture"] = chain_dispatch_service.RECORD_WRITERS["visualize"]
    chain_dispatch_service.MESSAGE_BUILDERS["review-fixture"] = lambda request: [HumanMessage(content="check")]
    chain_dispatch_service.SCHEMAS["review-fixture"] = chain_dispatch_service.SCHEMAS["review"]
    job = JobRetryContext(role="reviewer", job_kind="review-fixture", phase="work", snapshot_targets=[],
                          inputs={"slug": "item-001"},
                          handles=JobRetryHandles(log=attempt_log_service.claim_attempt_dir(ctx.run_dir, "work",
                                                                                          "item-001", 1)))
    try:
        update = invoke_chain_node.invoke_chain_node({"slug": "item-001", "attempt": 1, "findings": []},
                                                     {"configurable": {"ctx": ctx, "job": job}})
    finally:
        for table in (chain_dispatch_service.RECORD_WRITERS, chain_dispatch_service.MESSAGE_BUILDERS,
                      chain_dispatch_service.SCHEMAS):
            table.pop("review-fixture", None)
    harness.check("the node reports one model call", update["model_calls"] == 1, str(update))
    harness.check("the record is on disk", record_file_service.read_record(ctx.paths, "item-001") == ANSWERS["review"])
    call = call_log_service.read_call_log(call_log_service.build_call_log_path(ctx.paths, "item-001"))
    harness.check("the call log names how the reply ended", call["response"]["finishReason"] == "stop", str(call))
    harness.check("and which way the answer came: a prompted reply's text", call["response"]["answerChannel"] == "text",
                  str(call))
    harness.check("the job's handles carry the result the record node reads",
                  isinstance(job.handles.result, ChainCallResult) and job.handles.result.as_dict()["modelCalls"] == 1)


def test_the_chain_subgraph_is_wired_as_designed():
    ctx = _load_run_context()
    job = JobRetryContext(role="worker", job_kind="work", phase="work", snapshot_targets=[])
    rendered = chain_attempt_loop_graph.build_chain_attempt_graph(ctx, job).get_graph().draw_mermaid()
    for node in ("snapshot", "invoke_chain", "capture", "validate", "record"):
        harness.check(f"the chain subgraph has a `{node}` node", node in rendered, rendered)


def _ask(reply_text: str) -> dict:
    return structured_chain_runner.invoke_structured_chain(fakes.scripted(fakes.says(reply_text)), WorkRecord,
                                                           "function_calling", [HumanMessage(content="x")])


def test_a_reply_that_parsed_to_nothing_is_named_not_passed_on():
    reply = _ask("prose")
    harness.check("nothing parsed", reply["parsed"] is None, str(reply))
    harness.check("and the reason is stated in words", bool(reply["parsing_error"]), str(reply))


def test_a_function_call_the_host_returned_as_text_is_still_the_answer():
    """Measured on a local thinking model: a complete, correct call arrived as the reply's TEXT, in
    the host's own spelling, and nothing read it. A good record was rejected and the attempt lost."""

    reply = _ask('{"name": "WorkRecord", "arguments": {"todo": "a record"}}')
    harness.check("the call is read out of the text", reply["parsed"] == WorkRecord(todo="a record"), str(reply))
    harness.check("and the reply says which way the answer came", reply["answer_channel"] == "text", str(reply))
    harness.check("with no parsing error left standing", reply["parsing_error"] == "", str(reply))


def test_a_prompted_answer_is_logged_as_text_never_as_a_tool_call_defect():
    # Defect: a `prompted` answer, a JSON object written as the reply's text, was logged as `answerChannel: tool_call`,
    # so the call log said the host had made a tool call it never made.
    # Fix: an answer parsed from a prompted reply's text is logged as `text`.
    reply = structured_chain_runner.invoke_structured_chain(fakes.scripted(fakes.says('{"todo": "a record"}')),
                                                            WorkRecord, "prompted", [HumanMessage(content="x")])
    harness.check("the prompted answer parses", reply["parsed"] == WorkRecord(todo="a record"), str(reply))
    harness.check("and is logged as text", reply["answer_channel"] == "text", str(reply))


def test_a_prompted_answer_with_one_misplaced_bracket_is_repaired_and_read_defect():
    # Defect: a director's 12,000-token answer closed a list before its last object ('"text": "x"]}' for '"x"}]}'), the
    # whole answer was refused as unparsed, and the phase cost a 10-minute retry. Fix: such JSON is repaired before it
    # is read, and the schema still judges the repaired object; text with no object stays refused.
    reply = structured_chain_runner.invoke_structured_chain(
        fakes.scripted(fakes.says('{"todo": "a record", "notes": [{"text": "x"]}}')),
        WorkRecord, "prompted", [HumanMessage(content="x")])
    harness.check("the broken answer is repaired and read", reply["parsed"] is not None
                  and reply["parsed"].todo == "a record", str(reply))
    prose = structured_chain_runner.invoke_structured_chain(fakes.scripted(fakes.says("no json here")), WorkRecord,
                                                            "prompted", [HumanMessage(content="x")])
    harness.check("prose with no object is still refused", prose["parsed"] is None and prose["parsing_error"],
                  str(prose))


def test_text_that_only_resembles_a_function_call_is_not_an_answer():
    for label, text in (("another function's name", '{"name": "SomethingElse", "arguments": {"todo": "x"}}'),
                        ("arguments the schema refuses", '{"name": "WorkRecord", "arguments": {"todo": ["not", "text"]}}'),
                        ("a bare record with no call around it", '{"todo": "a record"}'),
                        ("prose that mentions the function", 'I would call WorkRecord with {"todo": "x"}')):
        reply = _ask(text)
        harness.check(f"{label} parses to nothing", reply["parsed"] is None, str(reply))
        harness.check(f"{label} keeps a parsing error in words", bool(reply["parsing_error"]), str(reply))


def test_a_real_function_call_says_it_came_as_one():
    answer = fakes.tool_call("WorkRecord", todo="a record")
    reply = structured_chain_runner.invoke_structured_chain(fakes.scripted(answer), WorkRecord,
                                                            "function_calling", [HumanMessage(content="x")])
    harness.check("a structured call is reported as one", reply["answer_channel"] == "tool_call", str(reply))


def _is_refused_by_the_jail(root: Path,
                            relative: str) -> bool:
    try:
        path_sandbox.resolve_within(root, relative)
    except SandboxError:
        return True

    return False


class _StreamingModel(BaseChatModel):
    """Streams a reply in pieces as an OpenAI-compatible host does: thinking first, then the answer, the end last."""

    pieces: list = []

    @property
    def _llm_type(self) -> str:
        return "streaming-fake"

    def bind_tools(self, tools, **kwargs):
        return self

    def _generate(self, messages, stop=None, run_manager=None, **kwargs):
        raise AssertionError("a function_calling call is streamed, never asked whole")

    def _stream(self, messages, stop=None, run_manager=None, **kwargs):
        for piece in self.pieces:
            yield ChatGenerationChunk(message=piece)


def _ask_streamed(pieces: list,
                  live_path: Path | None = None) -> dict:
    return structured_chain_runner.invoke_structured_chain(_StreamingModel(pieces=pieces), WorkRecord,
                                                           "function_calling", [HumanMessage(content="x")], live_path)


def test_a_structured_call_is_streamed_and_its_pieces_join_into_one_answer():
    """Unstreamed, a reply sends nothing until it ends, so a call thinking for hours is seen by nobody."""

    reply = _ask_streamed([
        AIMessageChunk(content="", additional_kwargs={"reasoning_content": "Check the field. "}),
        AIMessageChunk(content="", additional_kwargs={"reasoning_content": "It is right."}),
        AIMessageChunk(content="", tool_call_chunks=[{"name": "WorkRecord", "args": '{"todo": "a ',
                                                      "id": "c1", "index": 0}]),
        AIMessageChunk(content="", tool_call_chunks=[{"name": None, "args": 'record"}', "id": None, "index": 0}],
                       response_metadata={"finish_reason": "stop"},
                       usage_metadata={"input_tokens": 900, "output_tokens": 40, "total_tokens": 940})])
    harness.check("the streamed tool call parses into the schema", reply["parsed"] == WorkRecord(todo="a record"), str(reply))
    harness.check("and says it came as a tool call", reply["answer_channel"] == "tool_call", str(reply))
    harness.check("the thinking of every piece is kept, in order",
                  message_content_utils.read_reasoning(reply["raw"]) == "Check the field. It is right.", str(reply["raw"]))
    harness.check("and so are the token counts",
                  chain_response_utils.read_token_usage(reply["raw"])["output_tokens"] == 40, str(reply["raw"]))


def test_a_streamed_reply_records_its_wait_for_the_first_word_and_its_speeds_defect():
    # Defect: LM Studio reports token counts but no timing, so every call's prefill and output speed was a dash.
    # Fix: the stream is timed: the wait for the first thought is the prompt's reading, the rest is the writing.
    readings = iter([10.0, 14.0, 22.0])
    old_clock = structured_chain_runner.CLOCK
    structured_chain_runner.CLOCK = lambda: next(readings)
    try:
        reply = structured_chain_runner.read_streamed_reply(_StreamingModel(pieces=[
            AIMessageChunk(content=""),
            AIMessageChunk(content="", additional_kwargs={"reasoning_content": "Check it."}),
            AIMessageChunk(content="done", response_metadata={"finish_reason": "stop"},
                           usage_metadata={"input_tokens": 800, "output_tokens": 160, "total_tokens": 960})]),
            [HumanMessage(content="x")])
    finally:
        structured_chain_runner.CLOCK = old_clock
    usage = chain_response_utils.read_token_usage(reply)
    harness.check("the first thought came 4 s after the call started", usage["first_token_s"] == 4.0, str(usage))
    harness.check("which is the prompt's reading", usage["prompt_duration_s"] == 4.0, str(usage))
    harness.check("and the 8 s after it are the writing", usage["output_duration_s"] == 8.0, str(usage))
    result = ChainCallResult(outcome="completed", model="lmstudio:zai-org/glm-4.7-flash", **usage)
    speed = result.as_speed_dict()
    harness.check("the call line names the model and both speeds",
                  speed["model"] == "lmstudio:zai-org/glm-4.7-flash" and speed["promptTokPerS"] == 200.0
                  and speed["outputTokPerS"] == 20.0, str(speed))


def test_a_reply_ended_early_still_has_an_estimated_output_speed_defect():
    # Defect: a reply the program ended as a loop never received the stream's last chunk with the host's token counts,
    # so the slowest calls (GLM's 1,400-second loop) showed no output tokens and no speed. Fix: the streamed words are
    # counted, about 4 characters a token, and the call line says the number is an estimate.
    readings = iter([0.0, 10.0, 110.0])
    old_clock = structured_chain_runner.CLOCK
    structured_chain_runner.CLOCK = lambda: next(readings)
    try:
        reply = structured_chain_runner.read_streamed_reply(_StreamingModel(pieces=[
            AIMessageChunk(content="", additional_kwargs={"reasoning_content": "x" * 4000}),
            AIMessageChunk(content="", response_metadata={"finish_reason": "stop"})]),
            [HumanMessage(content="x")])
    finally:
        structured_chain_runner.CLOCK = old_clock
    usage = chain_response_utils.read_token_usage(reply)
    harness.check("4,000 streamed characters are about 1,000 tokens, over the 100 s of writing: 10 tokens/s",
                  usage["output_tokens"] == 1000 and usage["is_output_estimated"]
                  and usage["output_duration_s"] == 100.0, str(usage))
    counted = chain_response_utils.read_token_usage(AIMessageChunk(
        content="done", usage_metadata={"input_tokens": 900, "output_tokens": 40, "total_tokens": 940}))
    harness.check("a count the host gave is kept and is no estimate",
                  counted["output_tokens"] == 40 and not counted["is_output_estimated"], str(counted))


def test_a_streamed_thinking_is_written_as_it_comes_and_a_loop_is_ended():
    """A call streamed for two hours where its neighbours took minutes, writing one passage again and again."""

    passage = "Check the field on the page again, it names the gateway and the provider, so the record is right. " * 5
    pieces = [AIMessageChunk(content="", additional_kwargs={"reasoning_content": passage}) for _ in range(40)]
    pieces.append(AIMessageChunk(content="never reached", response_metadata={"finish_reason": "stop"}))
    live = Path(tempfile.mkdtemp()) / structured_chain_runner.LIVE_THINKING_FILE
    reply = _ask_streamed(pieces, live)
    harness.check("the loop is ended before the stream's end", "never reached" not in str(reply["raw"].content),
                  str(reply["raw"].content))
    harness.check("and the reply is marked looped", chain_response_utils.read_finish_reason(reply["raw"]) == "looped",
                  str(reply["raw"].response_metadata))
    harness.check("the thinking so far is on disk, with why it stopped",
                  live.read_text(encoding="utf-8").endswith(structured_chain_runner.LOOP_NOTE),
                  live.read_text(encoding="utf-8")[-200:])
    varied = "".join(f"Item {n} holds the {n}th retry setting with its own value. " for n in range(2000))
    harness.check("a long thinking that does not repeat is no loop", not structured_chain_runner.is_text_looping(varied))
    outline = "  - bullet \"Start with a guess, g\"\n    - sub-bullet \"If g*g is close enough to x, stop\"\n" * 6
    drafts = "".join(f"Item {n} shows the same page again.\n{outline}" for n in range(4))
    harness.check("one page drafted once per item of a batch and once more is no loop",
                  not structured_chain_runner.is_text_looping(drafts))
    menu = "- side panel: left, light grey\n  - heading \"Page tree\"\n  - entry \"Partner onboarding\"\n" * 4
    pages = "".join(f"**Item {n}: section {n}**\n- Facts: the {n}th section holds {n * 7} settings.\n{menu}"
                    for n in range(8))
    harness.check("a menu outlined on each of 8 pages, each page's own text between, is no loop",
                  not structured_chain_runner.is_text_looping(pages))


def test_an_answer_whose_own_text_repeats_is_ended_as_a_loop():
    """An answer written over and over with little thinking ran to its output limit: the check read the thinking alone."""

    draft = ("### Installing the gateway CLI\n\nThe CLI talks to the gateway's admin API and needs Python 3.11 or "
             "later.\n\n```text\npip install acmesync-gateway-cli==2.15.0\n```\n\n")
    pieces = [AIMessageChunk(content=draft) for _ in range(60)]
    pieces.append(AIMessageChunk(content="never reached", response_metadata={"finish_reason": "stop"}))
    reply = structured_chain_runner.read_streamed_reply(_StreamingModel(pieces=pieces), [HumanMessage(content="x")])
    harness.check("the repeating answer is ended before the stream's end and marked looped",
                  "never reached" not in str(reply.content)
                  and chain_response_utils.read_finish_reason(reply) == "looped", str(reply.response_metadata))
    honest = "".join(f"### Step {n}\n\nStep {n} sets the {n}th limit of the gateway to {n * 3} calls.\n\n"
                     for n in range(1, 400))
    harness.check("a long answer that does not repeat runs to its end", "never reached" in str(
        structured_chain_runner.read_streamed_reply(
            _StreamingModel(pieces=[AIMessageChunk(content=honest), AIMessageChunk(content="never reached")]),
            [HumanMessage(content="x")]).content))


def test_an_answer_written_into_a_tool_call_that_repeats_is_ended_as_a_loop():
    """An answer goes into its tool call's arguments, which stream apart from the text: a long answer wrote itself
    over and over there, unseen by a check that read the thinking and the text alone."""

    draft = ("### Discovery\\n\\nVan Helmont weighed the soil before and after the tree grew.\\n\\n"
             "Priestley kept a mouse alive beside a plant.\\n\\n")
    pieces = [AIMessageChunk(content="", tool_call_chunks=[{"name": "WorkRecord", "args": '{"todo": "',
                                                            "id": "c1", "index": 0}])]
    pieces += [AIMessageChunk(content="", tool_call_chunks=[{"name": None, "args": draft, "id": None, "index": 0}])
               for _ in range(60)]
    pieces.append(AIMessageChunk(content="never reached", response_metadata={"finish_reason": "stop"}))
    reply = _ask_streamed(pieces)
    harness.check("the repeating arguments are ended before the stream's end and marked looped",
                  "never reached" not in str(reply["raw"].content)
                  and chain_response_utils.read_finish_reason(reply["raw"]) == "looped", str(reply["raw"].response_metadata))
    harness.check("and nothing parsed from the arguments cut short", reply["parsed"] is None, str(reply["parsed"]))


def test_a_draft_written_again_with_its_closing_sentences_taking_turns_is_ended_as_a_loop_defect():
    # A draft written ten times over, its two closing sentences taking turns, never repeated one passage six times with
    # the same text between, and ran 30 minutes. Now a recent text that says nothing new is a loop.
    body = "".join(f"The gateway's limit {n} holds {n * 7} calls a minute for the provider. " for n in range(40))
    closings = ("That is the whole section.", "The section ends here, with every limit named.")
    drafts = "".join(f"{body}{closings[n % 2]}\n\n" for n in range(10))
    harness.check("a draft written again and again, its closing sentences taking turns, is a loop",
                  structured_chain_runner.is_text_looping(drafts))


def test_the_live_file_shows_the_answer_under_the_thinking_defect():
    # An answer streamed for 25 minutes after its thinking ended, and the live file, which held the thinking alone,
    # showed nothing of it. Now the answer so far is written under the thinking.
    thinking = "".join(f"Step {n} checks field {n} of the record. " for n in range(80))
    answer = "".join(f"Field {n} holds the value {n * 3}. " for n in range(120))
    pieces = [AIMessageChunk(content="", additional_kwargs={"reasoning_content": thinking}),
              AIMessageChunk(content=answer, response_metadata={"finish_reason": "stop"})]
    live = Path(tempfile.mkdtemp()) / structured_chain_runner.LIVE_THINKING_FILE
    structured_chain_runner.read_streamed_reply(_StreamingModel(pieces=pieces), [HumanMessage(content="x")], live)
    live_text = live.read_text(encoding="utf-8")
    harness.check("the live file opens with the thinking", live_text.startswith(thinking.rstrip()), live_text[:200])
    harness.check("and holds the answer so far under it", live_text.endswith(answer), live_text[-200:])


def test_a_slug_that_climbs_out_of_the_output_root_is_refused():
    paths = fx.make_paths()
    for build in (record_file_service.build_record_path, call_log_service.build_call_log_path):
        harness.check(f"{build.__name__} refuses `../`", _is_refused_by_the_build(build, paths))
    harness.check("the jail itself refuses an absolute path outside its root",
                  _is_refused_by_the_jail(paths.output_root, "/etc/passwd"))
    harness.check("an ordinary slug stays under the output root",
                  record_file_service.build_record_path(paths, "item-001").is_relative_to(paths.output_root.resolve()))


def _is_refused_by_the_build(build,
                             paths) -> bool:
    try:
        build(paths, "../../outside")
    except SandboxError:
        return True

    return False


def test_the_setup_commands_are_the_engines_own():
    harness.check("`models` and `probe` are the engine's handlers",
                  callable(setup_commands.cmd_models) and callable(setup_commands.cmd_probe))
