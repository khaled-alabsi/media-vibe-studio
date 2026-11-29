#!/usr/bin/env python3
# <!-- sync: seed/run_tests v2 -->
"""Offline test runner. No model host, no network, no agent binary.

ORDER puts the cheapest and most diagnostic first: a layout or contract-coherence failure explains
every other failure, so seeing it first saves reading the rest.
"""

from __future__ import annotations

import importlib
import os
import shutil
import sys
import tempfile
import time
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / "src"))
sys.path.insert(0, str(ROOT))

# Every temporary folder a test makes goes into one folder of this run, removed when the run ends: the tests call
# `tempfile.mkdtemp()` and leave their folders, and a night of whole-suite runs left 22,000 of them in the system's
# temp folder while the disk ran low. Set before any test module is imported, so every `mkdtemp` lands here.
RUN_TEMP_DIR = tempfile.mkdtemp(prefix="d2v-tests-")
tempfile.tempdir = RUN_TEMP_DIR
os.environ["TMPDIR"] = RUN_TEMP_DIR

from support import harness  # noqa: E402

ORDER = ("test_layout_conventions", "test_contract_coherence", "test_graph_topology")

# A case that takes longer is printed the moment it ends, so a long run shows where its time goes while it runs, and
# the slowest cases close every run: a slow test is found from the run's own output, never after an hour of silence.
SLOW_CASE_SECONDS = 5.0
SLOWEST_SHOWN = 5


# NEVER make a test wait on the clock: no `sleep`, no fixed delay, no poll with a pause. Wait on the readiness signal
# with a hard failure limit, or inject the clock. And a name given on the command line runs THAT file only: a runner
# that ignores it makes every call pay for the whole suite when one file was asked for.


def discover(wanted: list[str] = ()) -> list[str]:
    """Every case file, the ones in ORDER first; or only the ones named on the command line (`settings_files` or
    `test_settings_files`), so one file's checks run in seconds rather than the whole suite's."""

    names = sorted(p.stem for p in (ROOT / "cases").glob("test_*.py"))
    if wanted:
        asked = [name if name.startswith("test_") else f"test_{name}" for name in wanted]
        missing = [name for name in asked if name not in names]
        if missing:
            print(f"no case file named: {', '.join(missing)}", file=sys.stderr)

        return [name for name in names if name in asked]
    ordered = [n for n in ORDER if n in names]

    return ordered + [n for n in names if n not in ordered]


def main() -> int:
    verbose = "-v" in sys.argv
    # `file::case` runs that one case of the file (a part of its name is enough: `chalkboard_template::bends_round`)
    named = [argument for argument in sys.argv[1:] if not argument.startswith("-")]
    wanted = [argument.split("::", 1)[0] for argument in named]
    case_parts = [argument.split("::", 1)[1] for argument in named if "::" in argument]
    harness.reset()
    run_started = time.monotonic()
    case_seconds: list[tuple[float, str]] = []
    chosen = discover(wanted)
    if wanted and not chosen:
        return 2
    for module_name in chosen:
        try:
            module = importlib.import_module(f"cases.{module_name}")
        except Exception:
            # A case file that does not IMPORT is one failing test, not a dead run. Without this the
            # runner exits on a bare traceback with no summary line at all, so one broken import
            # hides every result the other case files still hold - and "the suite printed nothing"
            # reads like a tooling problem rather than like a defect in the package under test.
            harness.check(f"{module_name} imports", False,
                          traceback.format_exc().strip().splitlines()[-1])
            continue
        for attr in sorted(dir(module)):
            if not attr.startswith("test_") or (case_parts and not any(part in attr for part in case_parts)):
                continue
            func = getattr(module, attr)
            if not callable(func):
                continue
            case_started = time.monotonic()
            try:
                func()
            except Exception:
                # A crash is a failing test, not a stop: the other cases still have information.
                harness.check(f"{module_name}.{attr}", False,
                              traceback.format_exc().strip().splitlines()[-1])
            seconds = time.monotonic() - case_started
            case_seconds.append((seconds, f"{module_name}.{attr}"))
            if seconds >= SLOW_CASE_SECONDS:
                print(f"  slow  {seconds:6.1f} s  {module_name}.{attr}", flush=True)
    if verbose:
        for name, _ in harness.PASSED:
            print(f"  pass  {name}")
    for name, detail in harness.FAILED:
        print(f"  FAIL  {name}" + (f"\n          {detail}" if detail else ""))
    if case_seconds:
        print(f"\nslowest {min(SLOWEST_SHOWN, len(case_seconds))} cases:")
        for seconds, name in sorted(case_seconds, reverse=True)[:SLOWEST_SHOWN]:
            print(f"  {seconds:6.1f} s  {name}")
    total = len(harness.PASSED) + len(harness.FAILED)
    print(f"\n{len(harness.PASSED)} passed, {len(harness.FAILED)} failed, of {total}, "
          f"in {time.monotonic() - run_started:.1f} s")

    return 1 if harness.FAILED else 0


if __name__ == "__main__":
    try:
        exit_code = main()
    finally:
        shutil.rmtree(RUN_TEMP_DIR, ignore_errors=True)
    sys.exit(exit_code)
