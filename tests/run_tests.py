#!/usr/bin/env python3
# <!-- sync: seed/run_tests v2 -->
"""Offline test runner. No model host, no network, no agent binary.

Two kinds of test, run apart:
- unit (the default): every case whose models, voices and servers are stand-ins. A case that starts a real render
  (the scene renderer, Node and Chromium, FFmpeg) is stopped at that moment and listed as an integration case, so the
  default run takes minutes and leaves the computer cool.
- integration (`--integration`): every case, the real rendering included. It takes about 40 minutes and keeps every
  processor core busy the whole time; run it before a release or after a change to a renderer, never as the routine
  check.

ORDER puts the cheapest and most diagnostic first: a layout or contract-coherence failure explains
every other failure, so seeing it first saves reading the rest.
"""

from __future__ import annotations

import importlib
import os
import shutil
import subprocess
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
# The tests expect the shared settings of playbook.default.json: this machine's playbook.local.json (Kokoro for
# English, a model server's URL) made the voice and provider tests fail on a machine set up to make videos
os.environ["MVS_LOCAL_SETTINGS_FILE"] = str(Path(RUN_TEMP_DIR) / "no-local-settings.json")
# The music clip renderer keeps WebM copies of face clips in a shared folder; the tests' clips go into this run's folder,
# never into the user's cache
os.environ["MVS_MUSIC_CLIP_WEBM_CACHE"] = str(Path(RUN_TEMP_DIR) / "music-clip-webm")

from support import harness  # noqa: E402

ORDER = ("test_layout_conventions", "test_contract_coherence", "test_graph_topology")

# A case that takes longer is printed the moment it ends, so a long run shows where its time goes while it runs, and
# the slowest cases close every run: a slow test is found from the run's own output, never after an hour of silence.
SLOW_CASE_SECONDS = 5.0
SLOWEST_SHOWN = 5

# The programs that render for real: a unit run stops a case the moment it starts one of them. Measured on a Windows
# laptop: the whole suite took 50 minutes at full processor load, 2,356 s of it in the 113 cases that render.
RENDERING_PROGRAMS = frozenset({"ffmpeg", "ffprobe", "node", "npx", "manim"})
RENDERING_SCRIPTS = ("render_entry.py", "render_web_clip.mjs")


class RealRenderingStopped(BaseException):
    """A unit run's stop of a case that starts a real render. A BaseException, so a test's or the program's own
    `except Exception` around a render never swallows it."""


def _is_rendering_command(command) -> bool:
    """Whether a subprocess command starts a real render: a rendering program, or Python running the renderer."""

    parts = [str(part) for part in command] if isinstance(command, (list, tuple)) else str(command).split()
    if not parts:
        return False
    program = Path(parts[0]).name.lower().removesuffix(".exe").removesuffix(".cmd")

    return program in RENDERING_PROGRAMS or any(part.endswith(RENDERING_SCRIPTS) for part in parts)


# the commands a unit run stopped during the case running now, on any thread: a stand-in server's thread that starts
# FFmpeg raises its stop there, never in the case, so the case would fail on a clip that never came
STOPPED_COMMANDS: list[str] = []


class _UnitPopen(subprocess.Popen):
    """subprocess.Popen for a unit run: it refuses to start a real render."""

    def __init__(self, args, *popen_args, **popen_kwargs):
        if _is_rendering_command(args):
            STOPPED_COMMANDS.append(str(args)[:160])
            raise RealRenderingStopped(" ".join(str(part) for part in args)[:160] if isinstance(args, (list, tuple))
                                       else str(args)[:160])
        super().__init__(args, *popen_args, **popen_kwargs)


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
    is_integration = "--integration" in sys.argv
    if not is_integration:
        subprocess.Popen = _UnitPopen                           # subprocess.run and check_output start it too
    integration_cases: list[str] = []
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
        except RealRenderingStopped:
            # a case file that renders while it is imported (it runs a whole pipeline once for all its cases) is an
            # integration file as a whole
            integration_cases.append(f"{module_name} (the whole file)")
            continue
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
            STOPPED_COMMANDS.clear()
            failed_before = len(harness.FAILED)
            try:
                func()
            except RealRenderingStopped:
                pass
            except Exception:
                if not STOPPED_COMMANDS:
                    # A crash is a failing test, not a stop: the other cases still have information.
                    harness.check(f"{module_name}.{attr}", False,
                                  traceback.format_exc().strip().splitlines()[-1])
            if STOPPED_COMMANDS:
                # it needed a real render, on its own thread or another: an integration case, its failures not counted
                del harness.FAILED[failed_before:]
                integration_cases.append(f"{module_name}.{attr}")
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
    if integration_cases:
        if verbose:
            for name in integration_cases:
                print(f"  integration  {name}")
        print(f"\n{len(integration_cases)} cases render for real and were stopped: they run with --integration, "
              f"before a release or after a change to a renderer")
    total = len(harness.PASSED) + len(harness.FAILED)
    print(f"\n{'integration' if is_integration else 'unit'} run: {len(harness.PASSED)} passed, "
          f"{len(harness.FAILED)} failed, of {total}, in {time.monotonic() - run_started:.1f} s")

    return 1 if harness.FAILED else 0


if __name__ == "__main__":
    try:
        exit_code = main()
    finally:
        shutil.rmtree(RUN_TEMP_DIR, ignore_errors=True)
    sys.exit(exit_code)
