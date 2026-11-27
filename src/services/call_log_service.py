"""The record of every model call: what was sent, everything that came back, and what it cost.

Two files, for two readers. The CALL LOG of an item is one JSON file beside its record, rewritten by
each attempt and copied into that attempt's own directory by the capture node, so a validator can
read how the newest call ended and an operator can read how every earlier one did. The METRICS file
is one line per call for the whole run, appended as the call returns, so a run killed at item forty
still has thirty-nine rows and the closing table is a read of it rather than a sum kept in memory.
"""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

from agent_client import path_sandbox
from models import output_contract
from models.run_paths import RunPaths
from utils import json_store_utils

__all__ = ["build_call_log_path", "write_call_log", "read_call_log", "append_call_metrics", "append_sub_call_metrics",
           "record_unanswered_sub_call", "read_call_metrics", "render_metrics_table", "METRICS_FILE"]

METRICS_FILE = "calls.jsonl"
UNANSWERED_DIR_NAME = "unanswered"                            # in the run's log folder: replies no answer was read from
_COLUMNS = ("call", "model", "prompt tok", "output tok", "first word s", "prefill tok/s", "output tok/s", "seconds",
            "ended")


def _render_rate(tokens: Any,
                 seconds: Any) -> str:
    """Tokens per second, or a dash where the host reported one of the two as nothing."""

    if not isinstance(tokens, (int, float)) or not isinstance(seconds, (int, float)) or seconds <= 0:
        return "-"

    return f"{tokens / seconds:.0f}"


def _render_row(row: dict[str, Any]) -> tuple[str, ...]:
    # a call made inside a step names its kind ("script/- #2 fact-check"), so it never reads as the step's own retry
    kind = f" {row['kind']}" if row.get("kind") else ""
    label = f"{row.get('phase', '?')}/{row.get('slug') or '-'} #{row.get('attempt', '?')}{kind}"
    # the model's name without its host, which every row shares: `glm-4.7-flash` of `lmstudio:zai-org/glm-4.7-flash`
    model_name = str(row.get("model") or "-").split(":", 1)[-1].rsplit("/", 1)[-1]
    first_token_s = row.get("firstTokenS")

    # an output count the program worked out from the streamed words (a reply it ended early) shows as `~1000`
    estimate_mark = "~" if row.get("outputTokensEstimated") else ""

    return (label, model_name, str(row.get("promptTokens") if row.get("promptTokens") is not None else "-"),
            f"{estimate_mark}{row['outputTokens']}" if row.get("outputTokens") is not None else "-",
            f"{first_token_s:.1f}" if isinstance(first_token_s, (int, float)) else "-",
            _render_rate(row.get("promptTokens"), row.get("promptDurationS")),
            _render_rate(row.get("outputTokens"), row.get("outputDurationS")),
            f"{row.get('durationS', 0):.1f}", str(row.get("finishReason") or "-"))


def _compute_total(rows: list[dict[str, Any]],
                   key: str) -> int | float:
    return sum(row[key] for row in rows if isinstance(row.get(key), (int, float)))


def _render_total(rows: list[dict[str, Any]],
                  label: str,
                  model: str) -> tuple[str, ...]:
    """One total line of the call table: tokens, the mean wait for the first word, the speeds, the seconds."""

    # only the calls that report a count AND a time count toward a speed; a call with one missing would lower it
    timed_prompt_rows = [row for row in rows if isinstance(row.get("promptDurationS"), (int, float))]
    timed_output_rows = [row for row in rows if isinstance(row.get("outputDurationS"), (int, float))]
    first_token_list = [row["firstTokenS"] for row in rows if isinstance(row.get("firstTokenS"), (int, float))]
    model_name = model.split(":", 1)[-1].rsplit("/", 1)[-1]
    mean_first_token = f"{sum(first_token_list) / len(first_token_list):.1f}" if first_token_list else "-"

    return (label, model_name, str(_compute_total(rows, "promptTokens")), str(_compute_total(rows, "outputTokens")),
            mean_first_token,
            _render_rate(tokens=_compute_total(rows=timed_prompt_rows, key="promptTokens"),
                         seconds=_compute_total(rows=timed_prompt_rows, key="promptDurationS")),
            _render_rate(tokens=_compute_total(rows=timed_output_rows, key="outputTokens"),
                         seconds=_compute_total(rows=timed_output_rows, key="outputDurationS")),
            f"{_compute_total(rows, 'durationS'):.1f}", "")


