"""Render one compiled scene timeline to `video.mp4`, `layout-report.json` and `animation-times.json` in the given folder.

Run as its own process by the program (`services/scene_render_service.py`), never imported by it:
    python renderer/render_entry.py --timeline <timeline.json> --output <scene folder>
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import shutil
import subprocess
import sys
from pathlib import Path

import manimpango
from manim import tempconfig

import bars_template
import bullets_template
import card_template
import code_template
import compare_template
import custom_scene_base
import diagram_template
import equation_template
import event_timing
import headline_template
import log_template
import number_template
import picture_template
import plot_template
import sequence_template
import table_template
import timeline_template
import theme
import title_template

TEMPLATE_SCENES = {                                           # template name -> the scene class that draws it
    "title": title_template.TitleScene,
    "bullets": bullets_template.BulletsScene,
    "diagram": diagram_template.DiagramScene,
    "sequence": sequence_template.SequenceScene,
    "log": log_template.LogScene,
    "equation": equation_template.EquationScene,
    "plot": plot_template.PlotScene,
    "picture": picture_template.PictureScene,
    "number": number_template.NumberScene,
    "compare": compare_template.CompareScene,
    "table": table_template.TableScene,
    "code": code_template.CodeScene,
    "headline": headline_template.HeadlineScene,
    "bars": bars_template.BarsScene,
    "timeline": timeline_template.MilestoneTimelineScene,
    "card": card_template.CardScene,
}
VIDEO_FILE = "video.mp4"                                      # the scene clip, silent, exactly the timeline's length
LAYOUT_FILE = "layout-report.json"                            # every visible text's pixel box at each animation and event end
TIMES_FILE = "animation-times.json"                           # each event's cue, real start and real end on the clock
MEDIA_DIR_NAME = "_manim"                                    # Manim's working folder, removed after the render
WEB_RENDERER_DIR = Path(__file__).resolve().parent.parent / "renderer_web"
WEB_TEMPLATES = frozenset(page.stem for page in (WEB_RENDERER_DIR / "templates").glob("*.html"))
WEB_STYLE_FILE = "web-style.json"                             # the look's colours, handed to the web page
WEB_TIMELINE_FILE = "web-timeline.json"                       # the timeline with every event's start, for the web page


def _register_fonts() -> None:
    """Register the theme font from its files; a missing file stops the render with the command that fetches it."""

    missing = [name for name in theme.FONT_FILES if not (theme.FONT_DIR / name).is_file()]
    if missing:
        sys.exit(f"font file(s) {missing} not in {theme.FONT_DIR}: run `mvs fetch-assets`")
    for name in theme.FONT_FILES:
        manimpango.register_font(str(theme.FONT_DIR / name))
    if theme.FONT_FAMILY not in manimpango.list_fonts():
        sys.exit(f"font family {theme.FONT_FAMILY!r} did not register from {theme.FONT_DIR}")


def _load_custom_scene(code_path: Path):
    """Load the `Scene` class from LLM-written code that the static check already accepted."""

    spec = importlib.util.spec_from_file_location("custom_scene_code", code_path)
    module = importlib.util.module_from_spec(spec)
    module.CustomScene = custom_scene_base.CustomScene
    spec.loader.exec_module(module)

    return module.Scene


def _render(scene_class, timeline: dict, output_dir: Path) -> Path:
    media_dir = output_dir / MEDIA_DIR_NAME
    width, height = timeline["resolution"]
    theme.set_frame(width_px=width, height_px=height, presenter_box=timeline.get("presenterBox"),
                    presenter_face=timeline.get("presenterFace"), character_faces=timeline.get("characterFaces"))
    settings = {"pixel_width": width, "pixel_height": height, "frame_width": theme.FRAME_WIDTH,
                "frame_height": theme.FRAME_HEIGHT, "frame_rate": timeline["fps"],
                "media_dir": str(media_dir), "disable_caching": True, "write_to_movie": True,
                "output_file": "scene", "verbosity": "WARNING", "progress_bar": "none"}
    with tempconfig(settings):
        scene_class.timeline = timeline
        scene = scene_class()
        scene.render()
        movie = Path(scene.renderer.file_writer.movie_file_path)
        snapshots = scene.layout_snapshots
        event_snapshots = scene.event_snapshots
        animation_times = scene.animation_times
    target = output_dir / VIDEO_FILE
    shutil.move(str(movie), target)
    layout = {"snapshots": snapshots, "eventSnapshots": event_snapshots}
    (output_dir / LAYOUT_FILE).write_text(json.dumps(layout, indent=1), encoding="utf-8")
    (output_dir / TIMES_FILE).write_text(json.dumps(animation_times, indent=1), encoding="utf-8")
    shutil.rmtree(media_dir, ignore_errors=True)

    return target


def _render_web(timeline: dict,
                output_dir: Path) -> int:
    """Render a web template in headless Chromium; its runner writes the same video and layout report Manim does."""

    timeline_path = output_dir / WEB_TIMELINE_FILE
    timeline_path.write_text(json.dumps(timeline, indent=1), encoding="utf-8")
    style_name = timeline.get("style") or "dark"
    style = dict(theme.STYLES.get(style_name, theme.STYLES["dark"]))
    style["NAME"] = style_name if style_name in theme.STYLES else "dark"
    style["HEADER"] = theme.find_header_colour()                 # main() applied this look before it called here
    if (timeline.get("styleColours") or {}).get("accent"):
        style["ACCENT"] = timeline["styleColours"]["accent"]     # the project's own accent over the look's
    style_path = output_dir / WEB_STYLE_FILE
    style_path.write_text(json.dumps(style, indent=1), encoding="utf-8")
    runner_path = WEB_RENDERER_DIR / "render_web_clip.mjs"
    completed = subprocess.run(["node", str(runner_path), "--timeline", str(timeline_path),
                                "--style-file", str(style_path), "--output-dir", str(output_dir)],
                               check=False)

    return completed.returncode


def main() -> int:
    parser = argparse.ArgumentParser(description="render one compiled scene timeline")
    parser.add_argument("--timeline", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--custom-code", dest="custom_code_path", type=Path, default=None)
    args = parser.parse_args()

    _register_fonts()
    compiled_timeline = json.loads(args.timeline.read_text(encoding="utf-8"))
    # each event at the second it starts, by one rule for both renderers; every event once started at its animation's start
    timeline = event_timing.place_event_starts(timeline=compiled_timeline)
    # before any template builds a part: each reads its colours from the theme when it draws
    theme.apply_style(timeline.get("style"))
    args.output.mkdir(parents=True, exist_ok=True)
    if args.custom_code_path is None and timeline["template"] in WEB_TEMPLATES:
        return _render_web(timeline=timeline,
                           output_dir=args.output)
    if args.custom_code_path is not None:
        scene_class = _load_custom_scene(args.custom_code_path)
    else:
        scene_class = TEMPLATE_SCENES[timeline["template"]]
    target = _render(scene_class, timeline, args.output)
    print(f"rendered {target}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
