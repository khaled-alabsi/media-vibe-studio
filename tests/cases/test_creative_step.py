"""The creative step of the script phase: once the script passes its code checks and the fact critic, the creative worker is
asked one time; its ideas are written to `02_ideas.json`; the scriptwriter's part goes back as one revision round of the
script, checked again as usual; the director's part waits in the file for the director. A model is faked everywhere."""

import copy
import dataclasses
import json
import logging
import logging.handlers
import tempfile
from pathlib import Path

from support import fixtures as fx
from support import harness
from support import pipeline_fakes

from agent_client.attempt_budget import AttemptBudget
from graph import graph_state
from graph.nodes import choose_shots_node
from graph.nodes import write_script_node
from graph.nodes.retry_loop import attempt_request_builder
from models import output_contract
from models.run_context import RunContext
from models.run_identity import RunIdentity
from models.run_input_request import RunInputRequest
from prompts import creative_messages
from prompts import direction_messages
from prompts import script_messages
from services import call_log_service
from services import chain_dispatch_service
from services import creative_service
from services import phase_file_service
from services import run_input_service
from services.ignore_list_service import IgnoreList
from services.run_store_service import RunStore

ANSWERS = json.loads(pipeline_fakes.ANSWERS_FILE.read_text(encoding="utf-8"))
SCRIPT_NUMBER = output_contract.PHASE_NUMBERS["script"]
SCENE = "s03-order-path"
CONTENT_PROPOSAL = {"area": "content", "scene": SCENE, "animation": 1, "stage": "scriptwriter",
                    "idea": "Let the cashier say the line herself: play resource:cashier-interview.m4a from 12.5 to 19.0 s.",
                    "why": "The viewer hears the person who does the work."}
STRUCTURE_PROPOSAL = {"area": "structure", "scene": "", "animation": None, "stage": "scriptwriter",
                      "idea": "Say the ticket's wait on the rail in the opening, since p002 calls it the longest wait.",
                      "why": "The viewer learns the surprise first."}
DESIGN_PROPOSAL = {"area": "design", "scene": SCENE, "animation": 2, "stage": "director",
                   "idea": "Show the rail as a timeline of tickets waiting, not as words.",
                   "why": "The viewer sees the wait."}
POSITION_PROPOSAL = {"area": "position", "scene": "s01-intro", "animation": None, "stage": "director",
                     "idea": "Put the cup in the left half so the presenter's round window at the top right hides nothing.",
                     "why": "Nothing on the frame is covered."}
REVISED_LINE = "The cashier herself says how she sends your order to the kitchen."


class CreativeChatModel(pipeline_fakes.PipelineChatModel):
    """The rehearsal's fake with a creative answer and a revised script of its own: the scriptwriter's call that carries the
    revision answers with `revised_script`, every other script call with the accepted one."""

    revised_script: dict = {}

    def _answer(self, kind: str, human_text: str) -> dict:
        if kind == "script" and script_messages.REVISION_HEADING in human_text:
            return self.revised_script

        return super()._answer(kind, human_text)


def _build_model(proposal_list: list[dict],
                 revised_line: str = REVISED_LINE) -> CreativeChatModel:
    """The fake model: it answers the creative call with `proposal_list`, and the revision with the script whose scene 3 first
    animation says `revised_line`."""

    answers = json.loads(pipeline_fakes.ANSWERS_FILE.read_text(encoding="utf-8"))
    answers["creative"] = {"proposals": proposal_list, "summary": "two ideas"}
    revised = copy.deepcopy(answers["script"])
    revised["scenes"][2]["animations"][0]["text"] = revised_line

    return CreativeChatModel(answers=answers, calls=[], revised_script=revised)


