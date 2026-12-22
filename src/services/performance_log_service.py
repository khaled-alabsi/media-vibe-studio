"""How long every unit of work took and what it cost: one line each in `performance.jsonl`, written the moment the
unit ends. On the console an item names itself when its call starts and prints its outcome under it when it ends.

The file sits in the run's directory beside `calls.jsonl`, which keeps one line per model call. This one keeps one
line per UNIT the run is made of:

  session  a command started: which phases it was asked for. Every later line names its session, so the lines of
           a resumed run are told apart.
  item     one item of the item phase, retries included
  phase    one phase, when it ends in this session
  run      the whole session, when the run ends or is stopped

A unit's calls, tokens and model time are READ from `calls.jsonl`: its phase, its slug, the attempts it made. A
phase's figures are read from its unit lines of the same session (a phase with none, from its own calls since it started), and the run's from its phase
lines. Nothing is
summed in memory, so a run killed at item forty keeps thirty-nine lines, and the closing table is a read of the file.
"""

from __future__ import annotations

import json
import time
from datetime import datetime
from pathlib import Path
from typing import Any

from models import output_contract
from models.timing_handles import TimingHandles
from run_state.run_context import RunContext
from services import call_log_service

__all__ = ["PERFORMANCE_FILE", "UNIT_LEVELS", "read_rows", "open_session", "start_unit", "record_unit",
           "record_phase", "record_run", "render_performance_table"]

PERFORMANCE_FILE = "performance.jsonl"
# The levels a phase line sums. A profile that batches items or writes a phase in parts adds its level here.
UNIT_LEVELS = ("item",)
_SUMMED = ("calls", "promptTokens", "outputTokens", "callS", "promptS", "outputS", "cutAtLimit")
_COLUMNS = ("phase", "status", "seconds", "items", "s an item", "calls", "prompt tok", "output tok", "output tok/s")


def _append_row(run_dir: Path,
                row: dict[str, Any]) -> None:
    run_dir.mkdir(parents=True, exist_ok=True)
    path = run_dir / PERFORMANCE_FILE
    starts_new_line = not path.is_file() or path.stat().st_size == 0 or path.read_bytes().endswith(b"\n")
    with path.open("a", encoding="utf-8") as handle:
        if not starts_new_line:
            handle.write("\n")          # a killed run left a half line: the new row starts on its own line
        handle.write(json.dumps(row, ensure_ascii=False) + "\n")


def _read_session(rows: list[dict[str, Any]]) -> str:
    """The session the newest `session` line opened. Empty when no command opened one, as in a node's own test."""

    sessions = [row["session"] for row in rows if row.get("level") == "session"]

    return sessions[-1] if sessions else ""


def _compute_rate(tokens: float,
                  seconds: float) -> float | None:
    return round(tokens / seconds, 1) if seconds else None


