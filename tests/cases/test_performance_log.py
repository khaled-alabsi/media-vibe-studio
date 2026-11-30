"""How long every unit of work took and what it cost: one line per finished unit in `performance.jsonl`.

One line per item as it ends, one per phase when it ends, one `session` line when a command starts and one
`run` line when it ends or is stopped. On the console an item names itself when its call starts and prints its
outcome under it when it ends. Model calls keep their own line in `calls.jsonl`; a unit's line sums the calls it
made, retries included, READ from that file.
"""

import ast
import json
import logging
import tempfile
from pathlib import Path

from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel

from support import fakes
from support import fixtures as fx
from support import harness

import config as app_config
from agent_client.attempt_budget import AttemptBudget
from config import ModelSettings
from cli import run_command
from graph import graph_state
from graph.nodes import enumerate_items_node
from graph.nodes import finalize_run_node
from graph.nodes import work_one_node
from graph.nodes.chain_attempt_loop import chain_attempt_loop_runner
from models import output_contract
from models.job_retry_context import JobRetryContext
from models.run_context import RunContext
from models.run_identity import RunIdentity
from models.run_input_request import RunInputRequest
from models.timing_handles import TimingHandles
from services import call_log_service
from services import chain_dispatch_service
from services import performance_log_service
from services import phase_file_service
from services import post_call_service
from services import record_file_service
from services import run_input_service
from services import validation_service
from services.ignore_list_service import IgnoreList
from services.run_store_service import RunStore
from validators import chain_response_validator

ENUMERATE, WORK, FINALIZE = (output_contract.PHASE_NUMBERS[name] for name in ("enumerate", "work", "finalize"))
PROMPT_TOKENS, OUTPUT_TOKENS, PROMPT_S, OUTPUT_S = 1000, 500, 2.0, 25.0
FIXTURE_WINDOW_TOKENS = 32768                               # the fixture role's own window, apart from the shared setting


class FixtureRecord(BaseModel):
    """The structure the scripted model is asked for, in place of the stub record a fresh tree ships."""

    title: str


class _Lines(logging.Handler):
    """Every line the run printed, as the operator reads it."""

    def __init__(self) -> None:
        super().__init__()
        self.lines: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.lines.append(record.getMessage())


def _build_fixture_messages(request) -> list:
    return [SystemMessage(content="fixture system text"), HumanMessage(content=f"attempt {request.attempt}")]


def _write_fixture_record(request, parsed: dict) -> Path:
    return record_file_service.write_record(request.paths, str(request.inputs["slug"]), parsed)


def _validate_fixture(ctx, request, snapshot):
    slug = str(request.inputs["slug"])
    report = chain_response_validator.validate_chain_response(
        call_log_service.build_call_log_path(request.paths, slug), slug)
    if report.ok and not record_file_service.build_record_path(request.paths, slug).is_file():
        report.add("RECORD_MISSING", "the record was not written", fix="write it")

    return report


def _swap_work_kind() -> dict:
    """The shipped scene rows, replaced by a fixture that can pass with no render behind it, and the scene role pinned
    to the method these tool-call fixtures answer through. Handed back so the test restores them."""

    tables = (chain_dispatch_service.MESSAGE_BUILDERS, chain_dispatch_service.SCHEMAS,
              chain_dispatch_service.RECORD_WRITERS, validation_service.VALIDATORS, post_call_service.POST_CALL_STEPS)
    saved = {id(table): table.get(work_one_node.WORK_KIND) for table in tables}
    rows = (_build_fixture_messages, FixtureRecord, _write_fixture_record, _validate_fixture, None)
    for table, row in zip(tables, rows):
        table[work_one_node.WORK_KIND] = row
    saved_role = app_config.settings.models.get(work_one_node.WORK_ROLE)
    app_config.settings.models[work_one_node.WORK_ROLE] = ModelSettings(spec="lmstudio:fixture",
                                                                        num_ctx=FIXTURE_WINDOW_TOKENS,
                                                                        structured_method="function_calling")

    return {"tables": tables, "saved": saved, "role": saved_role}


