"""The web renderer's own run: what limits it, beside what each template draws."""

import json
import os
import subprocess
import tempfile
from pathlib import Path

from support import harness
from support import page_probe

import config
from schemas.visual_spec import VisualSpec
from services import timeline_compile_service
from services import web_template_contract_service

RENDERER = config.PLAYBOOK_ROOT / "renderer_web" / "render_web_clip.mjs"

# Gives every page the renderer opens a browser limit of 1 ms, which stands for a screenshot that a loaded computer
# takes longer over than the browser's own 30 s.
SHORT_BROWSER_LIMIT_HOOK = """
import {createRequire} from "node:module";

const {chromium} = createRequire(%s)("playwright");
const launch = chromium.launch.bind(chromium);
chromium.launch = async (options) => {
  const browser = await launch(options);
  const newPage = browser.newPage.bind(browser);
  browser.newPage = async (pageOptions) => {
    const page = await newPage(pageOptions);
    page.setDefaultTimeout(1);
    return page;
  };
  return browser;
};
"""


def _compile_chapter_scene() -> dict:
    example = web_template_contract_service.load_web_template_contracts()["chapter"].example
    event_dict: dict[int, list[dict]] = {}
    for event in example["events"]:
        event_dict.setdefault(event["animation"], []).append({key: value for key, value in event.items() if key != "animation"})
    spec = {"template": "chapter", "header": "", "web_data": example["data"],
            "animations": [{"animation": number, "events": events} for number, events in event_dict.items()]}
    animation_list = [{"index": 1, "start": 0.0, "end": 2.0}, {"index": 2, "start": 2.0, "end": 4.0}]
    timeline, report = timeline_compile_service.compile_timeline(VisualSpec.model_validate(spec),
                                                                 {"slug": "s01-chapter", "duration": 4.0, "animations": animation_list},
                                                                 page_probe.TALL, 15, None)
    harness.check("the chapter scene compiles", report.ok, str([finding.as_dict() for finding in report.findings]))

    return page_probe.event_timing.place_event_starts(timeline=timeline)


def test_a_slow_screenshot_is_not_stopped_by_the_browsers_own_limit_defect():
    # Defect: a build was refused in one scene on a loaded computer, since one screenshot ran past the browser's own 30 s
    # although the scene's render limit was far from over. Fix: the renderer sets no browser limit; the build's limit
    # on the whole render is the only one.
    scene_dir = Path(tempfile.mkdtemp())
    page_probe.theme.apply_style(page_probe.STYLE_NAME)
    look = {**page_probe.theme.STYLES[page_probe.STYLE_NAME], "NAME": page_probe.STYLE_NAME, "HEADER": page_probe.theme.find_header_colour()}
    (scene_dir / "timeline.json").write_text(json.dumps({**_compile_chapter_scene(), "layoutOnly": True}), encoding="utf-8")
    (scene_dir / "style.json").write_text(json.dumps(look), encoding="utf-8")
    hook_file = scene_dir / "short-browser-limit.mjs"
    hook_file.write_text(SHORT_BROWSER_LIMIT_HOOK % json.dumps(str(RENDERER)), encoding="utf-8")
    run = subprocess.run(["node", str(RENDERER), "--timeline", str(scene_dir / "timeline.json"),
                          "--style-file", str(scene_dir / "style.json"), "--output-dir", str(scene_dir)],
                         capture_output=True, text=True, timeout=120, cwd=str(config.PLAYBOOK_ROOT), check=False,
                         env={**os.environ, "NODE_OPTIONS": f"--import {hook_file.as_uri()}"})

    harness.check("the renderer finishes the scene", run.returncode == 0, run.stderr[-600:])