def _build_context(model, tmp: Path | None = None, **request_changes) -> RunContext:
    """A run folder with the coffee story's input and outline, written by the program's own writers."""

    root = tmp or Path(tempfile.mkdtemp())
    paths = fx.make_paths(root)
    run_dir = root / "run"
    run_dir.mkdir(parents=True, exist_ok=True)
    store = RunStore.create(run_dir / "run.json",
                            RunIdentity(run_id="t", repository=str(paths.repository), module=paths.module,
                                        output_root=str(paths.output_root)),
                            budgets={"maxAttempts": 2}, models=[])
    ctx = RunContext(repository=paths.repository, module=paths.module, paths=paths, store=store, run_dir=run_dir,
                     log=logging.getLogger("creative-step"), budget=AttemptBudget(10, 30, 40, 60), ignore=IgnoreList(),
                     model=model)
    request = RunInputRequest(**{"topic": "How a coffee order flows", "document": None, "duration_s": 48.0,
                                 "language": "en", "output_file": paths.output_root / "video.mp4", **request_changes})
    run_input_service.write_run_input(paths.output_root, request)
    chain_dispatch_service.RECORD_WRITERS["outline"](attempt_request_builder.build_standalone_request(ctx, "outline"),
                                                     ANSWERS["outline"])

    return ctx


def _run_script_phase(ctx: RunContext,
                      is_dry_run: bool = False) -> dict:
    return write_script_node.write_script_node(graph_state.new_run_state(SCRIPT_NUMBER, SCRIPT_NUMBER, is_dry_run=is_dry_run),
                                               {"configurable": {"ctx": ctx}})


def _list_call_kinds(model) -> list[str]:
    return [call["kind"] for call in model.calls]


def _read_script_text(ctx: RunContext) -> str:
    script = json.loads((ctx.paths.output_root / output_contract.SCRIPT_FILE).read_text(encoding="utf-8"))

    return script["scenes"][2]["animations"][0]["text"]


def _read_ideas(ctx: RunContext) -> dict:
    return json.loads((ctx.paths.output_root / output_contract.IDEAS_FILE).read_text(encoding="utf-8"))


def _capture_log(ctx: RunContext):
    """Give me the context's log lines as a list the test reads, and the handler to remove."""

    handler = logging.handlers.BufferingHandler(capacity=200)
    ctx.log.addHandler(handler)
    ctx.log.setLevel(logging.INFO)

    return handler


def test_the_creative_worker_is_asked_once_after_the_script_passes_both_checks_and_its_ideas_are_written_to_a_phase_file():
    model = _build_model([DESIGN_PROPOSAL, POSITION_PROPOSAL])
    ctx = _build_context(model)
    update = _run_script_phase(ctx)
    harness.check("the script phase completes", update["phases"]["script"] == "complete", str(update))
    harness.check("the fact critic is asked before the creative worker, and the creative worker once, last",
                  _list_call_kinds(model) == ["script", "fact-check", "creative"], str(_list_call_kinds(model)))
    ideas = _read_ideas(ctx)
    harness.check("the file holds the proposals as the worker gave them", ideas["proposals"] == [DESIGN_PROPOSAL, POSITION_PROPOSAL],
                  str(ideas))
    harness.check("the file holds the summary", ideas["summary"] == "two ideas", str(ideas))
    harness.check("no proposal is the scriptwriter's, so no revision waits", ideas["scriptRevision"] == "none", str(ideas))
    fact_check_path = ctx.paths.output_root / output_contract.FACT_CHECK_FILE
    harness.check("the file is 02_ideas.json, beside the fact check's", output_contract.IDEAS_FILE == "02_ideas.json"
                  and fact_check_path.is_file() and (fact_check_path.parent / "02_ideas.json").is_file())
    harness.check("the script is the accepted one, untouched", _read_script_text(ctx)
                  == ANSWERS["script"]["scenes"][2]["animations"][0]["text"])


def test_the_creative_call_is_counted_in_the_runs_calls_under_its_own_kind():
    model = _build_model([DESIGN_PROPOSAL])
    ctx = _build_context(model)
    _run_script_phase(ctx)
    row_list = [row for row in call_log_service.read_call_metrics(ctx.run_dir) if row.get("kind") == "creative"]
    harness.check("one line names the creative call under the script phase",
                  [(row["phase"], row["kind"]) for row in row_list] == [("script", "creative")], str(row_list))