def _restore_work_kind(swapped: dict) -> None:
    for table in swapped["tables"]:
        table[work_one_node.WORK_KIND] = swapped["saved"][id(table)]
    if swapped["role"] is None:
        app_config.settings.models.pop(work_one_node.WORK_ROLE, None)
    else:
        app_config.settings.models[work_one_node.WORK_ROLE] = swapped["role"]


def _load_run_context(model=None,
                      count: int = 0) -> tuple[RunContext, _Lines]:
    tmp = Path(tempfile.mkdtemp())
    paths = fx.make_paths(tmp)
    run_dir = tmp / "run"
    run_dir.mkdir(parents=True, exist_ok=True)
    store = RunStore.create(run_dir / "run.json",
                            RunIdentity(run_id="t", repository=str(paths.repository), module=paths.module,
                                        output_root=str(paths.output_root)),
                            budgets={"maxAttempts": 2}, models=[])
    logger = logging.getLogger(f"performance-test-{tmp.name}")
    logger.setLevel(logging.INFO)
    lines = _Lines()
    logger.addHandler(lines)
    ctx = RunContext(repository=paths.repository, module=paths.module, paths=paths, store=store, run_dir=run_dir,
                     log=logger, budget=AttemptBudget(10, 30, 40, 60), ignore=IgnoreList(), model=model)
    if count:
        slugs = [f"item-{index:03d}" for index in range(count)]
        store.seed_items([{"slug": slug, "index": index, "status": "pending"} for index, slug in enumerate(slugs)])
        # what the scene node reads besides the item: the run's output kind, the outline's title, each scene's
        # narration timing and the director's plan for it
        run_input_service.write_run_input(paths.output_root, RunInputRequest(
            topic="fixture video", document=None, duration_s=90.0, language="en",
            output_file=paths.output_root / "video.mp4"))
        phase_file_service.write_phase_file(paths, ENUMERATE, {"schemaVersion": 1, "title": "fixture video",
                                                               "items": [{"slug": slug} for slug in slugs]})
        # the scene step reads the script's characters, who talk on screen in their own place
        phase_file_service.write_phase_file(paths, output_contract.PHASE_NUMBERS["script"],
                                            {"schemaVersion": 1, "characters": [], "scenes": []})
        phase_file_service.write_phase_file(paths, output_contract.PHASE_NUMBERS["narrate"],
                                            {"scenes": [{"slug": slug, "duration": 1.0, "animations": []} for slug in slugs]})
        phase_file_service.write_phase_file(paths, output_contract.PHASE_NUMBERS["direct"],
                                            {"schemaVersion": 1, "cast": [],
                                             "scenes": [{"id": slug, "template": "bullets", "shots": []}
                                                        for slug in slugs]})

    return ctx, lines


def _answer(title: str):
    """A reply as Ollama reports it: the tool call, how it ended, its tokens and where the time went."""

    message = fakes.tool_call("FixtureRecord", title=title)
    message.response_metadata.update({"done_reason": "stop", "prompt_eval_count": PROMPT_TOKENS,
                                      "eval_count": OUTPUT_TOKENS, "prompt_eval_duration": int(PROMPT_S * 1e9),
                                      "eval_duration": int(OUTPUT_S * 1e9)})

    return message


def _run_work(ctx: RunContext,
              queue: list[str]) -> dict:
    """Drive the item loop to the end of the queue, as the graph's loop-back edge would."""

    swapped = _swap_work_kind()
    state = {**graph_state.new_run_state(WORK, WORK), "queue": queue}
    try:
        while state.get("cursor", 0) < len(queue):
            state.update(work_one_node.work_node(state, {"configurable": {"ctx": ctx}}))
    finally:
        _restore_work_kind(swapped)

    return state


def _read_rows(ctx: RunContext,
               level: str) -> list[dict]:
    path = ctx.run_dir / performance_log_service.PERFORMANCE_FILE
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()] if path.is_file() else []

    return [row for row in rows if row.get("level") == level]


