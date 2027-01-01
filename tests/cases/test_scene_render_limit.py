"""A scene's drawing that runs past its time limit ends whole: the render's program and every program it started."""

import json
import tempfile
from pathlib import Path

import psutil
from support import harness

import config
from services import scene_render_service

# A render that never ends by itself, and a program behind it, as the browser's runner is. It writes down that program's number.
ENDLESS_ENTRY = """import subprocess, sys
from pathlib import Path
folder = Path(sys.argv[sys.argv.index("--output") + 1])
runner = subprocess.Popen([sys.executable, "-c", "import threading; threading.Event().wait()"])
(folder / "runner-number").write_text(str(runner.pid))
print("the drawing began", flush=True)
runner.wait()
"""
TIMELINE = {"scene": "s01", "template": "stage_3d", "duration": 0, "fps": 30, "resolution": [1080, 1920], "animations": [], "events": [], "data": {}}


def test_a_drawing_past_its_limit_leaves_no_program_behind_defect():
    # Defect: a drawing that ran past its time limit lost only its first process. The browser behind it went on for half an hour on
    # all of a server's processors, beside the next scenes, whose drawings took many times longer for it.
    # Fix: every program the render started is ended with it.
    old_entry, old_limit = scene_render_service.RENDER_ENTRY, config.settings.render.timeout_s
    with tempfile.TemporaryDirectory() as folder_name:
        folder = Path(folder_name)
        entry, timeline_path = folder / "endless_entry.py", folder / "timeline.json"
        entry.write_text(ENDLESS_ENTRY, encoding="utf-8")
        timeline_path.write_text(json.dumps(TIMELINE), encoding="utf-8")
        try:
            scene_render_service.RENDER_ENTRY = entry
            config.settings.render.timeout_s = 2
            outcome = scene_render_service.render_scene(timeline_path=timeline_path, scene_dir=folder)
        finally:
            scene_render_service.RENDER_ENTRY, config.settings.render.timeout_s = old_entry, old_limit
        runner_number = int((folder / "runner-number").read_text(encoding="utf-8"))
        is_left_behind = psutil.pid_exists(runner_number)
        if is_left_behind:
            psutil.Process(runner_number).kill()
        harness.check("the outcome names the limit", outcome["error"] == "the render ran past its 2 s limit", str(outcome))
        harness.check("the program behind the render ended too", not is_left_behind, f"process {runner_number} still ran")
        harness.check("what the render printed is kept", "the drawing began" in (folder / "render.log").read_text(encoding="utf-8"))
