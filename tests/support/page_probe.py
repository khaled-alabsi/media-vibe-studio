"""Reading what a web template's page draws, for the tests of a tool's settings.

`probe` opens each case's page in headless Chromium (`web_page_probe.mjs`, one browser for every case), builds the scene
from a timeline the program's own compile step made, and gives back what the case's script read from the page's DOM. Set
`D2V_PAGES_UNDER_TEST` to a folder with the same layout as `renderer_web/templates` (its `kit/` beside it) to run the
cases against the pages as they were before a change, to see a case fail first.
"""

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from support import harness

import config
from schemas.visual_spec import VisualSpec
from services import timeline_compile_service
from validators import scene_validator

sys.path.insert(0, str(config.PLAYBOOK_ROOT / "renderer"))
import event_timing  # noqa: E402  the renderer's own placing of each event's start second
import theme  # noqa: E402  the looks' colours

PROBE = Path(__file__).resolve().parent / "web_page_probe.mjs"
PAGES = Path(os.environ.get("D2V_PAGES_UNDER_TEST") or config.WEB_TEMPLATES_DIR)
WIDE = (1920, 1080)
TALL = (1080, 1920)
SCENE_SECONDS = 9.6
ANIMATION_LIST = [{"index": 1, "start": 0.0, "end": 3.0}, {"index": 2, "start": 3.0, "end": 6.0}, {"index": 3, "start": 6.0, "end": 9.0}]
LATE = 8.7                                                     # a moment after every animation of the scene has settled
STYLE_NAME = "dark"
STROKES = theme.STYLES[STYLE_NAME].get("STYLE_STROKES", theme.STYLE_STROKES)
ACCENT = theme.STYLES[STYLE_NAME]["ACCENT"]
CROSS = theme.STYLES[STYLE_NAME]["CROSS_OUT"]
EDGE = theme.STYLES[STYLE_NAME]["EDGE"]
TEXT_MUTED = theme.STYLES[STYLE_NAME]["TEXT_MUTED"]


def rgb(colour: str) -> str:
    """Give me `#rrggbb` as the `rgb(r, g, b)` text a browser reads a colour back as."""

    return f"rgb({int(colour[1:3], 16)}, {int(colour[3:5], 16)}, {int(colour[5:7], 16)})"


def make_timeline(template: str, data: dict, event_list: list[tuple[int, dict]], resolution: tuple[int, int] = WIDE) -> dict:
    """Compile a scene of `template` through the program's own step; `event_list` holds (animation, event) pairs."""

    animation_list = [{"animation": animation["index"], "events": [event for number, event in event_list if number == animation["index"]]} for animation in ANIMATION_LIST]
    spec = {"template": template, "header": "Round 19", "web_data": data, "animations": [animation for animation in animation_list if animation["events"]]}
    timeline, report = timeline_compile_service.compile_timeline(
        VisualSpec.model_validate(spec), {"slug": "s01-round19", "duration": SCENE_SECONDS, "animations": ANIMATION_LIST}, resolution, 15)
    harness.check(f"the {template} scene compiles", report.ok, str([finding.as_dict() for finding in report.findings]))

    return event_timing.place_event_starts(timeline=timeline) if timeline else timeline


def make_case(template: str, data: dict, event_list: list[tuple[int, dict]], script: str, time: float = LATE,
              resolution: tuple[int, int] = WIDE, style: dict | None = None) -> dict:
    """Give me one case for `probe`: the page of `template`, its scene, the moment to read it at and the script (the body of
    an async function) that reads it."""

    theme.apply_style(STYLE_NAME)
    look = dict(theme.STYLES[STYLE_NAME])
    look["NAME"] = STYLE_NAME
    look["HEADER"] = theme.find_header_colour()

    return {"templatesDir": str(PAGES), "timeline": make_timeline(template, data, event_list, resolution), "style": {**look, **(style or {})},
            "seek": time, "expression": f"async () => {{{script}}}"}


def probe_results(case_list: list[dict]) -> list[dict]:
    """Open each case's page and give me, in order, `{"value": <what its script read>}` or `{"error": <why the page
    failed>}`, so a test can check a page that must refuse its data."""

    with tempfile.TemporaryDirectory() as folder:
        jobs_path = Path(folder) / "jobs.json"
        output_path = Path(folder) / "results.json"
        jobs_path.write_text(json.dumps(case_list), encoding="utf-8")
        run = subprocess.run(["node", str(PROBE), "--jobs", str(jobs_path), "--output", str(output_path)],
                             capture_output=True, text=True, timeout=600, cwd=str(config.PLAYBOOK_ROOT), check=False)
        if run.returncode != 0:
            harness.check("the page probe runs", False, run.stderr[-600:])
            return [{"error": "the page probe did not run"}] * len(case_list)

        return json.loads(output_path.read_text(encoding="utf-8"))


def find_scene_check_findings(timeline: dict,
                              style: dict) -> list:
    """Render the scene's layout with the program's own renderer (`layoutOnly`: its layout report and keyframes, no video) and
    give me the findings of the scene check the build runs on that report, the same one that refuses a scene in `mvs build`."""

    scene_dir = Path(tempfile.mkdtemp())
    (scene_dir / "timeline.json").write_text(json.dumps({**timeline, "layoutOnly": True}), encoding="utf-8")
    (scene_dir / "style.json").write_text(json.dumps(style), encoding="utf-8")
    run = subprocess.run(["node", str(config.PLAYBOOK_ROOT / "renderer_web" / "render_web_clip.mjs"), "--timeline", str(scene_dir / "timeline.json"),
                          "--style-file", str(scene_dir / "style.json"), "--output-dir", str(scene_dir)],
                         capture_output=True, text=True, timeout=600, cwd=str(config.PLAYBOOK_ROOT), check=False)
    harness.check("the renderer measures the scene's layout", run.returncode == 0, run.stderr[-600:])

    return list(scene_validator.validate_layout_file(scene_dir, config.settings.render.min_text_px).findings) if run.returncode == 0 else []


def probe(case_list: list[dict]) -> list[object]:
    """Open each case's page and give me what its script read, in order; a case whose page failed gives None."""

    result_list = probe_results(case_list)
    harness.check("every page of the probe is built without an error", all("value" in result for result in result_list),
                  str([result.get("error") for result in result_list if "error" in result])[:600])

    return [result.get("value") for result in result_list]