def test_each_item_logs_one_line_with_its_time_calls_and_tokens():
    ctx, lines = _load_run_context(fakes.scripted(_answer("first"), _answer("second")), count=2)
    _run_work(ctx, ["item-000", "item-001"])
    rows = _read_rows(ctx, "item")
    harness.check("one item line per item, in order", [row.get("slug") for row in rows] == ["item-000", "item-001"],
                  str(rows))
    first = rows[0] if rows else {}
    harness.check("the item line carries the phase, the attempts and the outcome",
                  (first.get("phase"), first.get("attempts"), first.get("status")) == ("work", 1, "written"), str(first))
    harness.check("and the call it made, with its tokens and output speed",
                  (first.get("calls"), first.get("promptTokens"), first.get("outputTokens"), first.get("outputTokPerS"))
                  == (1, PROMPT_TOKENS, OUTPUT_TOKENS, OUTPUT_TOKENS / OUTPUT_S), str(first))
    harness.check("and when it started and how long it took",
                  isinstance(first.get("durationS"), (int, float)) and first["durationS"] >= 0
                  and str(first.get("startedAt", "")).count(":") == 2, str(first))
    start = lines.lines.index("working on item-000 (1 of 2) …") if "working on item-000 (1 of 2) …" in lines.lines else -1
    end = lines.lines[start + 1] if 0 <= start < len(lines.lines) - 1 else ""
    harness.check("the console says what it is doing, the item and where it stands, the moment its call starts",
                  start >= 0,
                  "\n".join(lines.lines))
    harness.check("and says how long, the tokens and the outcome under it when it ends",
                  end.startswith("  ") and f"{PROMPT_TOKENS:,} in / {OUTPUT_TOKENS:,} out" in end
                  and end.endswith("accepted"), "\n".join(lines.lines))
    harness.check("the item is named once: nothing else announces it",
                  sum("item-000" in line for line in lines.lines) == 1, "\n".join(lines.lines))


def test_the_outcome_line_gives_the_context_used_against_the_window():
    ctx, lines = _load_run_context(fakes.scripted(_answer("first")), count=1)
    ctx.role_windows[work_one_node.WORK_ROLE] = 10_000
    _run_work(ctx, ["item-000"])
    percent = (PROMPT_TOKENS + OUTPUT_TOKENS) * 100 // 10_000
    harness.check("the call's tokens as a share of the window, naming the window",
                  any(f"context {percent}% of 10,000" in line for line in lines.lines), "\n".join(lines.lines))
    harness.check("and no separate context line for the call", not any(line.startswith("  context:")
                                                                       for line in lines.lines),
                  "\n".join(lines.lines))


def test_with_no_loaded_window_known_a_call_is_measured_against_its_configured_num_ctx():
    ctx, lines = _load_run_context(fakes.scripted(_answer("first")), count=1)
    _run_work(ctx, ["item-000"])
    # the fixture's own window: read from the settings after the run, it was the default's, put back by then
    window = FIXTURE_WINDOW_TOKENS
    metrics = call_log_service.read_call_metrics(ctx.run_dir)
    harness.check("the call's metrics carry the window it was measured against",
                  [row.get("windowTokens") for row in metrics] == [window], str(metrics))
    percent = (PROMPT_TOKENS + OUTPUT_TOKENS) * 100 // window
    harness.check("and the outcome line gives the share of it, naming it",
                  any(f"context {percent}% of {window:,}" in line for line in lines.lines), "\n".join(lines.lines))


def test_a_retry_counts_every_call_the_item_made():
    ctx, _ = _load_run_context(fakes.scripted(fakes.says("no tool call"), _answer("second time")), count=1)
    _run_work(ctx, ["item-000"])
    rows = _read_rows(ctx, "item")
    harness.check("one item line, with both attempts and the one call that reported its tokens",
                  len(rows) == 1 and (rows[0].get("attempts"), rows[0].get("status")) == (2, "written")
                  and rows[0].get("calls") == len(call_log_service.read_call_metrics(ctx.run_dir)), str(rows))


