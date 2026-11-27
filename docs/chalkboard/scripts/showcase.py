"""Write hard formulas on the chalkboard, one board per group, and save each finished board as a picture.

Run from the repository root: .venv/bin/python docs/chalkboard/scripts/showcase.py [group ...]
Pictures land in temp/chalkboard-gallery/showcase/<group>.png at the repository root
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

OUT = Path(__file__).resolve().parents[4] / "temp" / "chalkboard-gallery" / "showcase"
ANIMATION = 8.0                                   # seconds an animation: a diagram takes longer than a formula
GROUPS = {
    "powers": ("Powers and e", [r"e^{\frac{1}{2}x} \cdot x^{2}", r"e^{i\pi} + 1 = 0", r"x^{2^{n}} = x^{(2^{n})}", r"a_{n+1} = a_{n} \cdot q"]),
    "fractions": ("Fractions and roots", [r"\frac{\frac{1}{2}}{1 + \frac{1}{x}}", r"\sqrt{\sqrt{x} + 1}", r"\sqrt[n]{a^{m}} = a^{\frac{m}{n}}",
                                          r"x = \frac{-b \pm \sqrt{b^{2} - 4ac}}{2a}"]),
    "calculus": ("Calculus", [r"\int_{0}^{\infty} e^{-x^{2}} \, dx = \frac{\sqrt{\pi}}{2}", r"\lim_{n \to \infty} \left(1 + \frac{1}{n}\right)^{n} = e",
                              r"\frac{d}{dx} \sin x = \cos x", r"\frac{\partial f}{\partial x} = 2x"]),
    "sums": ("Sums and products", [r"\sum_{k=0}^{n} \binom{n}{k} x^{k}", r"\prod_{i=1}^{n} i = n!", r"\sin^{2} x + \cos^{2} x = 1",
                                    r"\log_{2} 8 = 3"]),
    "sets": ("Sets and logic", [r"x \in \mathbb{R}", r"A \cup B \subset C", r"\forall x \exists y : y > x", r"p \Rightarrow q \iff \neg q \Rightarrow \neg p"]),
    "vectors": ("Vectors and more", [r"|x - 1| < \epsilon", r"\vec{v} \cdot \vec{w} = \|v\| \|w\| \cos \theta", r"\det \begin{vmatrix} a & b \\ c & d \end{vmatrix} = ad - bc",
                                     r"f(x) = \begin{cases} x & x \ge 0 \\ -x & x < 0 \end{cases}"]),
    # diagrams: a cell holds a `plot` (a dict) instead of a formula
    "points": ("Points and lines", [{"plot": {"x": [-1, 6], "y": [-1, 5],
                                              "points": [{"at": [1, 1], "name": "A"}, {"at": [5, 1], "name": "B"}, {"at": [3, 4], "name": "C"}],
                                              "lines": [{"through": ["A", "B", "C", "A"], "colour": "yellow"}]}},
                                    r"A = (1, 1)"]),
    "scatter": ("Clustering", [{"plot": {"labels": ["height", "weight"], "x": [0, 10], "y": [0, 10],
                                         "points": [{"at": a, "group": g} for g, base in (("1", (2, 2)), ("2", (7, 3)), ("3", (5, 8)))
                                                    for a in ([base[0] - 0.8, base[1] - 0.5], [base[0] + 0.4, base[1] - 0.9], [base[0], base[1]],
                                                              [base[0] + 0.9, base[1] + 0.4], [base[0] - 0.5, base[1] + 0.7], [base[0] + 0.3, base[1] + 0.9])],
                                         "clusters": [{"group": "1", "colour": "yellow", "name": "A"}, {"group": "2", "colour": "pink", "name": "B"},
                                                      {"group": "3", "colour": "blue", "name": "C"}]}}]),
    "curve": ("A function", [{"plot": {"x": [-3, 3], "y": [-1, 9], "ticks": True,
                                       "curves": [{"through": [[x / 2, (x / 2) ** 2] for x in range(-6, 7)], "name": "y = x^{2}", "colour": "yellow"}],
                                       "points": [{"at": [2, 4], "name": "P", "colour": "pink"}],
                                       "lines": [{"through": [[0.5, -1], [3, 9]], "colour": "blue"}]}}]),
    "space": ("Space", [{"plot": {"axes": "3d", "x": [0, 5], "y": [0, 5], "z": [0, 5],
                                  "points": [{"at": [2, 3, 4], "name": "P", "colour": "yellow"}],
                                  "lines": [{"through": [[0, 0, 0], "P"], "arrow": True, "colour": "pink"}]}},
                        r"\vec{OP} = (2, 3, 4)"]),
}


def render(group: str) -> Path:
    title, formulas = GROUPS[group]
    cells = [{"id": f"f{index}", "stage": index + 1, **({"math": math} if isinstance(math, str) else math)} for index, math in enumerate(formulas)]
    events = [{"animation": index + 1, "events": [{"action": "write", "targets": [cell["id"]]}]} for index, cell in enumerate(cells)]
    spec = {"template": "chalkboard", "header": title, "web_data": {"title_written": True, "cells": cells}, "animations": events}
    animations = [{"index": number, "start": ANIMATION * (number - 1), "end": ANIMATION * number} for number in range(1, len(events) + 1)]
    timeline, report = timeline_compile_service.compile_timeline(
        VisualSpec.model_validate(spec), {"slug": f"s01-{group}", "animations": animations, "duration": ANIMATION * len(events) + 0.5}, (1080, 1920), 30)
    if not report.ok:
        print(group, "REFUSED", report.render_summary())
    timeline["videoSeed"] = "showcase"
    work = Path(tempfile.mkdtemp())
    (work / "timeline.json").write_text(json.dumps(timeline), encoding="utf-8")
    rendered = scene_render_service.render_scene(timeline_path=work / "timeline.json", scene_dir=work)
    if not rendered["ok"]:
        print(group, "RENDER FAILED", rendered["error"])
        return work
    videos = sorted(work.rglob("*.mp4"))
    OUT.mkdir(exist_ok=True)
    if videos:
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", str(ANIMATION * len(events) - 0.2), "-i", str(videos[0]), "-frames:v", "1",
                        str(OUT / f"{group}.png")], check=True)
        print(group, "->", OUT / f"{group}.png")
    else:
        print(group, "no video; files:", [p.name for p in work.iterdir()])
    return work


for name in sys.argv[1:] or GROUPS:
    shutil.rmtree(render(name), ignore_errors=True)