def test_a_resume_reads_the_ideas_file_and_asks_the_worker_nothing():
    first_model = _build_model([DESIGN_PROPOSAL, POSITION_PROPOSAL])
    ctx = _build_context(first_model)
    _run_script_phase(ctx)
    ideas_path = ctx.paths.output_root / output_contract.IDEAS_FILE
    before = ideas_path.read_bytes()
    second_model = _build_model([STRUCTURE_PROPOSAL])
    resumed = dataclasses.replace(ctx, model=second_model)
    ideas = creative_service.find_ideas(resumed)
    harness.check("the second life asked no model", second_model.calls == [], str(second_model.calls))
    harness.check("the ideas are the file's", ideas is not None and ideas["proposals"] == [DESIGN_PROPOSAL, POSITION_PROPOSAL])
    harness.check("the file is unchanged", ideas_path.read_bytes() == before)
    update = _run_script_phase(resumed)
    harness.check("a phase that is complete in the store reads its file and asks no model", second_model.calls == []
                  and update["phases"]["script"] == "complete", str(second_model.calls))


def test_ideas_made_for_another_script_are_not_read_as_this_scripts_defect():
    # Defect (found in the design): a run stopped between two revision attempts, the refused revision had left the accepted
    # name, the script was written again from nothing, and the old ideas were read for a script they were not made for.
    # Fix: the ideas file keeps the hash of the script it was made for, and another script gets the worker asked again.
    first_model = _build_model([DESIGN_PROPOSAL])
    ctx = _build_context(first_model)
    _run_script_phase(ctx)
    script_path = ctx.paths.output_root / output_contract.SCRIPT_FILE
    other = json.loads(script_path.read_text(encoding="utf-8"))
    other["scenes"][0]["animations"][0]["text"] = "Another opening line for another script."
    script_path.write_text(json.dumps(other), encoding="utf-8")
    second_model = _build_model([POSITION_PROPOSAL])
    creative_service.find_ideas(dataclasses.replace(ctx, model=second_model))
    harness.check("the worker is asked again", _list_call_kinds(second_model) == ["creative"], str(second_model.calls))
    harness.check("the file now holds the new ideas", _read_ideas(ctx)["proposals"] == [POSITION_PROPOSAL])


def test_the_scriptwriters_proposals_go_back_as_one_revision_and_the_revised_script_is_checked_again_by_code_and_the_critic():
    model = _build_model([CONTENT_PROPOSAL, STRUCTURE_PROPOSAL, DESIGN_PROPOSAL])
    ctx = _build_context(model)
    update = _run_script_phase(ctx)
    harness.check("the phase completes", update["phases"]["script"] == "complete", str(update))
    harness.check("the script is written, checked, shown to the creative worker, written again and checked again",
                  _list_call_kinds(model) == ["script", "fact-check", "creative", "script", "fact-check"],
                  str(_list_call_kinds(model)))
    revision_human = [call["human"] for call in model.calls if call["kind"] == "script"][1]
    harness.check("the revision names the accepted script", ANSWERS["script"]["scenes"][2]["animations"][1]["text"]
                  in revision_human)
    harness.check("the revision carries each of the scriptwriter's proposals",
                  CONTENT_PROPOSAL["idea"] in revision_human and STRUCTURE_PROPOSAL["idea"] in revision_human)
    harness.check("the revision carries none of the director's", DESIGN_PROPOSAL["idea"] not in revision_human)
    harness.check("the revised script is the script", _read_script_text(ctx) == REVISED_LINE, _read_script_text(ctx))
    harness.check("the file says the revision was taken", _read_ideas(ctx)["scriptRevision"] == "done")
    harness.check("the first script call carries no revision",
                  script_messages.REVISION_HEADING not in [call["human"] for call in model.calls if call["kind"] == "script"][0])


def test_a_revision_the_checks_refuse_leaves_the_accepted_script_and_its_fact_check_in_place():
    model = _build_model([CONTENT_PROPOSAL], revised_line="The cashier takes 12 orders.")
    ctx = _build_context(model)
    update = _run_script_phase(ctx)
    harness.check("the phase still completes", update["phases"]["script"] == "complete", str(update))
    harness.check("the accepted script is the script", _read_script_text(ctx)
                  == ANSWERS["script"]["scenes"][2]["animations"][0]["text"], _read_script_text(ctx))
    harness.check("the file says the revision was refused and the accepted script kept",
                  _read_ideas(ctx)["scriptRevision"] == "kept")
    harness.check("the revision was asked for twice, and the critic never read a script the code checks refused",
                  _list_call_kinds(model) == ["script", "fact-check", "creative", "script", "script"],
                  str(_list_call_kinds(model)))
    fact_check = json.loads((ctx.paths.output_root / output_contract.FACT_CHECK_FILE).read_text(encoding="utf-8"))
    harness.check("the fact check on disk is the accepted script's", fact_check == ANSWERS["fact_check"], str(fact_check))
    harness.check("the refused revision is kept beside it, never under the accepted name",
                  (ctx.paths.output_root / "02_script.refused.json").is_file())


