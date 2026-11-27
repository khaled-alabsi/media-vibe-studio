"""Draw each ready-made chart on the chalkboard one step an animation, and save a strip of the board after every step.

Run from the repository root: .venv/bin/python docs/chalkboard/scripts/charts.py [kind ...]
Strips land in temp/chalkboard-gallery/charts/<kind>.png at the repository root
"""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

for sub in ("src", "tests"):
    sys.path.insert(0, str(Path.cwd() / sub))
from schemas.visual_spec import VisualSpec  # noqa: E402
from services import scene_render_service, timeline_compile_service  # noqa: E402

OUT = Path(__file__).resolve().parents[4] / "temp" / "chalkboard-gallery" / "charts"
ANIMATION = 5.0
CHARTS = {   # kind: (title, chart, steps)
    "bar_chart": ("Sales", {"kind": "bar_chart", "names": ["Jan", "Feb", "Mar"], "values": [3, 5, 2], "labels": ["", "sales"]}, 4),
    "histogram": ("Heights", {"kind": "histogram", "values": [1, 3, 6, 4, 2], "from": 150, "width": 10, "labels": ["cm", ""]}, 3),
    "pie_chart": ("Budget", {"kind": "pie_chart", "names": ["rent", "food", "fun"], "values": [50, 30, 20]}, 4),
    "line_chart": ("Temperature", {"kind": "line_chart", "names": ["Mo", "Tu", "We", "Th"], "values": [12, 15, 11, 17]}, 3),
    "scatter_clusters": ("Clusters", {"kind": "scatter_clusters", "names": ["A", "B"], "labels": ["x", "y"],
                                      "groups": [[[1, 1], [2, 1.5], [1.5, 2.2], [2.3, 2.4]], [[6, 5], [7, 6], [6.5, 4.5], [7.4, 5.2]]]}, 4),
    "regression": ("Best line", {"kind": "regression", "points": [[1, 2], [2, 2.5], [3, 4.2], [4, 4.1], [5, 5.8]]}, 3),
    "classes": ("Two classes", {"kind": "classes", "names": ["cats", "dogs"], "a": [[1, 4], [1.5, 5], [2, 4.5]], "b": [[4, 1], [5, 1.5], [4.5, 2.2]],
                                "x": [0, 6], "y": [0, 6]}, 5),
    "number_line": ("Interval", {"kind": "number_line", "from": -3, "to": 5, "points": [{"at": 0, "name": "0"}], "interval": [-1, 3], "open": [False, True]}, 3),
    "unit_circle": ("Unit circle", {"kind": "unit_circle", "angle": 40}, 3),
    "venn": ("Sets", {"kind": "venn", "names": ["A", "B"]}, 3),
    "network": ("Network", {"kind": "network", "names": ["A", "B", "C", "D"], "edges": [["A", "B", 4], ["B", "C", 2], ["C", "D", 5], ["D", "A", 1]]}, 5),
    "triangle": ("Right triangle", {"kind": "triangle", "angles": ["\\alpha", "", "\\beta"], "sides": ["a", "b", "c"]}, 3),
    "normal_curve": ("Normal curve", {"kind": "normal_curve"}, 4),
    "vectors": ("Adding vectors", {"kind": "vectors", "a": [3, 1], "b": [1, 2]}, 5),
    "point_3d": ("A point in space", {"kind": "point_3d", "at": [2, 3, 4]}, 3),
}


def render(kind: str) -> Path:
    title, chart, steps = CHARTS[kind]
    cells = [{"id": "c", "stage": 1, "chart": chart}]
    targets = ["c"] + [f"c:{number}" for number in range(2, steps + 1)]
    events = [{"animation": index + 1, "events": [{"action": "write", "targets": [target]}]} for index, target in enumerate(targets)]
    spec = {"template": "chalkboard", "header": title, "web_data": {"title_written": True, "cells": cells}, "animations": events}
    animations = [{"index": number, "start": ANIMATION * (number - 1), "end": ANIMATION * number} for number in range(1, steps + 1)]
    timeline, report = timeline_compile_service.compile_timeline(
        VisualSpec.model_validate(spec), {"slug": f"s01-{kind}", "animations": animations, "duration": ANIMATION * steps + 0.5}, (1080, 1920), 30)
    if not report.ok:
        print(kind, "REFUSED", report.render_summary())
    timeline["videoSeed"] = "showcase"
    work = Path(tempfile.mkdtemp())
    (work / "timeline.json").write_text(json.dumps(timeline), encoding="utf-8")
    rendered = scene_render_service.render_scene(timeline_path=work / "timeline.json", scene_dir=work)
    if not rendered["ok"]:
        print(kind, "RENDER FAILED", rendered["error"])
        return work
    videos = sorted(work.rglob("*.mp4"))
    if not videos:
        print(kind, "no video")
        return work
    OUT.mkdir(exist_ok=True)
    frames = []
    for number in range(1, steps + 1):   # the board at the end of each step's animation, cropped to its middle
        frame = work / f"step{number}.png"
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", str(ANIMATION * number - 0.2), "-i", str(videos[0]), "-frames:v", "1",
                        "-vf", "crop=1080:1500:0:200,scale=400:-1", str(frame)], check=True)
        frames.append(frame)
    inputs = [arg for frame in frames for arg in ("-i", str(frame))]
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", *inputs, "-filter_complex", f"hstack=inputs={len(frames)}", str(OUT / f"{kind}.png")], check=True)
    print(kind, "->", OUT / f"{kind}.png")
    return work


for name in sys.argv[1:] or CHARTS:
    shutil.rmtree(render(name), ignore_errors=True)
