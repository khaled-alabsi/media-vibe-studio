# <!-- sync: seed/services.control_signal_service v2 -->
"""`control.json` - how an operator pauses, drains or stops a running graph.

Three signals, honoured at exactly three points:

  between items    all three  (a graph edge)
  between attempts pause, stop (the attempt loop)
  inside the agent stop only  (a before_model middleware)

`drain` deliberately is NOT honoured between attempts: drain means "finish the current item", and a
retry is part of finishing it. Between items is where drain lands.

An unreadable or torn file is NO signal, never an exception. This file is written by another process
while this one polls it, so a partial read is normal and must not end a run.
"""

from __future__ import annotations

import json
import time
from pathlib import Path

PAUSE = "pause"
DRAIN = "drain"
STOP = "stop"
_VALID = {PAUSE, DRAIN, STOP}

CONTROL_FILE = "control.json"
_POLL_S = 2.0

__all__ = ["PAUSE", "DRAIN", "STOP", "read_signal", "request", "clear", "check", "stop_requested"]


def _build_signal_path(run_dir: Path) -> Path:
    return run_dir / CONTROL_FILE


def read_signal(run_dir: Path) -> str | None:
    path = _build_signal_path(run_dir)
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None                      # torn write, or gone since is_file(). Not a signal.
    signal = data.get("signal") if isinstance(data, dict) else None

    return signal if signal in _VALID else None


def request(run_dir: Path,
            signal: str,
            note: str = '',
            by: str = 'cli') -> None:
    if signal not in _VALID:
        raise ValueError(f"{signal!r} is not one of {sorted(_VALID)}")
    path = _build_signal_path(run_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({
        "signal": signal,
        "requestedAt": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "requestedBy": by,
        "note": note,
    }, indent=2), encoding="utf-8")


def clear(run_dir: Path) -> None:
    _build_signal_path(run_dir).unlink(missing_ok=True)


def stop_requested(run_dir: Path) -> bool:
    """Cheap and precise - what the mid-attempt middleware calls on every model call."""

    return read_signal(run_dir) == STOP


def check(run_dir: Path,
          logger=None,
          label: str = '') -> str | None:
    """Block while paused; return the signal that needs acting on."""

    # Returns `STOP` or `DRAIN` for the caller to act on, and `None` when there is nothing pending. A
    # `PAUSE` is consumed here by waiting it out, so a caller never has to handle it.

    signal = read_signal(run_dir)
    if signal != PAUSE:
        return signal

    if logger is not None:
        logger.info(f"  paused{f' before {label}' if label else ''} - "
                    f"waiting for `unpause` or `stop`")
    while True:
        time.sleep(_POLL_S)
        signal = read_signal(run_dir)
        if signal == PAUSE:
            continue
        if logger is not None:
            logger.info(f"  resumed ({signal or 'pause cleared'})")

        return signal