def test_the_revision_message_gives_the_script_as_it_was_accepted_and_says_each_idea_may_be_left():
    ctx = _build_context(None)
    model = _build_model([CONTENT_PROPOSAL])
    ctx.model = model
    run_input = run_input_service.read_run_input(ctx.paths.output_root)
    inputs = {"run_input": run_input, "outline": json.loads(ctx.paths.loop_items.read_text(encoding="utf-8")),
              "pace": {"chars_per_second": 15.0, "animation_gap_s": 0.25, "tail_s": 0.6},
              "revision": {"script": ANSWERS["script"], "proposals": [CONTENT_PROPOSAL, STRUCTURE_PROPOSAL]}}
    request = attempt_request_builder.build_standalone_request(ctx, "script", inputs=inputs)
    human_text = str(script_messages.build_script_messages(request)[-1].content)
    harness.check("the heading says what follows", script_messages.REVISION_HEADING in human_text, human_text[-1200:])
    harness.check("the accepted script is there as json", json.dumps(ANSWERS["script"]["scenes"][0]["animations"][0]["text"])
                  [1:-1] in human_text)
    harness.check("each idea is there with its place and its reason",
                  f"- {SCENE} animation 1 (content): {CONTENT_PROPOSAL['idea']} Why: {CONTENT_PROPOSAL['why']}" in human_text
                  and f"- the whole video (structure): {STRUCTURE_PROPOSAL['idea']}" in human_text, human_text[-1200:])
    harness.check("the scriptwriter may use each idea or leave it", "use each idea or leave it" in human_text)
    plain = script_messages.build_script_messages(
        attempt_request_builder.build_standalone_request(ctx, "script", inputs={k: v for k, v in inputs.items()
                                                                                  if k != "revision"}))
    harness.check("a first request has no revision block", script_messages.REVISION_HEADING not in str(plain[-1].content))


def test_the_director_is_given_the_directors_proposals_only_and_may_use_each_or_leave_it():
    ctx = _build_context(None)
    outline = json.loads(ctx.paths.loop_items.read_text(encoding="utf-8"))
    timing = {"language": "en", "scenes": [{"slug": scene["id"], "duration": 3.0, "animations": [
        {"index": 1, "start": 0.0, "end": 3.0, "seconds": 3.0, "words": 4, "text": scene["animations"][0]["text"],
         "cue": scene["animations"][0]["cue"]}]} for scene in ANSWERS["script"]["scenes"]]}
    inputs = {"outline": outline, "timing": timing, "allowed": ["diagram", "log"], "characters": [], "output_kind": "video",
              "owner_request": None}
    without = str(direction_messages.build_direction_messages(
        attempt_request_builder.build_standalone_request(ctx, "direct", inputs={**inputs, "ideas": []}))[-1].content)
    harness.check("a run with no ideas sends the director exactly what it sent before",
                  without == str(direction_messages.build_direction_messages(
                      attempt_request_builder.build_standalone_request(ctx, "direct", inputs=inputs))[-1].content))
    harness.check("and the message holds no ideas block", direction_messages.IDEAS_HEADING not in without)
    human_text = str(direction_messages.build_direction_messages(attempt_request_builder.build_standalone_request(
        ctx, "direct", inputs={**inputs, "ideas": [DESIGN_PROPOSAL, POSITION_PROPOSAL]}))[-1].content)
    harness.check("the ideas block says use each or leave it", direction_messages.IDEAS_HEADING in human_text
                  and "use each one or leave it" in human_text, human_text[-1500:])
    harness.check("each design and position idea is there with its place",
                  f"- {SCENE} animation 2 (design): {DESIGN_PROPOSAL['idea']}" in human_text
                  and f"- s01-intro (position): {POSITION_PROPOSAL['idea']}" in human_text, human_text[-1500:])
    harness.check("the block comes after the scenes", human_text.index(direction_messages.IDEAS_HEADING)
                  > human_text.index("Scenes, in order"))


