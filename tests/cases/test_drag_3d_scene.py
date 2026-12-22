"""A person or thing of the 3D scene is moved by dragging its name: its start place, or, once it has walked, the place it
walked to."""

import json
from pathlib import Path

from support import harness
from support.page_probe import make_case, probe

CONTRACT = Path(__file__).resolve().parents[2] / "renderer_web" / "templates" / "scene_3d.contract.json"
DRAG_SCRIPT = """
  if (!window.D2V.canDrag()) return "no drag";
  return {still: window.D2V.readDrag("FIELD", {dx: 0, dy: 0}), right: window.D2V.readDrag("FIELD", {dx: 150, dy: 0}),
          far: window.D2V.readDrag("FIELD", {dx: 100000, dy: 100000})};
"""


PULL_SCRIPT = """
  const left = () => document.querySelector('.name-label[data-field="people.0"]').getBoundingClientRect().left;
  const move = {dx: 150, dy: 0};
  const start = left();
  const values = window.D2V.readDrag("people.0", move);
  const isDrawn = window.D2V.drawDrag("people.0", values);
  const pulled = left();
  const again = window.D2V.readDrag("people.0", move);
  window.D2V.drawDrag("people.0", null);
  return {values, isDrawn, again, shift: pulled - start, back: left() - start};
"""


def test_a_person_stands_at_the_new_place_while_pulled_defect():
    # Defect: only the name followed the mouse, and the person jumped to the new place after the let-go.
    # Fix: the page draws the person there while the pull goes on, from the camera it had, and back where the pull changes nothing.
    example = json.loads(CONTRACT.read_text(encoding="utf-8"))["example"]
    events = [(event["animation"], {key: value for key, value in event.items() if key != "animation"})
              for event in example["events"] if event["animation"] <= 3]
    [found] = probe([make_case("scene_3d", example["data"], events, PULL_SCRIPT, time=0.1)])
    if found is None:
        return
    harness.check("the page draws the pull itself", found["isDrawn"] is True, str(found))
    harness.check("the person goes along with the pointer", abs(found["shift"] - 150) < 15, str(found))
    harness.check("what is drawn does not change what the pull gives", found["again"] == found["values"], str(found))
    harness.check("the person stands where they stood once the pull changes nothing", abs(found["back"]) < 1, str(found))


def test_a_person_dragged_by_the_name_gets_a_new_place_defect():
    # Defect: a person's or thing's place was typed in metres. Fix: dragging the name on the picture writes it.
    example = json.loads(CONTRACT.read_text(encoding="utf-8"))["example"]
    events = [(event["animation"], {key: value for key, value in event.items() if key != "animation"})
              for event in example["events"] if event["animation"] <= 3]
    # Lena stands where she started; Omar, at the scene's end, where the walk (the second move) took him
    cases = [make_case("scene_3d", example["data"], events, DRAG_SCRIPT.replace("FIELD", field), time=time)
             for field, time in (("people.0", 0.1), ("people.1", 8.7))]
    stayed, walked = probe(cases)
    if stayed is not None:
        moved = stayed != "no drag" and stayed["right"]
        harness.check("a drag to the right moves her to the right on the floor",
                      bool(moved) and moved["people.0.x"] > 2 and abs(moved["people.0.z"] - 1) <= 1, str(stayed))
        harness.check("no movement changes nothing", stayed != "no drag" and stayed["still"] is None, str(stayed))
        far = stayed != "no drag" and stayed["far"]
        harness.check("a drag far off keeps the place inside the tool's limits",
                      far is None or (-20 <= far["people.0.x"] <= 20 and -10 <= far["people.0.z"] <= 6), str(stayed))
    if walked is not None:
        moved = walked != "no drag" and walked["right"]
        harness.check("a person who has walked is moved at the walk's end, not at the start",
                      bool(moved) and list(moved) == ["moves.1.to"] and moved["moves.1.to"] != [-1, 1.5], str(walked))
