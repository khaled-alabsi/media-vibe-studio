"""The chain attempt loop, driven by a scripted model. No host, no network, deterministic.

The claim under test is the same one the agent loop rests on: what the model RETURNED decides
nothing. A record is accepted because a validator read it off disk, and a response that parsed to
nothing is a rejected attempt rather than an empty success.
"""

import json
import logging
import tempfile
from itertools import count
from pathlib import Path

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from pydantic import BaseModel

from support import fakes
from support import fixtures as fx
from support import harness

import config
from agent_client.attempt_budget import AttemptBudget
from config import ModelSettings
from graph.nodes.chain_attempt_loop import chain_attempt_loop_runner
from graph.nodes.retry_loop import attempt_request_builder
from models.job_retry_context import JobRetryContext, JobRetryHandles
from models.run_context import RunContext
from models.run_identity import RunIdentity
from services import call_log_service
from services import chain_dispatch_service
from services import post_call_service
from services import record_file_service
from services import validation_service
from services.ignore_list_service import IgnoreList
from services.run_store_service import RunStore
from validators import chain_response_validator

# What the program SHIPS, read before any test below has registered a kind of its own.
SHIPPED_KINDS = {"builders": set(chain_dispatch_service.MESSAGE_BUILDERS),
                 "schemas": set(chain_dispatch_service.SCHEMAS),
                 "writers": set(chain_dispatch_service.RECORD_WRITERS),
                 "validators": set(validation_service.VALIDATORS),
                 "post_calls": set(post_call_service.POST_CALL_STEPS)}

