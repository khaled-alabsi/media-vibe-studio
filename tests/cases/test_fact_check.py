"""The fact critic: after each script answer, one call reads the narration for wrong facts and unclear or missing
steps. Its first answer binds: every issue refuses the script, so the scriptwriter fixes it. After that the critic reads
the corrected script again: its minor issues are only recorded, and a major one still refuses."""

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
from graph.nodes.retry_loop import attempt_request_builder
from models import output_contract
from models.run_context import RunContext
from models.run_identity import RunIdentity
from models.run_input_request import RunInputRequest
from prompts import fact_check_messages
from prompts import script_messages
from services import chain_dispatch_service
from services import fact_check_service
from services import narration_service
from services import run_input_service
from services.ignore_list_service import IgnoreList
from services.run_store_service import RunStore
from validators import script_validator

ANSWERS = json.loads(pipeline_fakes.ANSWERS_FILE.read_text(encoding="utf-8"))
WRONG_FACT = {"scene": "s03-order-path", "animation": 2, "kind": "wrong_fact", "severity": "major",
              "detail": "the ticket waits on the rail, not in the oven", "fix": "say the ticket waits on the rail"}


def _load_run_context() -> RunContext:
    """A run folder holding the coffee story's outline and script, written by the program's own record writers."""

    tmp = Path(tempfile.mkdtemp())
    paths = fx.make_paths(tmp)
    identity = RunIdentity(run_id="t", repository=str(paths.repository), module=paths.module,
                           output_root=str(paths.output_root))
    store = RunStore.create(tmp / "run.json", identity, budgets={"maxAttempts": 3}, models=[])
    ctx = RunContext(repository=paths.repository, module=paths.module, paths=paths, store=store, run_dir=tmp,
                     log=logging.getLogger("test"), budget=AttemptBudget(10, 30, 40, 60), ignore=IgnoreList())
    run_input_service.write_run_input(paths.output_root, RunInputRequest(
        topic="How a coffee order flows", document=None, duration_s=60.0, language="en",
        output_file=paths.output_root / "video.mp4"))
    for kind in ("outline", "script"):
        chain_dispatch_service.RECORD_WRITERS[kind](attempt_request_builder.build_standalone_request(ctx, kind),
                                                    ANSWERS[kind])

    return ctx


def _judge(ctx: RunContext,
           issues: list[dict]) -> set[str]:
    (ctx.paths.output_root / output_contract.FACT_CHECK_FILE).write_text(
        json.dumps({"issues": issues, "summary": "checked"}), encoding="utf-8")

    return harness.codes(script_validator.validate_script_facts(ctx.paths))


def test_a_major_fact_issue_refuses_the_script_and_a_minor_one_never_does_defect():
    # Defect: the fact critic's first look refused a script for a minor note, and a creative script was written again
    # for a point the viewer would not miss. A false sentence still must not reach the video.
    # Fix: only a major issue (the viewer would learn something false) refuses; a minor one is recorded in the
    # fact-check file.
    ctx = _load_run_context()
    minor = {**WRONG_FACT, "severity": "minor"}
    harness.check("a wrong fact refuses the script", "FACT_ISSUE" in _judge(ctx, [WRONG_FACT]))
    harness.check("a minor issue passes", "FACT_ISSUE" not in _judge(ctx, [minor]))


def test_a_minor_fact_issue_rides_along_when_a_major_one_sends_the_script_back_defect():
    # Defect: a script sent back for a wrong fact was rewritten with three known minor slips still in it, one a real
    # error, since the scriptwriter was told only the major issue. Fix: when a major issue refuses the script, its
    # minor issues go back too, as soft findings the rewrite fixes; alone they still send nothing back.
    ctx = _load_run_context()
    minor = {**WRONG_FACT, "severity": "minor", "detail": "an IQ test also measures working memory"}
    (ctx.paths.output_root / output_contract.FACT_CHECK_FILE).write_text(
        json.dumps({"issues": [WRONG_FACT, minor], "summary": "checked"}), encoding="utf-8")
    report = script_validator.validate_script_facts(ctx.paths)
    minor_findings = [finding for finding in report.findings if finding.code == "FACT_MINOR"]
    harness.check("the minor issue goes back with the major one, as a soft finding",
                  len(minor_findings) == 1 and minor_findings[0].is_soft
                  and "working memory" in minor_findings[0].detail, report.findings)
    harness.check("a minor issue alone goes back with nothing", not _judge(ctx, [minor]))