def test_the_directors_phase_reads_its_proposals_from_the_ideas_file_and_none_without_one():
    model = _build_model([CONTENT_PROPOSAL, DESIGN_PROPOSAL, POSITION_PROPOSAL])
    ctx = _build_context(model)
    _run_script_phase(ctx)
    timing = {"language": "en", "scenes": [{"slug": scene["id"], "duration": 3.0, "animations": []}
                                           for scene in ANSWERS["script"]["scenes"]]}
    phase_file_service.write_phase_file(ctx.paths, output_contract.PHASE_NUMBERS["narrate"], timing)
    inputs = choose_shots_node._build_direction_job(ctx).inputs
    harness.check("the director's job carries the design and position proposals and not the content one",
                  inputs["ideas"] == [DESIGN_PROPOSAL, POSITION_PROPOSAL], str(inputs["ideas"]))
    (ctx.paths.output_root / output_contract.IDEAS_FILE).unlink()
    harness.check("a run with no ideas file gives the director none",
                  choose_shots_node._build_direction_job(ctx).inputs["ideas"] == [])


def test_a_creative_worker_that_gives_no_answer_leaves_the_script_as_accepted_and_the_phase_complete():
    model = _build_model([DESIGN_PROPOSAL])
    model.answers["creative"] = {"proposals": [{"area": "colour"}], "summary": "broken"}
    ctx = _build_context(model)
    handler = _capture_log(ctx)
    try:
        update = _run_script_phase(ctx)
    finally:
        ctx.log.removeHandler(handler)
    console = [record.getMessage() for record in handler.buffer]
    harness.check("the phase completes", update["phases"]["script"] == "complete", str(update))
    harness.check("the script is the accepted one", _read_script_text(ctx)
                  == ANSWERS["script"]["scenes"][2]["animations"][0]["text"])
    harness.check("no ideas file is written, so nothing a resume reads is wrong",
                  not (ctx.paths.output_root / output_contract.IDEAS_FILE).exists())
    harness.check("the console says the worker gave no answer", any("creative no answer" in line for line in console), console)
    harness.check("the unanswered reply is kept", any((ctx.run_dir / call_log_service.UNANSWERED_DIR_NAME).glob("*creative*")))


def test_an_empty_list_with_its_reason_is_written_so_a_resume_does_not_ask_again_and_no_revision_is_asked():
    model = _build_model([])
    model.answers["creative"] = {"proposals": [], "summary": "The video already shows every step."}
    ctx = _build_context(model)
    _run_script_phase(ctx)
    harness.check("one creative call and no revision", _list_call_kinds(model) == ["script", "fact-check", "creative"],
                  str(_list_call_kinds(model)))
    ideas = _read_ideas(ctx)
    harness.check("the file holds the empty list and the reason",
                  ideas["proposals"] == [] and ideas["summary"] == "The video already shows every step.", str(ideas))


def test_proposals_the_cleaning_changes_are_said_on_the_console_and_kept_clean_in_the_file():
    invented = {**DESIGN_PROPOSAL, "scene": "s09-invented"}
    wrong_stage = {**DESIGN_PROPOSAL, "stage": "scriptwriter"}
    model = _build_model([invented, wrong_stage])
    ctx = _build_context(model)
    handler = _capture_log(ctx)
    try:
        _run_script_phase(ctx)
    finally:
        ctx.log.removeHandler(handler)
    console = [record.getMessage() for record in handler.buffer]
    ideas = _read_ideas(ctx)
    harness.check("the invented scene's proposal is not in the file", [p["scene"] for p in ideas["proposals"]] == [SCENE],
                  str(ideas))
    harness.check("the design proposal belongs to the director whatever stage it was given",
                  ideas["proposals"][0]["stage"] == "director" and ideas["scriptRevision"] == "none", str(ideas))
    harness.check("what was dropped is said", any("s09-invented" in line for line in console), console)