def test_the_end_of_the_queue_logs_the_phase_line():
    ctx, lines = _load_run_context(fakes.scripted(_answer("first"), _answer("second")), count=2)
    _run_work(ctx, ["item-000", "item-001"])
    phases = _read_rows(ctx, "phase")
    phase = phases[0] if phases else {}
    harness.check("one phase line for the item phase, written when its queue ran out",
                  len(phases) == 1 and (phase.get("phase"), phase.get("status")) == ("work", "complete"), str(phases))
    harness.check("it counts each item once and every call",
                  (phase.get("items"), phase.get("calls"), phase.get("outputTokens")) == (2, 2, 2 * OUTPUT_TOKENS),
                  str(phase))
    harness.check("with its seconds per item", phase.get("secondsPerItem") == round(phase.get("durationS", -1) / 2, 1),
                  str(phase))
    harness.check("the console says the phase's time", any(f"phase {WORK} time" in line for line in lines.lines),
                  "\n".join(lines.lines))


def test_a_plain_code_phase_logs_its_line_whether_it_completes_or_fails():
    ctx, _ = _load_run_context()
    phase_file_service.write_phase_file(ctx.paths, WORK, {"schemaVersion": 1, "records": []})
    finalize_run_node.finalize_node(graph_state.new_run_state(FINALIZE, FINALIZE), {"configurable": {"ctx": ctx}})
    phases = _read_rows(ctx, "phase")
    harness.check("the last phase writes one phase line with no call",
                  [(row.get("phase"), row.get("calls")) for row in phases] == [("finalize", 0)]
                  and isinstance(phases[0].get("durationS"), (int, float)), str(phases))
    failing, _ = _load_run_context()
    finalize_run_node.finalize_node(graph_state.new_run_state(FINALIZE, FINALIZE), {"configurable": {"ctx": failing}})
    harness.check("a phase that fails writes its line too", [(row.get("phase"), row.get("status"))
                                                             for row in _read_rows(failing, "phase")]
                  == [("finalize", "failed")], str(_read_rows(failing, "phase")))
    enumerating, _ = _load_run_context()
    enumerate_items_node.enumerate_node(graph_state.new_run_state(ENUMERATE, ENUMERATE),
                                        {"configurable": {"ctx": enumerating}})
    harness.check("phase 1, plain code, writes its line", [row.get("phase") for row in _read_rows(enumerating, "phase")]
                  == ["enumerate"], str(_read_rows(enumerating, "phase")))


def test_a_single_call_phase_counts_the_call_its_attempt_loop_made_defect():
    # Defect: phases 1 and 2 printed "no model call" though each had made one: the call row carried no start time,
    # and a phase with no unit lines finds its calls by it. Fix: the call node writes `startedAtS` on every row.
    ctx, _ = _load_run_context(fakes.scripted(_answer("one")))
    swapped = _swap_work_kind()
    try:
        handles = performance_log_service.start_unit(ctx, "enumerate", None)
        job = JobRetryContext(role=work_one_node.WORK_ROLE, phase="enumerate", job_kind=work_one_node.WORK_KIND,
                              snapshot_targets=[], inputs={"slug": "item-000"})
        chain_attempt_loop_runner.run_chain_attempt_loop(ctx, job, slug=None, label="outline", max_attempts=1)
        row = performance_log_service.record_phase(ctx, "enumerate", "complete", handles)
    finally:
        _restore_work_kind(swapped)
    harness.check("the phase line counts its one call", row.get("calls") == 1, str(row))


def test_a_phase_with_no_unit_lines_counts_the_calls_it_made_since_it_started():
    ctx, lines = _load_run_context()
    handles = performance_log_service.start_unit(ctx, "finalize", None)
    for started_at_s in (handles.started_at_s - 60, handles.started_at_s + 1):
        call_log_service.append_call_metrics(ctx.run_dir, {
            "phase": "finalize", "slug": "closing-summary", "attempt": 1, "startedAtS": started_at_s,
            "promptTokens": PROMPT_TOKENS, "outputTokens": OUTPUT_TOKENS, "durationS": PROMPT_S + OUTPUT_S,
            "finishReason": "stop"})
    performance_log_service.record_phase(ctx, "finalize", "complete", handles)
    phase = (_read_rows(ctx, "phase") or [{}])[0]
    harness.check("the phase line counts the call made after its start, and not the one before it",
                  (phase.get("units"), phase.get("calls"), phase.get("promptTokens"), phase.get("outputTokens"))
                  == (0, 1, PROMPT_TOKENS, OUTPUT_TOKENS), str(phase))
    harness.check("and the console says the call, never \"no model call\"",
                  any(f"phase {FINALIZE} time" in line and "1 call," in line for line in lines.lines)
                  and not any("no model call" in line for line in lines.lines), "\n".join(lines.lines))