def test_no_critic_answer_leaves_the_script_judged_by_code():
    ctx = _load_run_context()
    report = script_validator.validate_script_facts(ctx.paths)
    harness.check("no fact-check file is no finding", "FACT_ISSUE" not in harness.codes(report))


def _count_critic_calls(ctx: RunContext) -> int:
    ctx.model = pipeline_fakes.build_pipeline_model()
    fact_check_service.check_script_facts(ctx, attempt_request_builder.build_standalone_request(ctx, "script"))

    return sum(call["kind"] == "fact-check" for call in ctx.model.calls)


def test_the_critic_is_asked_only_for_a_script_the_code_checks_pass():
    ctx = _load_run_context()
    harness.check("a script the code checks pass, in a fresh run: one critic call", _count_critic_calls(ctx) == 1)
    refused = _load_run_context()
    script = copy.deepcopy(ANSWERS["script"])
    script["scenes"][2]["animations"][0]["text"] = "The cashier takes 12 orders."
    chain_dispatch_service.RECORD_WRITERS["script"](attempt_request_builder.build_standalone_request(refused, "script"),
                                                    script)
    harness.check("a script the digits check refuses: no call", _count_critic_calls(refused) == 0)


def test_a_minor_issue_of_the_critic_is_recorded_and_printed_and_refuses_nothing_defect():
    # Defect: the critic's first look refused a script for a minor note, and a corrected script was never read again, so
    # a wrong fact the rewrite brought in went into the video unread. Fix: the critic reads every script once; its minor
    # issues are written and printed as recorded, and refuse nothing; only a major one refuses.
    ctx = _load_run_context()
    answers_file = ctx.run_dir / "answers.json"
    minor = {**WRONG_FACT, "severity": "minor"}
    answers_file.write_text(json.dumps({**ANSWERS, "fact_check": {"issues": [minor], "summary": "one slip"}}),
                            encoding="utf-8")
    ctx.model = pipeline_fakes.build_pipeline_model(answers_file=answers_file)
    handler = logging.handlers.BufferingHandler(capacity=50)
    old_level = ctx.log.level
    ctx.log.addHandler(handler)
    ctx.log.setLevel(logging.INFO)
    try:
        fact_check_service.check_script_facts(ctx, attempt_request_builder.build_standalone_request(ctx, "script"))
    finally:
        ctx.log.removeHandler(handler)
        ctx.log.setLevel(old_level)
    console = [record.getMessage() for record in handler.buffer]
    harness.check("the corrected script is read by the critic once",
                  sum(call["kind"] == "fact-check" for call in ctx.model.calls) == 1, str(ctx.model.calls)[:300])
    fact_path = ctx.paths.output_root / output_contract.FACT_CHECK_FILE
    harness.check("its issue is written where the script's check reads it",
                  fact_path.is_file() and json.loads(fact_path.read_text(encoding="utf-8"))["issues"] == [minor])
    harness.check("the script's check refuses nothing for its minor issue",
                  "FACT_ISSUE" not in harness.codes(script_validator.validate_script_facts(ctx.paths)))
    harness.check("the console says the minor ones are recorded, and names the issue",
                  any("fact check" in line and "recorded" in line for line in console)
                  and any("the ticket waits on the rail, not in the oven" in line for line in console), console)


def test_on_a_document_run_each_scene_carries_the_paragraphs_it_is_made_from():
    ctx = _load_run_context()
    outline = json.loads(ctx.paths.loop_items.read_text(encoding="utf-8"))
    outline["items"][2]["sourceRefs"] = ["p002"]
    request = attempt_request_builder.build_standalone_request(ctx, "fact-check", inputs={
        "outline": outline, "script": json.loads((ctx.paths.output_root / output_contract.SCRIPT_FILE).read_text(encoding="utf-8")),
        "paragraphs": {"p001": "Coffee basics.", "p002": "The ticket waits on the rail until a barista is free."},
        "output_kind": "video"})
    human_text = str(fact_check_messages.build_fact_check_messages(request)[-1].content)
    harness.check("the cited paragraph is shown under its scene",
                  "[p002] The ticket waits on the rail until a barista is free." in human_text, human_text[:900])
    harness.check("a paragraph no scene cites is not shown", "[p001]" not in human_text)


