"""One board for each thing the chalkboard can do that has no picture yet; saves the finished board of each.

Run from the repository root: .venv/bin/python docs/chalkboard/scripts/abilities.py [board ...]
Pictures land in temp/chalkboard-gallery/abilities/<board>.png at the repository root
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

OUT = Path(__file__).resolve().parents[4] / "temp" / "chalkboard-gallery" / "abilities"
ANIMATION = 5.0
MATRIX_A = "A = \\begin{pmatrix} 1 & 2 \\\\ 3 & 4 \\end{pmatrix}"
MATRIX_B = "B = \\begin{pmatrix} 5 & 6 \\\\ 7 & 8 \\end{pmatrix}"
BOARDS = {   # board: (title, data, events as one list of (action, targets) per animation)
    "words": ("Words", {"cells": [{"id": "ich", "text": "ich", "note": "I", "frame": "box", "stage": 1},
                                  {"id": "du", "text": "du", "note": "you", "frame": "box", "stage": 1, "colour": "pink"},
                                  {"id": "wir", "text": "wir", "note": "we", "frame": "circle", "colour": "yellow", "stage": 2}],
                        "sentences": [{"id": "rule", "text": "ich + du = wir", "underline": "pink"}]},
              [[("write", ["ich", "du"])], [("write", ["wir"])], [("write", ["rule"])]]),
    "pointing": ("Pointing", {"cells": [{"id": "x", "math": "x^{2} + 2x + 1", "stage": 1, "mark": "yellow"},
                                        {"id": "f", "math": "(x + 1)^{2}", "stage": 2, "mark": "pink"}],
                              "sentences": [{"id": "s", "text": "a perfect square", "mark": "blue", "mark_word": "square"}]},
                 [[("write", ["x"])], [("write", ["f"]), ("mark", ["x"])], [("write", ["s"]), ("mark", ["f"])], [("mark", ["s"])]]),
    "arrows": ("Arrows", {"cells": [{"id": "rain", "text": "rain", "frame": "box", "stage": 1},
                                    {"id": "wet", "text": "wet street", "frame": "box", "stage": 2},
                                    {"id": "slip", "text": "slip", "frame": "circle", "colour": "pink", "stage": 3}],
                          "arrows": [{"from": "rain", "to": "wet"}, {"from": "wet", "to": "slip", "colour": "pink"}]},
               [[("write", ["rain"])], [("write", ["wet"]), ("arrow", ["rain->wet"])], [("write", ["slip"]), ("arrow", ["wet->slip"])]]),
    "matrix_arrows": ("Row times column", {"cells": [{"id": "A", "math": MATRIX_A, "stage": 1}, {"id": "B", "math": MATRIX_B, "stage": 1},
                                                     {"id": "c", "math": "1 \\cdot 5 + 2 \\cdot 7 = 19", "stage": 2}],
                                           "arrows": [{"from": "A:row 1", "to": "A:row 1"}, {"from": "B:column 1", "to": "B:column 1", "colour": "pink"}]},
                      [[("write", ["A", "B"])], [("arrow", ["A:row 1->A:row 1"])], [("arrow", ["B:column 1->B:column 1"])], [("write", ["c"])]]),
    "free_pieces": ("Free drawing", {"cells": [{"id": "p", "stage": 1, "plot": {
        "axes": "none", "x": [-0.5, 7], "y": [-0.5, 6.5], "equal": True,
        "lines": [{"through": [[0, 0], [3, 0]]}, {"through": [[0, 0], [2.1, 2.1]]}, {"through": [[0, 4], [3, 4], [3, 6], [0, 6], [0, 4]], "step": 4}],
        "angles": [{"at": [0, 0], "from": [3, 0], "to": [2.1, 2.1], "name": "45^{\\circ}", "colour": "yellow", "step": 2}],
        "circles": [{"centre": [5.5, 4.8], "radius": 1, "colour": "blue", "step": 3}],
        "arcs": [{"centre": [5, 0.3], "radius": 1.4, "from": 0, "to": 120, "sector": True, "name": "120^{\\circ}", "colour": "pink", "step": 3}],
        "areas": [{"through": [[0, 4], [3, 4], [3, 6], [0, 6]], "colour": "soft", "step": 4}],
        "texts": [{"at": [1.5, 3.4], "text": "A = 6", "colour": "yellow", "step": 4}]}}]},
        [[("write", ["p"])], [("write", ["p:2"])], [("write", ["p:3"])], [("write", ["p:4"])]]),
}


def render(board: str) -> Path:
    title, data, animations_events = BOARDS[board]
    data = {"title_written": True, **data}
    spec = {"template": "chalkboard", "header": title, "web_data": data,
            "animations": [{"animation": number, "events": [{"action": action, "targets": targets} for action, targets in events]}
                      for number, events in enumerate(animations_events, start=1)]}
    count = len(animations_events)
    animations = [{"index": number, "start": ANIMATION * (number - 1), "end": ANIMATION * number} for number in range(1, count + 1)]
    timeline, report = timeline_compile_service.compile_timeline(
        VisualSpec.model_validate(spec), {"slug": f"s01-{board}", "animations": animations, "duration": ANIMATION * count + 0.5}, (1080, 1920), 30)
    if not report.ok:
        print(board, "REFUSED", report.render_summary(), flush=True)
    timeline["videoSeed"] = "showcase"
    work = Path(tempfile.mkdtemp())
    (work / "timeline.json").write_text(json.dumps(timeline), encoding="utf-8")
    rendered = scene_render_service.render_scene(timeline_path=work / "timeline.json", scene_dir=work)
    if not rendered["ok"]:
        print(board, "RENDER FAILED", rendered["error"], flush=True)
        return work
    videos = sorted(work.rglob("*.mp4"))
    OUT.mkdir(exist_ok=True)
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", str(ANIMATION * count - 0.2), "-i", str(videos[0]), "-frames:v", "1",
                    str(OUT / f"{board}.png")], check=True)
    print(board, "->", OUT / f"{board}.png", flush=True)
    return work


for name in sys.argv[1:] or BOARDS:
    shutil.rmtree(render(name), ignore_errors=True)
