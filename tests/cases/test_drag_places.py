"""A thing whose place is written as numbers is moved by dragging it on the studio's live view: the page turns the drag into
the new numbers. Each case drags one thing by a known distance in the page and reads what the page answers."""

import json
from pathlib import Path

from support import harness
from support.page_probe import WIDE, make_case, probe

TEMPLATES = Path(__file__).resolve().parents[2] / "renderer_web" / "templates"
# `size` is what one whole step of the tool's numbers measures on the page: the grid, the recording, or one pixel
DRAG_SCRIPT = """
  const box = (selector) => document.querySelector(selector).getBoundingClientRect();
  const size = SIZE;
  const drag = (field, right, down) => window.D2V.canDrag()
    ? window.D2V.readDrag(field, {dx: right * size.width, dy: down * size.height, x: 0, y: 0}) : "no drag";
  return {moved: drag("FIELD", RIGHT, DOWN), far: drag("FIELD", FAR, FAR)};
"""

# tool, the dragged thing, the size of one step, the drag, the numbers it must give
CASES = [
    ("matrix", "items.0", '{width: box(".quadrant").width * 2, height: box(".quadrant").height * 2}', 0.1, 0.1,
     {"items.0.x": 0.3, "items.0.y": 0.7}),
    ("physics", "bodies.0", "{width: 1, height: 1}", 100, -50, {"bodies.0.x": 570, "bodies.0.y": 200}),
    ("motion", "objects.0", "{width: 1, height: 1}", 100, -50, {"objects.0.x": 600, "objects.0.y": 650}),
    ("screen_recording", "marks.0", 'box(".rec-view video")', -0.1, 0.1, {"marks.0.x": 0.64, "marks.0.y": 0.28}),
    # isometric: from the first device to the second, whose place it takes, so the two swap
    ("isometric", "tiles.0", '(() => { const [a, b] = [...document.querySelectorAll(".tile-label")]'
                             '.map((label) => label.getBoundingClientRect()); return {width: b.left + b.width / 2 - a.left '
                             '- a.width / 2, height: b.top - a.top}; })()', 1, 1,
     {"tiles.0.column": 1, "tiles.0.row": 0, "tiles.1.column": 0, "tiles.1.row": 0}),
]


def test_a_thing_dragged_on_the_picture_gets_new_numbers_defect():
    # Defect: a thing's place on these pages was changed only by typing numbers into the form. Fix: the page takes a drag and
    # answers with the new numbers, kept inside what the tool allows.
    cases = []
    for tool, field, size, right, down, _ in CASES:
        example = json.loads((TEMPLATES / f"{tool}.contract.json").read_text(encoding="utf-8"))["example"]
        events = [(event["animation"], {key: value for key, value in event.items() if key != "animation"})
                  for event in example["events"] if event["animation"] <= 3]
        script = (DRAG_SCRIPT.replace("SIZE", size).replace("FIELD", field).replace("RIGHT", str(right))
                  .replace("DOWN", str(down)).replace("FAR", "100000"))
        cases.append(make_case(tool, example["data"], events, script, time=8.7, resolution=WIDE))
    for (tool, field, _, _, _, wanted), found in zip(CASES, probe(cases)):
        if found is None:
            continue
        harness.check(f"{tool}: a drag moves the thing by what the finger moved", found["moved"] == wanted, str(found))
        far = found["far"]
        harness.check(f"{tool}: a drag far off the picture keeps the thing on it",
                      isinstance(far, dict) and all(0 <= value <= 1920 for value in far.values()), str(found))
