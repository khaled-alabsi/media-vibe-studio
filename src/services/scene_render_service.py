"""Render one scene's compiled timeline in its own process, sandboxed when the scene runs LLM-written code."""

from __future__ import annotations

import contextlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import psutil

import config
from services import screen_clip_service
from services import screen_filter_service
from services import web_template_contract_service

RENDERER_DIR = config.PLAYBOOK_ROOT / "renderer"             # the Manim side, run only as a subprocess
RENDER_ENTRY = RENDERER_DIR / "render_entry.py"               # its command line
SANDBOX_PROFILE = RENDERER_DIR / "custom_code.sb"             # no network, writes only in the scene folder and TMPDIR
RENDER_LOG_FILE = "render.log"                                # everything the render printed, kept beside the clip
ERROR_TAIL_LINES = 18                                         # the end of a traceback the model is shown on a failure
STOP_LIMIT_S = 15                                             # how long the programs of a stopped render may take to end by themselves


def _trim_error(text: str) -> str:
    """The end of a failed render's output, with install paths shortened, as a model can act on it."""

    lines = [line.replace(str(config.PLAYBOOK_ROOT), "") for line in text.strip().splitlines()]
    kept = [line for line in lines if line.strip()]

    return "\n".join(kept[-ERROR_TAIL_LINES:])


def _build_command(timeline_path: Path,
                   scene_dir: Path,
                   custom_code_path: Path | None) -> list[str]:
    command = [sys.executable, str(RENDER_ENTRY), "--timeline", str(timeline_path), "--output", str(scene_dir)]
    if custom_code_path is None:
        return command
    if shutil.which("sandbox-exec") is None:
        raise RuntimeError("custom scene code needs `sandbox-exec` (macOS) to run isolated; it is not on this machine")
    tmp_dir = os.path.realpath(tempfile.gettempdir())
    sandbox = ["sandbox-exec", "-D", f"SCENE_DIR={scene_dir.resolve()}", "-D", f"TMP_DIR={tmp_dir}",
               "-f", str(SANDBOX_PROFILE)]

    return sandbox + command + ["--custom-code", str(custom_code_path)]


def _find_time_limit(timeline_path: Path) -> float:
    """Give me how many seconds the scene may take to draw: the run's own limit, or more for a tool whose contract says that each
    second of its video takes long (a real 3D book, many pictures to a frame)."""

    timeline = json.loads(timeline_path.read_text(encoding="utf-8"))
    contract = web_template_contract_service.load_web_template_contracts().get(timeline.get("template"))
    needed_s = contract.render_seconds_per_second * float(timeline.get("duration") or 0.0) if contract else 0.0

    return max(config.settings.render.timeout_s, needed_s)


def _stop_render(process: subprocess.Popen) -> tuple[str, str]:
    """End a render with every program it started (the browser's runner, the browser, FFmpeg), and give me what it printed."""

    try:
        program_list = psutil.Process(process.pid).children(recursive=True)
    except psutil.NoSuchProcess:      # it ended by itself at its very limit
        program_list = []
    process.kill()
    for program in program_list:
        with contextlib.suppress(psutil.NoSuchProcess):
            program.terminate()
    _, running_list = psutil.wait_procs(procs=program_list, timeout=STOP_LIMIT_S)
    for program in running_list:
        with contextlib.suppress(psutil.NoSuchProcess):
            program.kill()

    return process.communicate()


def _run_render(command: list[str],
                environment: dict[str, str],
                timeout_s: float) -> subprocess.CompletedProcess:
    """Run a render to its end. One that takes longer than its limit is ended whole, and the limit's error holds what it printed."""

    with subprocess.Popen(args=command,
                          stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE,
                          text=True,
                          encoding="utf-8",
                          errors="replace",
                          env=environment) as process:
        try:
            stdout, stderr = process.communicate(timeout=timeout_s)
        except subprocess.TimeoutExpired as expired:
            stdout, stderr = _stop_render(process)
            raise subprocess.TimeoutExpired(cmd=command, timeout=timeout_s, output=stdout, stderr=stderr) from expired
        except BaseException:      # the build itself is stopped: its render goes with it
            _stop_render(process)
            raise

    return subprocess.CompletedProcess(args=command, returncode=process.returncode, stdout=stdout, stderr=stderr)


def render_scene(timeline_path: Path,
                 scene_dir: Path,
                 custom_code_path: Path | None = None) -> dict:
    """Give me the render's outcome: whether `video.mp4` was made, how long it took, and the error's end if not."""

    timeout_s = config.settings.render.custom_code_timeout_s if custom_code_path else _find_time_limit(timeline_path)
    # UTF-8 mode: the renderer reads and prints UTF-8 text on Windows too, where Python's default is the ANSI code page
    environment = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUTF8": "1"}
    started = time.monotonic()
    try:
        # a screen recording an object plays is cut into the pictures the page shows, before the page opens
        screen_clip_service.cut_timeline_clips(timeline_path, scene_dir)
        command = _build_command(timeline_path, scene_dir, custom_code_path)
        completed = _run_render(command=command,
                                environment=environment,
                                timeout_s=timeout_s)
    except subprocess.TimeoutExpired as expired:
        # a recording's cutter that ran past its own limit gives its streams as bytes, or None when it printed nothing
        stream_texts = [stream.decode("utf-8", errors="replace") if isinstance(stream, bytes) else (stream or "")
                        for stream in (expired.stdout, expired.stderr)]
        output = "\n".join(stream_texts)
        (scene_dir / RENDER_LOG_FILE).write_text(output, encoding="utf-8")
        return {"ok": False, "exitCode": None, "seconds": round(time.monotonic() - started, 1),
                "error": f"the render ran past its {timeout_s} s limit"}
    except RuntimeError as missing:
        return {"ok": False, "exitCode": None, "seconds": 0.0, "error": str(missing)}
    output = f"{completed.stdout}\n{completed.stderr}"
    (scene_dir / RENDER_LOG_FILE).write_text(output, encoding="utf-8")
    # a layout-only timeline (a build's opening of the scene, the layout tests) is made when its report is written: it makes no video
    timeline = json.loads(timeline_path.read_text(encoding="utf-8"))
    is_layout_only = timeline.get("layoutOnly") is True
    made_file = scene_dir / ("layout-report.json" if is_layout_only else "video.mp4")
    is_made = completed.returncode == 0 and made_file.is_file()
    error = "" if is_made else _trim_error(output) or f"the renderer exited {completed.returncode} and printed nothing"
    # the scene's filter ("Old screen") is laid over the finished video, after the page's own measures were taken
    if is_made and not is_layout_only:
        try:
            screen_filter_service.apply_filter(filter_name=timeline.get("screenFilter") or screen_filter_service.NO_FILTER,
                                               video_path=made_file)
        except (RuntimeError, ValueError, subprocess.TimeoutExpired) as filter_error:   # the scene is reported unrendered, never shown unfiltered
            is_made = False
            error = str(filter_error)

    return {"ok": is_made, "exitCode": completed.returncode, "seconds": round(time.monotonic() - started, 1),
            "error": error}