def test_the_run_ends_with_a_run_line_summing_its_phases_and_a_table():
    ctx, lines = _load_run_context()
    phase_file_service.write_phase_file(ctx.paths, WORK, {"schemaVersion": 1, "records": []})
    handles = performance_log_service.open_session(ctx, FINALIZE, FINALIZE)
    harness.check("a session is timed from handles that name no unit", isinstance(handles, TimingHandles)
                  and (handles.phase, handles.slug) == ("run", None), str(handles))
    finalize_run_node.finalize_node(graph_state.new_run_state(FINALIZE, FINALIZE), {"configurable": {"ctx": ctx}})
    performance_log_service.record_run(ctx, handles, "complete")
    runs = _read_rows(ctx, "run")
    harness.check("one run line, naming the phases this session ran",
                  len(runs) == 1 and runs[0].get("phases") == ["finalize"], str(runs))
    harness.check("the console ends with a table of the phases and the run",
                  any("finalize" in line and "run" in line for line in lines.lines), "\n".join(lines.lines))


def test_the_run_command_opens_a_session_and_records_the_run_on_every_way_out():
    tree = ast.parse(Path(run_command.__file__).read_text(encoding="utf-8"))
    calls = {node.func.attr for node in ast.walk(tree) if isinstance(node, ast.Call)
             and isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name)
             and node.func.value.id == "performance_log_service"}
    harness.check("cmd_run opens a performance session and records the run", {"open_session", "record_run"} <= calls,
                  str(calls))
    records = [node for node in ast.walk(tree) if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
               and node.func.attr == "record_run"]
    harness.check("the run is recorded when it ends AND when an operator stops it", len(records) >= 2,
                  str(len(records)))


def test_a_stopped_run_closes_its_unfinished_phase_before_the_run_line():
    ctx, _ = _load_run_context(fakes.scripted(_answer("first")), count=2)
    handles = performance_log_service.open_session(ctx, WORK, FINALIZE)
    swapped = _swap_work_kind()
    try:
        state = {**graph_state.new_run_state(WORK, FINALIZE), "queue": ["item-000", "item-001"]}
        work_one_node.work_node(state, {"configurable": {"ctx": ctx}})
    finally:
        _restore_work_kind(swapped)
    performance_log_service.record_run(ctx, handles, "interrupted")
    phases = _read_rows(ctx, "phase")
    run = (_read_rows(ctx, "run") or [{}])[0]
    harness.check("the phase the stop cut short gets its line, marked interrupted",
                  [(row.get("phase"), row.get("status"), row.get("items")) for row in phases]
                  == [("work", "interrupted", 1)], str(phases))
    harness.check("and the run line counts its item and its call instead of reporting nothing",
                  (run.get("items"), run.get("calls")) == (1, 1), str(run))


def test_a_call_made_inside_a_step_names_its_kind_in_the_call_table_defect():
    # Defect: the fact critic's line read "script/- #2", exactly like the scriptwriter's second attempt.
    label = call_log_service._render_row({"phase": "script", "slug": None, "attempt": 2, "kind": "fact-check"})[0]
    harness.check("the critic's line names its kind", label == "script/- #2 fact-check", label)


def test_calls_whose_host_reports_no_tokens_say_so_instead_of_zero_defect():
    # Defect: a harness run printed "3 calls, 0 prompt + 0 output tokens", which reads as free calls.
    unknown = performance_log_service._render_cost({"calls": 3, "promptTokens": 0, "outputTokens": 0})
    harness.check("no count from the host", unknown == "3 calls, tokens not reported by the host", unknown)
    known = performance_log_service._render_cost({"calls": 1, "promptTokens": 1200, "outputTokens": 300})
    harness.check("a count is still printed", known == "1 call, 1,200 prompt + 300 output tokens", known)