def _compute_sums(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """The summed cost of these lines, and the output speed that follows from it."""

    sums = {key: round(sum(row.get(key) or 0 for row in rows), 1) for key in _SUMMED}
    for key in ("calls", "promptTokens", "outputTokens", "cutAtLimit"):
        sums[key] = int(sums[key])
    sums["outputTokPerS"] = _compute_rate(sums["outputTokens"], sums["outputS"])

    return sums


def _list_unit_calls(ctx: RunContext,
                     handles: TimingHandles) -> list[dict[str, Any]]:
    """The calls this unit made, retries included, as `calls.jsonl` recorded them."""

    return [row for row in call_log_service.read_call_metrics(ctx.run_dir)
            if row.get("phase") == handles.phase and row.get("slug") == handles.slug
            and int(row.get("attempt") or 0) >= handles.first_attempt]


def _list_calls_since(ctx: RunContext,
                      phase: str,
                      started_at_s: float) -> list[dict[str, Any]]:
    """The calls of `phase` that started at or after `started_at_s` (epoch seconds), for a phase that made calls in
    no unit of its own."""

    return [row for row in call_log_service.read_call_metrics(ctx.run_dir)
            if row.get("phase") == phase and (row.get("startedAtS") or 0) >= started_at_s]


def _compute_call_sums(calls: list[dict[str, Any]]) -> dict[str, Any]:
    """The summed cost of these `calls.jsonl` lines."""

    rows = [{"calls": 1, "promptTokens": row.get("promptTokens"), "outputTokens": row.get("outputTokens"),
             "callS": row.get("durationS"), "promptS": row.get("promptDurationS"), "outputS": row.get("outputDurationS"),
             "cutAtLimit": int(row.get("finishReason") == "length")} for row in calls]
    # The LAST call's size, not the sum: it is what filled the window, and the window it was measured against.
    last = calls[-1] if calls else {}

    return {**_compute_sums(rows), "lastPromptTokens": last.get("promptTokens"),
            "lastOutputTokens": last.get("outputTokens"), "windowTokens": last.get("windowTokens")}


def _read_elapsed_s(handles: TimingHandles) -> float:
    return round(time.monotonic() - handles.started_s, 1)


def _compute_per_item(duration_s: float,
                      item_count: int) -> float | None:
    return round(duration_s / item_count, 1) if item_count else None


def _render_cost(row: dict[str, Any]) -> str:
    """The calls, tokens and output speed of one line, in the words the console uses."""

    if not row.get("calls"):
        return "no model call"
    speed = f", {row['outputTokPerS']:.1f} output tokens a second" if row.get("outputTokPerS") is not None else ""
    cut = f", {row['cutAtLimit']} cut at the output limit" if row.get("cutAtLimit") else ""
    calls = f"{row['calls']} call{'s' if row['calls'] > 1 else ''}"
    # a harness answers with no token count: "0 prompt + 0 output tokens" read as free calls, never as unknown
    if not row.get("promptTokens") and not row.get("outputTokens"):
        return f"{calls}, tokens not reported by the host{cut}"

    return f"{calls}, {row['promptTokens']:,} prompt + {row['outputTokens']:,} output tokens{speed}{cut}"


def _render_items(row: dict[str, Any]) -> str:
    items = row.get("items") or 0
    if not items:
        return f"{row['durationS']:.1f} s"
    # A label a person reads is a sentence: "an" is no word for "per", let alone for "on average" (the owner).
    per_item = f" (one item takes {row['secondsPerItem']:.1f} s on average)" if items > 1 else ""

    return f"{row['durationS']:.1f} s for {items} item{'s' if items > 1 else ''}{per_item}"


def _render_clock(seconds: float) -> str:
    """`4:39`, or `1:02:03` past an hour: how a person reads a duration."""

    whole = int(round(seconds))
    hours, minutes, rest = whole // 3600, whole // 60 % 60, whole % 60

    return f"{hours}:{minutes:02d}:{rest:02d}" if hours else f"{minutes}:{rest:02d}"


def _render_unit_name(ctx: RunContext,
                      slug: str) -> str:
    """`working on item-004 (4 of 12)`: what the unit is doing, as a verb, then the item's slug and where it stands in
    the whole item set, in the order the items were enumerated. A unit that is not an item is named by its slug alone."""

    order = list(ctx.store.list_items())
    if slug not in order:
        return slug

    return f"working on {slug} ({order.index(slug) + 1} of {len(order)})"


def _render_status(row: dict[str, Any]) -> str:
    """`accepted` for a unit whose record passed, and a cut at the output limit named first."""

    status = "accepted" if row["status"] == "written" else str(row["status"])

    return f"cut at output limit · {status}" if row.get("cutAtLimit") else status


def _render_unit_outcome(row: dict[str, Any]) -> str:
    """What a unit prints when it ends, under its name: how long it took, its tokens, how full the window was, how it
    ended."""

    parts = [_render_clock(row["durationS"])]
    # a host that reports no tokens (a harness) gets no token part: "0 in / 0 out" read as free calls
    if row.get("calls") and (row.get("promptTokens") or row.get("outputTokens")):
        parts.append(f"{row['promptTokens']:,} in / {row['outputTokens']:,} out")
    if row.get("windowTokens") and row.get("lastPromptTokens") is not None:
        used = (row["lastPromptTokens"] or 0) + (row.get("lastOutputTokens") or 0)
        parts.append(f"context {int(used * 100 / row['windowTokens'])}% of {row['windowTokens']:,}")
    parts.append(_render_status(row))

    return " · ".join(parts)


def read_rows(run_dir: Path) -> list[dict[str, Any]]:
    """Every complete line. A line a kill cut in half is dropped, never a reason to lose the rest."""

    path = run_dir / PERFORMANCE_FILE
    if not path.is_file():
        return []
    rows = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError:
            continue

    return rows


def start_unit(ctx: RunContext,
               phase: str,
               slug: str | None) -> TimingHandles:
    """The start of an item or a phase: now, and the first attempt its calls will carry. An item says what it starts,
    so a long call never leaves the console silent; a phase or a session says nothing."""

    now = datetime.now()
    if slug:
        ctx.log.info(f"{_render_unit_name(ctx, slug)} …")
    handles = TimingHandles(phase=phase, slug=slug, started_s=time.monotonic(),
                            started_at=now.isoformat(timespec="milliseconds"), started_at_s=now.timestamp(),
                            first_attempt=ctx.store.count_attempts(phase, slug) + 1)

    return handles


def open_session(ctx: RunContext,
                 first_phase: int,
                 last_phase: int) -> TimingHandles:
    """A command starts: one `session` line, and the handles its closing `run` line is timed from."""

    handles = start_unit(ctx, "run", None)
    _append_row(ctx.run_dir, {"level": "session", "session": handles.started_at, "startedAt": handles.started_at,
                              "module": ctx.module, "phases": f"{first_phase}..{last_phase}"})

    return handles


def record_unit(ctx: RunContext,
                handles: TimingHandles,
                level: str,
                status: str,
                item_slugs: list[str]) -> dict[str, Any]:
    """An item has ended: its line, with the calls it made, on disk, and its outcome on the console under the name its
    start printed."""

    duration_s = _read_elapsed_s(handles)
    row = {"level": level, "session": _read_session(read_rows(ctx.run_dir)), "phase": handles.phase,
           "slug": handles.slug, "startedAt": handles.started_at, "startedAtS": round(handles.started_at_s, 3),
           "durationS": duration_s, "status": status,
           "attempts": ctx.store.count_attempts(handles.phase, handles.slug) - handles.first_attempt + 1,
           "items": len(item_slugs), "itemSlugs": item_slugs,
           "secondsPerItem": _compute_per_item(duration_s, len(item_slugs)),
           **_compute_call_sums(_list_unit_calls(ctx, handles))}
    _append_row(ctx.run_dir, row)
    ctx.log.info(f"  {_render_unit_outcome(row)}")

    return row


def record_phase(ctx: RunContext,
                 phase: str,
                 status: str,
                 handles: TimingHandles | None) -> dict[str, Any]:
    """A phase has ended in this session: its line, summed from its unit lines. A phase run as one step is timed
    from its handles; the item loop, one step per item, from its first unit line of the session. A phase with unit
    lines sums them; a timed phase with none sums its calls in `calls.jsonl` since its start, so a step that calls a
    model outside any unit writes its rows with `call_log_service.append_call_metrics` (phase, slug, attempt,
    `startedAtS`, tokens, `durationS`, `finishReason`) and its line counts them instead of saying "no model call"."""

    rows = read_rows(ctx.run_dir)
    session = _read_session(rows)
    units = [row for row in rows if row.get("session") == session and row.get("level") in UNIT_LEVELS
             and row.get("phase") == phase]
    if handles is not None:
        started_at, started_at_s, duration_s = handles.started_at, handles.started_at_s, _read_elapsed_s(handles)
    else:
        started_at_s = min((row["startedAtS"] for row in units), default=time.time())
        started_at = datetime.fromtimestamp(started_at_s).isoformat(timespec="milliseconds")
        duration_s = round(time.time() - started_at_s, 1)
    item_count = len({slug for row in units for slug in row.get("itemSlugs") or []})
    row = {"level": "phase", "session": session, "phase": phase, "number": output_contract.PHASE_NUMBERS[phase],
           "startedAt": started_at, "startedAtS": round(started_at_s, 3), "durationS": duration_s, "status": status,
           "units": len(units), "items": item_count, "secondsPerItem": _compute_per_item(duration_s, item_count),
           **(_compute_sums(units) if units or handles is None
              else _compute_call_sums(_list_calls_since(ctx, phase, handles.started_at_s)))}
    _append_row(ctx.run_dir, row)
    ctx.log.info(f"phase {row['number']} time: {_render_items(row)}, {_render_cost(row)}, {status}")

    return row


def render_performance_table(phases: list[dict[str, Any]],
                             run: dict[str, Any]) -> str:
    """The closing table: one row per phase this session ran, and the run."""

    body = []
    for row in [*phases, {**run, "phase": "run"}]:
        per_item = f"{row['secondsPerItem']:.1f}" if row.get("secondsPerItem") is not None else "-"
        speed = f"{row['outputTokPerS']:.1f}" if row.get("outputTokPerS") is not None else "-"
        body.append((str(row["phase"]), str(row.get("status") or "-"), f"{row['durationS']:.1f}",
                     str(row.get("items") or 0), per_item, str(row.get("calls") or 0),
                     str(row.get("promptTokens") or 0), str(row.get("outputTokens") or 0), speed))
    widths = [max(len(_COLUMNS[index]), *(len(line[index]) for line in body)) for index in range(len(_COLUMNS))]
    lines = ["  ".join(title.ljust(widths[index]) for index, title in enumerate(_COLUMNS))]
    lines.extend("  ".join(cell.ljust(widths[index]) for index, cell in enumerate(line)) for line in body)

    return "\n".join(lines)


def record_run(ctx: RunContext,
               handles: TimingHandles,
               status: str) -> dict[str, Any]:
    """The session has ended: the run line, summed from this session's phase lines, and the closing table. A phase
    the session left unfinished (a stop between two items) has unit lines and no phase line of its own; it gets one
    first, marked with the session's status, or the run line would report none of its work."""

    rows = read_rows(ctx.run_dir)
    session = _read_session(rows)
    closed = {row["phase"] for row in rows if row.get("session") == session and row.get("level") == "phase"}
    unfinished = [row["phase"] for row in rows if row.get("session") == session and row.get("level") in UNIT_LEVELS]
    for phase in dict.fromkeys(phase for phase in unfinished if phase not in closed):
        record_phase(ctx, phase, status, None)
    rows = read_rows(ctx.run_dir)
    phases = [row for row in rows if row.get("session") == session and row.get("level") == "phase"]
    duration_s = _read_elapsed_s(handles)
    item_count = sum(row.get("items") or 0 for row in phases)
    row = {"level": "run", "session": session, "module": ctx.module, "startedAt": handles.started_at,
           "startedAtS": round(handles.started_at_s, 3), "durationS": duration_s, "status": status,
           "phases": [phase["phase"] for phase in phases], "items": item_count,
           "secondsPerItem": _compute_per_item(duration_s, item_count), **_compute_sums(phases)}
    _append_row(ctx.run_dir, row)
    ctx.log.info("")
    ctx.log.info(render_performance_table(phases, row))

    return row