def build_call_log_path(paths: RunPaths,
                        name: str) -> Path:
    """Where the newest call for one item, or for one phase-wide job, is logged."""

    # Resolved through the jail, never joined: `name` can be a slug an operator typed after `--item`.

    return path_sandbox.resolve_within(paths.output_root, f"{output_contract.CALLS_DIR_NAME}/{name}.json")


def write_call_log(path: Path,
                   payload: dict[str, Any]) -> None:
    json_store_utils.write_json(path, payload)


def read_call_log(path: Path) -> dict[str, Any]:
    return json_store_utils.read_json(path)


def append_call_metrics(run_dir: Path,
                        row: dict[str, Any]) -> None:
    """One line per call, written the moment the call returns."""

    run_dir.mkdir(parents=True, exist_ok=True)
    with (run_dir / METRICS_FILE).open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(row, ensure_ascii=False) + "\n")


def append_sub_call_metrics(run_dir: Path,
                            where: dict[str, Any],
                            result: Any) -> None:
    """The cost line of a call made inside a step rather than as its attempt (the fact critic after a script, the
    reviewer after a render, the final critic before the join), so the phase's and the run's totals count it.
    `where` holds the `phase`, `slug`, `attempt` and `kind` the line is counted under."""

    append_call_metrics(run_dir, {
        **where, "startedAtS": round(time.time() - result.duration_s, 3), **result.as_speed_dict(),
        "durationS": round(result.duration_s, 1), "finishReason": result.finish_reason})


def record_unanswered_sub_call(run_dir: Path,
                               where: dict[str, Any],
                               result: Any) -> str:
    """Keep everything a call made inside a step returned when no answer could be read from it, and give me the reason
    to print: how it ended, why nothing was read, and where its reply is kept."""

    name = f"{where['phase']}-{where.get('slug') or 'run'}-{where['kind']}-{where['attempt']}.json"
    path = run_dir / UNANSWERED_DIR_NAME / name
    write_call_log(path, result.as_call_log())
    why_unread = result.parsing_error or result.detail or "the reply held no text"

    return f"{result.finish_reason or result.outcome}: {why_unread[:160]}; reply kept in {UNANSWERED_DIR_NAME}/{name}"


def read_call_metrics(run_dir: Path) -> list[dict[str, Any]]:
    """Every complete line. A line a kill cut in half is dropped, never a reason to lose the rest."""

    path = run_dir / METRICS_FILE
    if not path.is_file():
        return []
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError:
            continue

    return rows


def render_metrics_table(rows: list[dict[str, Any]]) -> str:
    """The closing table: one row per call and a total, so prompt growth is a number on the screen."""

    if not rows:
        return "no model call was made"
    body = [_render_row(row) for row in rows]
    # one total per model when the roles used several, so two models' speeds stand side by side, then the run's
    model_list = list(dict.fromkeys(str(row.get("model") or "-") for row in rows))
    if len(model_list) > 1:
        for model in model_list:
            model_rows = [row for row in rows if str(row.get("model") or "-") == model]
            body.append(_render_total(rows=model_rows, label="total", model=model))
    body.append(_render_total(rows=rows, label="total", model="all" if len(model_list) > 1 else model_list[0]))
    widths = [max(len(_COLUMNS[index]), *(len(line[index]) for line in body)) for index in range(len(_COLUMNS))]
    lines = ["  ".join(title.ljust(widths[index]) for index, title in enumerate(_COLUMNS))]
    lines.extend("  ".join(cell.ljust(widths[index]) for index, cell in enumerate(line)) for line in body)

    return "\n".join(lines)