SLUG = "item-001"
FIXTURE_ROLE = "fixture-worker"                               # a role of this test's own, pinned to function_calling
_KINDS = count(1)
IMAGE_PART = {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64,AAAA"}}


class FixtureRecord(BaseModel):
    """The structure the scripted model is asked for."""

    title: str


def _build_fixture_messages(request) -> list:
    text = f"attempt {request.attempt}; findings: {[f.get('code') for f in request.findings]}"

    return [SystemMessage(content="fixture system text"),
            HumanMessage(content=[{"type": "text", "text": text}, IMAGE_PART])]


def _write_fixture_record(request, parsed: dict) -> Path:
    return record_file_service.write_record(request.paths, str(request.inputs["slug"]), parsed)


def _validate_fixture(ctx, request, snapshot):
    slug = str(request.inputs["slug"])
    report = chain_response_validator.validate_chain_response(
        call_log_service.build_call_log_path(request.paths, slug), slug)
    if report.ok and not record_file_service.build_record_path(request.paths, slug).is_file():
        report.add("RECORD_MISSING", "the record was not written", fix="write it")

    return report


def _register_fixture_kind() -> str:
    kind = f"fixture-{next(_KINDS)}"
    chain_dispatch_service.MESSAGE_BUILDERS[kind] = _build_fixture_messages
    chain_dispatch_service.SCHEMAS[kind] = FixtureRecord
    chain_dispatch_service.RECORD_WRITERS[kind] = _write_fixture_record
    validation_service.VALIDATORS[kind] = _validate_fixture
    post_call_service.POST_CALL_STEPS[kind] = None

    return kind


def _remove_fixture_kind(kind: str) -> None:
    for table in (chain_dispatch_service.MESSAGE_BUILDERS, chain_dispatch_service.SCHEMAS,
                  chain_dispatch_service.RECORD_WRITERS, validation_service.VALIDATORS,
                  post_call_service.POST_CALL_STEPS):
        table.pop(kind, None)


def _load_run_context(model,
                      kind: str) -> tuple[RunContext, JobRetryContext]:
    tmp = Path(tempfile.mkdtemp())
    paths = fx.make_paths(tmp)
    run_dir = tmp / "run"
    run_dir.mkdir(parents=True, exist_ok=True)
    store = RunStore.create(run_dir / "run.json",
                            RunIdentity(run_id="t", repository=str(paths.repository),
                                        module=paths.module, output_root=str(paths.output_root)),
                            budgets={"maxAttempts": 3}, models=[])
    store.seed_items([{"slug": SLUG, "status": "pending"}])
    ctx = RunContext(repository=paths.repository, module=paths.module, paths=paths, store=store,
                     run_dir=run_dir, log=logging.getLogger("test"), budget=AttemptBudget(10, 30, 40, 60),
                     ignore=IgnoreList(), model=model)
    # the fixtures answer through a tool call, so this test's role is pinned to the method that reads one
    config.settings.models[FIXTURE_ROLE] = ModelSettings(spec="lmstudio:fixture", structured_method="function_calling")
    job = JobRetryContext(role=FIXTURE_ROLE, job_kind=kind, phase="work",
                          snapshot_targets=[record_file_service.build_record_path(paths, SLUG),
                                            call_log_service.build_call_log_path(paths, SLUG)],
                          inputs={"slug": SLUG}, handles=JobRetryHandles())

    return ctx, job


def _answer(title: str,
            thinking: str = "") -> AIMessage:
    message = fakes.tool_call("FixtureRecord", title=title)
    message.additional_kwargs["reasoning_content"] = thinking
    message.response_metadata.update({"done_reason": "stop", "prompt_eval_count": 1200, "eval_count": 300,
                                      "prompt_eval_duration": 2_000_000_000, "eval_duration": 6_000_000_000})

    return message


def _run(model) -> tuple[RunContext, JobRetryContext, object]:
    kind = _register_fixture_kind()
    try:
        ctx, job = _load_run_context(model, kind)
        outcome = chain_attempt_loop_runner.run_chain_attempt_loop(ctx, job, slug=SLUG, label=SLUG,
                                                                   max_attempts=3)
    finally:
        _remove_fixture_kind(kind)

    return ctx, job, outcome


def test_the_shipped_dispatch_tables_agree_with_each_other():
    """A kind the loop can dispatch has a row in EVERY table, checked on what the program ships."""

    harness.check("the program ships at least one chain kind", bool(SHIPPED_KINDS["builders"]),
                  str(SHIPPED_KINDS))
    harness.check("every shipped kind has a schema", SHIPPED_KINDS["builders"] == SHIPPED_KINDS["schemas"],
                  str(SHIPPED_KINDS))
    attempt_kinds = SHIPPED_KINDS["builders"] - chain_dispatch_service.SUB_CALL_KINDS
    harness.check("every shipped attempt kind has a record writer",
                  attempt_kinds <= SHIPPED_KINDS["writers"], str(SHIPPED_KINDS))
    harness.check("every shipped attempt kind has a post-call row",
                  attempt_kinds <= SHIPPED_KINDS["post_calls"], str(SHIPPED_KINDS))
    # Two checks, never `builders == writers`: a kind answered through a conversation's submit tool has a writer and a
    # validator and no message builder, since the tool's schema is its schema and the conversation its message. A
    # playbook that adds such a conversation adds its submit tools' kinds to the right-hand side of this one.
    harness.check("every record writer serves a dispatched kind",
                  SHIPPED_KINDS["writers"] <= SHIPPED_KINDS["builders"],
                  str(SHIPPED_KINDS["writers"] - SHIPPED_KINDS["builders"]))
    harness.check("every shipped attempt kind has a validator",
                  attempt_kinds <= SHIPPED_KINDS["validators"], str(SHIPPED_KINDS))
    harness.check("a sub-call kind has a builder and a schema, and nothing an attempt needs",
                  chain_dispatch_service.SUB_CALL_KINDS <= SHIPPED_KINDS["schemas"]
                  and not chain_dispatch_service.SUB_CALL_KINDS & (SHIPPED_KINDS["writers"] | SHIPPED_KINDS["validators"]),
                  str(SHIPPED_KINDS))


def test_an_unknown_kind_raises_rather_than_defaulting():
    try:
        chain_dispatch_service.build_messages(type("Request", (), {"job_kind": "no-such-kind"})())
    except KeyError as exc:
        harness.check("the refusal names the kind", "no-such-kind" in str(exc), str(exc))
    else:
        harness.check("an unknown chain kind raises", False)


def test_a_parsed_answer_is_written_by_the_program_and_accepted():
    ctx, job, outcome = _run(fakes.scripted(_answer("what the picture shows", thinking="I looked at it.")))
    harness.check("a parsed record is accepted", outcome.is_accepted is True, outcome.summary)
    harness.check("in one attempt", outcome.attempts == 1, f"attempts={outcome.attempts}")
    record = json.loads(record_file_service.build_record_path(ctx.paths, SLUG).read_text(encoding="utf-8"))
    harness.check("the record on disk is what the model returned", record == {"title": "what the picture shows"},
                  str(record))
    call = json.loads(call_log_service.build_call_log_path(ctx.paths, SLUG).read_text(encoding="utf-8"))
    harness.check("the call log keeps the thinking", call["response"]["thinking"] == "I looked at it.", str(call))
    harness.check("and how the response ended", call["response"]["finishReason"] == "stop", str(call))
    harness.check("and the rendered prompt, as text", "attempt 1" in call["request"]["human"], str(call["request"]))
    harness.check("with the image named by its size, never pasted", "AAAA" not in json.dumps(call["request"]),
                  str(call["request"]))
    harness.check("the image still reached the model", IMAGE_PART in ctx.model.calls[0][1].content,
                  str(ctx.model.calls[0][1].content))
    rows = call_log_service.read_call_metrics(ctx.run_dir)
    harness.check("one metrics row was appended", len(rows) == 1, str(rows))
    harness.check("carrying the prompt tokens the host reported", rows[0]["promptTokens"] == 1200, str(rows))


def test_thinking_with_no_answer_is_rejected_and_retried():
    """The defect this loop exists for: a model that spent its whole reply thinking."""

    model = fakes.scripted(fakes.cut_off(thinking="planning, planning"), _answer("second time lucky"))
    ctx, job, outcome = _run(model)
    harness.check("the second attempt is accepted", outcome.is_accepted is True, outcome.summary)
    harness.check("after two attempts", outcome.attempts == 2, f"attempts={outcome.attempts}")
    first = ctx.store.list_attempts_for("work", SLUG)[0]
    harness.check("the first attempt was rejected for being cut short",
                  "RESPONSE_CUT_AT_LIMIT" in {f["code"] for f in first["validation"]["findings"]}, str(first))
    # the call log shares its file name with the record, so its copy carries its folder's name in front
    captured = ctx.run_dir / first["logDir"] / "output-snapshot" / f"calls-{SLUG}.json"
    harness.check("and its thinking is on disk in its own attempt directory",
                  "planning, planning" in captured.read_text(encoding="utf-8"), str(captured))
    retry_text = ctx.model.calls[1][1].content[0]["text"]
    harness.check("the retry was told what the last attempt got wrong", "RESPONSE_CUT_AT_LIMIT" in retry_text,
                  retry_text)


def test_a_model_that_never_answers_blocks_the_item_and_writes_nothing():
    ctx, job, outcome = _run(fakes.scripted(fakes.says("I have written the record.")))
    harness.check("prose is never accepted as a record", outcome.is_accepted is False)
    harness.check("the budget was spent", outcome.attempts == 3, f"attempts={outcome.attempts}")
    harness.check("the decision is exhausted", outcome.decision == "exhausted")
    harness.check("the findings name the cause",
                  {f["code"] for f in outcome.findings} == {"MODEL_NO_STRUCTURED_OUTPUT"}, str(outcome.findings))
    harness.check("no record was written", not record_file_service.build_record_path(ctx.paths, SLUG).exists())


def test_a_budget_already_spent_launches_nothing():
    kind = _register_fixture_kind()
    try:
        model = fakes.scripted(_answer("never asked"))
        ctx, job = _load_run_context(model, kind)
        for number in (1, 2, 3):
            ctx.store.record_attempt("work", SLUG, {"n": number})
        outcome = chain_attempt_loop_runner.run_chain_attempt_loop(ctx, job, slug=SLUG, label=SLUG,
                                                                   max_attempts=3)
    finally:
        _remove_fixture_kind(kind)
    harness.check("a spent budget is reported as exhausted", outcome.decision == "exhausted")
    harness.check("and the model was never called", model.call_count == 0, f"calls={model.call_count}")


def test_a_step_blocked_in_an_earlier_life_is_asked_again_on_the_resume():
    """"Fix the cause, then `--resume`": with the run's total as the budget, an item blocked in one life of the run
    was blocked again at once on the resume, and no model was ever asked."""

    kind = _register_fixture_kind()
    try:
        model = fakes.scripted(_answer("answered on the resume"))
        ctx, job = _load_run_context(model, kind)
        finding = {"code": "RESPONSE_CUT_AT_LIMIT", "detail": "the answer stopped at the output limit", "scope": "target",
                   "fix": ""}
        for number in (1, 2, 3):
            ctx.store.record_attempt("work", SLUG, {"n": number, "validation": {"ok": False, "findings": [finding]}})
        # The resume: a new process opens the store the last life left
        ctx.store = RunStore.load(ctx.store.path)
        outcome = chain_attempt_loop_runner.run_chain_attempt_loop(ctx, job, slug=SLUG, label=SLUG, max_attempts=3)
    finally:
        _remove_fixture_kind(kind)
    harness.check("the item is asked again and accepted", outcome.is_accepted and model.call_count == 1,
                  f"{outcome.decision} calls={model.call_count}")
    harness.check("its attempt is numbered after the earlier life's, so no attempt's logs are written over",
                  outcome.attempts == 4, f"attempts={outcome.attempts}")
    request = ctx.model.calls[0][1].content[0]["text"]
    harness.check("and it opens with the rejection that blocked it", "RESPONSE_CUT_AT_LIMIT" in request, request)


def test_an_attempt_after_a_refusal_with_the_last_answer_on_disk_is_a_repair():
    target = Path(tempfile.mkdtemp()) / "item.json"
    job = JobRetryContext(role="worker", phase="work", job_kind="visualize", snapshot_targets=[],
                          repair_kind="enhance", repair_target=target)
    refused = [{"code": "TEXT_OVERLAP", "detail": "x", "fix": "y"}]
    harness.check("no answer on disk yet: asked whole", not chain_attempt_loop_runner._should_repair(refused, job))
    target.write_text("{}", encoding="utf-8")
    harness.check("a refusal with the last answer on disk: a repair", chain_attempt_loop_runner._should_repair(refused, job))
    harness.check("no refusal: asked whole", not chain_attempt_loop_runner._should_repair([], job))
    whole_only = JobRetryContext(role="worker", phase="work", job_kind="visualize", snapshot_targets=[])
    harness.check("a job with no repair kind is always asked whole",
                  not chain_attempt_loop_runner._should_repair(refused, whole_only))


def test_a_repair_attempt_is_built_with_the_repair_kind():
    ctx, _unused_job = _load_run_context(fakes.scripted(), "visualize")
    job = JobRetryContext(role="worker", phase="work", job_kind="visualize", snapshot_targets=[],
                          repair_kind="enhance", repair_target=Path("unused.json"))
    state = {"attempt": 2, "findings": [{"code": "X"}], "is_repairing": True}
    request = attempt_request_builder.build_attempt_request(ctx, job, state)
    harness.check("the repair attempt's kind is the repair kind", request.job_kind == "enhance", request.job_kind)
    whole = attempt_request_builder.build_attempt_request(ctx, job, {**state, "is_repairing": False})
    harness.check("a whole attempt keeps the job's kind", whole.job_kind == "visualize", whole.job_kind)