def test_a_studio_projects_owner_written_script_is_never_sent_to_the_creative_worker():
    model = _build_model([DESIGN_PROPOSAL])
    ctx = _build_context(model)
    run_input_service.write_studio_follow(ctx.paths.output_root, {}, "landscape")
    _run_script_phase(ctx)
    harness.check("no creative call", "creative" not in _list_call_kinds(model), str(_list_call_kinds(model)))
    harness.check("no ideas file", not (ctx.paths.output_root / output_contract.IDEAS_FILE).exists())


def test_a_dry_run_shows_the_creative_request_for_a_script_on_disk_and_asks_no_model():
    model = _build_model([DESIGN_PROPOSAL])
    ctx = _build_context(model)
    chain_dispatch_service.RECORD_WRITERS["script"](attempt_request_builder.build_standalone_request(ctx, "script"),
                                                    ANSWERS["script"])
    _run_script_phase(ctx, is_dry_run=True)
    request_dir = ctx.run_dir / "dry-run" / "creative"
    harness.check("the creative request is written beside the script's",
                  (request_dir / "system-prompt.md").is_file() and (request_dir / "human-message.md").is_file())
    harness.check("it shows the accepted script's words", ANSWERS["script"]["scenes"][2]["animations"][1]["text"]
                  in (request_dir / "human-message.md").read_text(encoding="utf-8"))
    harness.check("no model was asked", model.calls == [], str(model.calls))


def test_the_creative_request_shows_every_animation_by_scene_and_number_with_the_documents_paragraphs_and_the_owners_files():
    owner_request = {"folder": "x", "idea": "How a coffee order flows", "durationSeconds": None, "language": None,
                     "sections": {"video": "Idea: How a coffee order flows", "planner": "", "scriptwriter": "Keep it warm.",
                                  "director": "Use the owner's photo.", "sceneDesigner": "SCENE DESIGNER ONLY", "notes": ""},
                     "resources": ["cashier.jpg", "kitchen-tour.mp4", "cashier-interview.m4a"],
                     "clips": {"kitchen-tour.mp4": {"width": 1280, "height": 720, "seconds": 18.5}},
                     "sounds": {"cashier-interview.m4a": {"seconds": 41.0}}, "skippedFiles": [], "document": ""}
    ctx = _build_context(None, owner_request=owner_request)
    run_input = run_input_service.read_run_input(ctx.paths.output_root)
    run_input["paragraphs"] = [{"id": "p001", "text": "Coffee basics."},
                               {"id": "p002", "text": "The ticket waits on the rail until a barista is free."}]
    run_input["request"] = owner_request
    outline = json.loads(ctx.paths.loop_items.read_text(encoding="utf-8"))
    request = attempt_request_builder.build_standalone_request(
        ctx, "creative", inputs={"run_input": run_input, "outline": outline, "script": ANSWERS["script"]})
    messages = creative_messages.build_creative_messages(request)
    human_text = str(messages[-1].content)
    harness.check("each animation is named by its scene and number with its words and cue",
                  f"{SCENE} animation 2" in human_text
                  and ANSWERS["script"]["scenes"][2]["animations"][1]["text"] in human_text
                  and ANSWERS["script"]["scenes"][2]["animations"][1]["cue"] in human_text, human_text[:900])
    harness.check("the scene's goal is shown", outline["items"][2]["goal"] in human_text)
    harness.check("the document's paragraphs are shown", "[p002] The ticket waits on the rail" in human_text, human_text[-1500:])
    harness.check("a video clip is named with its size and length",
                  "`resource:kitchen-tour.mp4` (1280 x 720, 18.5 s long)" in human_text, human_text[-1500:])
    harness.check("a sound file is named with its length", "`resource:cashier-interview.m4a` (41.0 s long)" in human_text)
    harness.check("a picture is named", "`resource:cashier.jpg`" in human_text)
    harness.check("the owner's words for the scriptwriter and the director are read, and not the scene designer's",
                  "Keep it warm." in human_text and "Use the owner's photo." in human_text
                  and "SCENE DESIGNER ONLY" not in human_text)
    bare = _build_context(None)
    bare_request = attempt_request_builder.build_standalone_request(
        bare, "creative", inputs={"run_input": run_input_service.read_run_input(bare.paths.output_root),
                                  "outline": outline, "script": ANSWERS["script"]})
    harness.check("a run with no files says so", "The owner gave no picture, sound file or video clip"
                  in str(creative_messages.build_creative_messages(bare_request)[-1].content))