def test_the_scriptwriter_is_told_each_scenes_budget_in_words_and_in_the_characters_the_check_counts_defect():
    # Defect: two scenes of 30 words against a 23-word budget; one passed and one was refused, because the check counts
    # characters and its words were longer. Fix: the request names the character budget too.
    ctx = _load_run_context()
    request = attempt_request_builder.build_standalone_request(ctx, "script", inputs={
        "run_input": run_input_service.read_run_input(ctx.paths.output_root),
        "outline": json.loads(ctx.paths.loop_items.read_text(encoding="utf-8")),
        "pace": dataclasses.asdict(narration_service.build_pace("en"))})
    human_text = str(script_messages.build_script_messages(request)[-1].content)
    harness.check("each scene's budget names words and characters", " characters): " in human_text, human_text[:700])


def test_the_critic_is_sent_every_animation_by_scene_and_number():
    ctx = _load_run_context()
    request = attempt_request_builder.build_standalone_request(ctx, "fact-check", inputs={
        "outline": json.loads(ctx.paths.loop_items.read_text(encoding="utf-8")),
        "script": json.loads((ctx.paths.output_root / output_contract.SCRIPT_FILE).read_text(encoding="utf-8")),
        "output_kind": "video"})
    human_text = str(fact_check_messages.build_fact_check_messages(request)[-1].content)
    first_animation = ANSWERS["script"]["scenes"][2]["animations"][1]["text"]
    harness.check("each animation is named by its scene and number", "s03-order-path animation 2" in human_text
                  and first_animation in human_text, human_text[:600])


def test_the_critic_sees_what_the_screen_shows_beside_each_sentence_defect():
    # Defect: the critic was sent the words alone, so it could not check a sentence against the screen. Fix: each
    # animation's line is followed by what the screen shows.
    ctx = _load_run_context()
    outline = json.loads(ctx.paths.loop_items.read_text(encoding="utf-8"))
    script = json.loads((ctx.paths.output_root / output_contract.SCRIPT_FILE).read_text(encoding="utf-8"))
    request = attempt_request_builder.build_standalone_request(ctx, "fact-check", inputs={
        "outline": outline, "script": script, "output_kind": "video"})
    human_text = str(fact_check_messages.build_fact_check_messages(request)[-1].content)
    animation = script["scenes"][2]["animations"][1]
    expected_text = f"\"{animation['text']}\"\n    on screen: {animation['cue']}"
    harness.check("the screen's description follows the sentence", expected_text in human_text, human_text[:900])


def test_the_critic_sees_which_scene_is_the_agenda_and_the_mood_of_its_animations_defect():
    # Defect: a roadmap read out calm as "First ..., then ..." passed, because the critic was shown neither which scene
    # was the agenda nor any animation's mood. Fix: the agenda scene is named, and its animations carry their mood.
    ctx = _load_run_context()
    outline = json.loads(ctx.paths.loop_items.read_text(encoding="utf-8"))
    script = json.loads((ctx.paths.output_root / output_contract.SCRIPT_FILE).read_text(encoding="utf-8"))
    outline["items"][1]["role"] = "agenda"
    agenda_slug = outline["items"][1]["slug"]
    agenda_scene = next(scene for scene in script["scenes"] if scene["id"] == agenda_slug)
    agenda_scene["animations"][0]["mood"] = "excited"
    request = attempt_request_builder.build_standalone_request(ctx, "fact-check", inputs={
        "outline": outline, "script": script, "output_kind": "video"})
    human_text = str(fact_check_messages.build_fact_check_messages(request)[-1].content)
    other_lines = [line for line in human_text.splitlines() if " animation " in line and not line.strip().startswith(agenda_slug)]
    harness.check("the agenda scene is named as such", f"Scene {agenda_slug} (the agenda scene)." in human_text,
                  human_text[:600])
    harness.check("an agenda animation carries its mood", f"{agenda_slug} animation 1 (mood excited):" in human_text,
                  human_text[:600])
    harness.check("an animation of another scene carries no mood", not any("(mood " in line for line in other_lines),
                  other_lines[:3])
