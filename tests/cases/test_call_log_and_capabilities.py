"""The run's cost table, and the check that a role's model can do what the role needs."""

import tempfile
from pathlib import Path

from support import harness

import config
from models.chain_call_result import ChainCallResult
from models.pipeline_errors import MissingModelCapability
from services import call_log_service
from services import model_capability_service

ROWS = [
    {"phase": "work", "slug": "item-000", "attempt": 1, "promptTokens": 1200, "outputTokens": 300,
     "promptDurationS": 2.0, "outputDurationS": 6.0, "durationS": 8.4, "finishReason": "stop"},
    {"phase": "work", "slug": "item-001", "attempt": 1, "promptTokens": 1800, "outputTokens": 320,
     "promptDurationS": 3.0, "outputDurationS": 6.4, "durationS": 9.9, "finishReason": "length"},
]


def test_metrics_rows_survive_a_line_a_kill_cut_in_half():
    run_dir = Path(tempfile.mkdtemp())
    for row in ROWS:
        call_log_service.append_call_metrics(run_dir, row)
    with (run_dir / call_log_service.METRICS_FILE).open("a", encoding="utf-8") as handle:
        handle.write('{"phase": "work", "slug": "item-0')
    harness.check("every complete row reads back and the torn one is dropped",
                  call_log_service.read_call_metrics(run_dir) == ROWS)


def test_the_table_shows_prompt_growth_as_numbers():
    table = call_log_service.render_metrics_table(ROWS)
    harness.check("each call has its own row", "work/item-000 #1" in table and "work/item-001 #1" in table, table)
    harness.check("prompt tokens are shown per call", "1200" in table and "1800" in table, table)
    harness.check("prefill speed is tokens over seconds", "600" in table, table)
    harness.check("how a reply ended is shown", "length" in table, table)
    harness.check("and the run is totalled", "3000" in table and "620" in table, table)


def test_the_table_names_each_calls_model_and_totals_each_model_defect():
    # Defect: a run whose roles used two models (GLM writing, Qwen judging pictures) showed no model per call, so the
    # two models' speeds could not be told apart. Fix: each call row names its model, and each model gets a total.
    rows = [{**ROWS[0], "model": "lmstudio:zai-org/glm-4.7-flash", "firstTokenS": 2.0},
            {**ROWS[1], "model": "lmstudio:qwen3.6-35b-a3b-mtp", "firstTokenS": 3.0}]
    table = call_log_service.render_metrics_table(rows)
    lines = table.splitlines()
    harness.check("the header has a model column", "model" in lines[0], table)
    harness.check("each call row names its model without the host",
                  "glm-4.7-flash" in lines[1] and "qwen3.6-35b-a3b-mtp" in lines[2], table)
    harness.check("each model has its own total, then the run's", len(lines) == 6 and "all" in lines[5], table)
    harness.check("a model's total gives its output speed (300 tokens in 6 s)", "50" in lines[3], table)


def test_a_host_that_reported_nothing_is_a_dash_not_a_zero():
    table = call_log_service.render_metrics_table([{"phase": "work", "slug": "x", "attempt": 1, "durationS": 1.0}])
    harness.check("a missing count renders as a dash", " - " in f" {table} ", table)


def test_a_casting_call_that_gave_no_answer_says_why_and_keeps_its_reply_defect():
    # Defect: a casting call ended "stop" and the console said only "no answer (stop)"; why nothing was read was dropped.
    # Fix: the reason names how the call ended and why nothing was read, and the whole reply is kept in the run's logs.
    run_dir = Path(tempfile.mkdtemp())
    result = ChainCallResult(outcome="completed", finish_reason="stop", parsed=None, text="The looks are fine.",
                             parsing_error="no JSON object in the reply")
    where = {"phase": "direct", "slug": None, "attempt": 1, "kind": "casting"}
    reason = call_log_service.record_unanswered_sub_call(run_dir=run_dir, where=where, result=result)
    kept_path = run_dir / call_log_service.UNANSWERED_DIR_NAME / "direct-run-casting-1.json"
    harness.check("the reason says how the call ended", reason.startswith("stop: "), reason)
    harness.check("and why nothing was read", "no JSON object in the reply" in reason, reason)
    harness.check("and where the reply is kept", "unanswered/direct-run-casting-1.json" in reason, reason)
    harness.check("the reply's own words are kept", call_log_service.read_call_log(kept_path)["text"]
                  == "The looks are fine.", str(kept_path))


def test_no_calls_says_so():
    harness.check("an empty run is named", call_log_service.render_metrics_table([]) == "no model call was made")


def test_the_missing_capabilities_are_the_ones_the_host_does_not_list():
    harness.check("a model with everything lacks nothing",
                  model_capability_service.list_missing_capabilities(("vision", "tools"),
                                                                    ["completion", "vision", "tools"]) == [])
    harness.check("a vision model with no tool calling lacks tools",
                  model_capability_service.list_missing_capabilities(("vision", "tools"),
                                                                    ["completion", "vision"]) == ["tools"])


def _read_vision_only(base_url: str,
                      model: str) -> list[str]:
    return ["completion", "vision"]


def _read_vision_and_tools(base_url: str,
                           model: str) -> list[str]:
    return ["completion", "vision", "tools"]


def test_a_role_whose_model_lacks_a_capability_is_refused_by_name():
    role = config.ROLES[0]
    previous_reader = model_capability_service.CAPABILITY_READERS.get("lmstudio")
    previous_required = dict(model_capability_service.REQUIRED_CAPABILITIES)
    previous_models = dict(config.settings.models)
    config.settings.models[role] = config.ModelSettings(spec="lmstudio:fixture-vision:1b")
    model_capability_service.REQUIRED_CAPABILITIES[role] = ("vision", "tools")
    try:
        model_capability_service.set_capability_reader("lmstudio", _read_vision_only)
        try:
            model_capability_service.check_role_capabilities()
        except MissingModelCapability as exc:
            harness.check("the refusal names the role", role in str(exc), str(exc))
            harness.check("the model", "fixture-vision:1b" in str(exc), str(exc))
            harness.check("and what it lacks", "lacks tools" in str(exc), str(exc))
        else:
            harness.check("a model lacking a capability is refused", False)

        # The other side: the same role on a model that lists both is reported, not refused.
        model_capability_service.set_capability_reader("lmstudio", _read_vision_and_tools)
        lines = model_capability_service.check_role_capabilities()
        harness.check("a capable model is reported in a line of its own",
                      any(line.startswith(f"{role}:") and "has vision, tools" in line for line in lines), str(lines))
    finally:
        if previous_reader is None:
            model_capability_service.CAPABILITY_READERS.pop("lmstudio", None)
        else:
            model_capability_service.set_capability_reader("lmstudio", previous_reader)
        model_capability_service.REQUIRED_CAPABILITIES.clear()
        model_capability_service.REQUIRED_CAPABILITIES.update(previous_required)
        config.settings.models.clear()
        config.settings.models.update(previous_models)


def test_the_shipped_table_declares_only_roles_the_playbook_has():
    unknown = set(model_capability_service.REQUIRED_CAPABILITIES) - set(config.ROLES)
    harness.check("every role held to a capability is a role of this playbook", not unknown, str(unknown))
