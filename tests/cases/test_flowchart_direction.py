"""The flowchart's "Left to right" holds in a tall video when the chart fits that way, and falls back to top to bottom only
when it does not; the state machine's drawing in a tall frame is unchanged. Each case is read from the page's own picture
(`support/page_probe.py`). Set `D2V_PAGES_UNDER_TEST` to a copy of the pages as they were to see the tests fail on them."""

import json

from support import harness
from support.page_probe import TALL, WIDE, make_case, probe

import config

BOXES_SCRIPT = """
  return [...document.querySelectorAll(".graph-label")]
    .map((element) => {const box = element.getBoundingClientRect();
      return {text: element.textContent, x: box.left + box.width / 2, y: box.top + box.height / 2, width: box.width, fontSize: parseFloat(getComputedStyle(element).fontSize)};});
"""


def _chain(count: int, direction: str = "right") -> dict:
    nodes = [{"id": f"n{index}", "label": f"Step {index + 1}"} for index in range(count)]
    edges = [{"from": f"n{index}", "to": f"n{index + 1}"} for index in range(count - 1)]

    return {"direction": direction, "nodes": nodes, "edges": edges}


def _show_all(data: dict) -> list[tuple[int, dict]]:
    targets = [node["id"] for node in data["nodes"]] + [f"{edge['from']}->{edge['to']}" for edge in data["edges"]]

    return [(1, {"action": "show", "targets": targets})]


def test_the_start_box_stays_first_when_an_arrow_closes_another_loop_defect():
    # Defect: an arrow drawn from "Create session" to "Show error" in the tool's own example made a second loop, and the layout then put
    # the start box at the bottom of the chart. Fix: a box of the shape "start" always stands in the first row.
    data = {"direction": "down",
            "nodes": [{"id": "submit", "label": "Submit", "shape": "start"}, {"id": "check", "label": "Correct?", "shape": "decision"},
                      {"id": "session", "label": "Session"}, {"id": "error", "label": "Error"}],
            "edges": [{"from": "submit", "to": "check"}, {"from": "check", "to": "session"}, {"from": "check", "to": "error"},
                      {"from": "error", "to": "submit"}, {"from": "session", "to": "error"}]}
    boxes = probe([make_case("flowchart", data, _show_all(data), BOXES_SCRIPT)])[0]
    tops = {box["text"]: round(box["y"]) for box in boxes or []}
    harness.check("the start box stands above every other box", len(tops) == 4 and all(tops["Submit"] < top for text, top in tops.items() if text != "Submit"),
                  str(tops))


def _spread(boxes: list[dict]) -> tuple[float, float]:
    """The width and the height of the area the boxes' centres cover."""

    xs = [box["x"] for box in boxes]
    ys = [box["y"] for box in boxes]

    return max(xs) - min(xs), max(ys) - min(ys)


def _read_frame_cases(data: dict, template: str = "flowchart") -> dict:
    wide, tall = probe([make_case(template, data, _show_all(data) if template == "flowchart" else [], BOXES_SCRIPT, resolution=frame)
                        for frame in (WIDE, TALL)])

    harness.check(f"the {template} page draws its boxes in both frames", bool(wide) and bool(tall), f"wide {wide}, tall {tall}")

    return {"wide": wide, "tall": tall}


def test_left_to_right_holds_in_a_tall_frame_when_the_chart_fits_defect():
    # Defect: the form offered "Left to right", but a tall video (a Short) stacked the boxes top to bottom with no word why.
    # Fix: a chart that is readable left to right in the tall frame is drawn that way.
    found = _read_frame_cases(_chain(3))
    for frame_name, boxes in found.items():
        if not boxes:
            continue
        across, down = _spread(boxes)
        harness.check(f"three boxes told left to right run sideways, {frame_name} frame", across > down, f"across {across}, down {down}")
    if found["tall"]:
        harness.check("the boxes stay inside the tall frame", all(0 < box["x"] < TALL[0] for box in found["tall"]), str(found["tall"]))
        harness.check("the words in the tall frame are at least 24 px high", all(box["fontSize"] >= 24 for box in found["tall"]), str(found["tall"]))


def test_a_chart_too_long_for_the_tall_frame_is_drawn_top_to_bottom():
    found = _read_frame_cases(_chain(10))
    boxes = found["tall"]
    if boxes:
        across, down = _spread(boxes)
        harness.check("ten boxes told left to right in a tall frame fall back to top to bottom", down > across, f"across {across}, down {down}")
    if found["wide"]:
        across, down = _spread(found["wide"])
        harness.check("the same ten boxes still run sideways in a wide frame", across > down, f"across {across}, down {down}")


def test_top_to_bottom_stays_top_to_bottom_in_both_frames():
    for frame_name, boxes in _read_frame_cases(_chain(3, "down")).items():
        if boxes:
            across, down = _spread(boxes)
            harness.check(f"boxes told top to bottom run down, {frame_name} frame", down > across, f"across {across}, down {down}")


def _machine(count: int, name: str = "State") -> tuple[dict, list[tuple[int, dict]]]:
    states = [{"id": f"s{index}", "label": f"{name} {index + 1}"} for index in range(count)]
    transitions = [{"from": f"s{index}", "to": f"s{index + 1}", "event": "go"} for index in range(count - 1)]
    targets = [state["id"] for state in states] + [f"{move['from']}->{move['to']}" for move in transitions]

    return {"direction": "right", "states": states, "transitions": transitions}, [(1, {"action": "show", "targets": targets})]


def test_a_state_machine_told_left_to_right_holds_it_in_a_tall_frame_when_it_fits_defect():
    # Defect (state_machine round 1 F12): the form offered "Left to right", but a tall video stacked the states top to bottom.
    # Fix: the state machine holds the chosen direction as the flowchart does, and falls back only when the chart does not fit.
    machine, events = _machine(3)
    tall = probe([make_case("state_machine", machine, events, BOXES_SCRIPT, resolution=TALL)])[0]
    harness.check("the state machine page draws its states", bool(tall), str(tall))
    if tall:
        across, down = _spread([box for box in tall if box["text"].startswith("State")])
        harness.check("three states told left to right run sideways in a tall frame", across > down, f"across {across}, down {down}")


WORD_HEIGHTS_SCRIPT = """
  return [...document.querySelectorAll(".graph-label, .graph-edge-label")].map((element) => {
    const range = document.createRange(); range.selectNodeContents(element); const box = range.getBoundingClientRect();
    return {text: element.textContent, x: box.left + box.width / 2, y: box.top + box.height / 2, px: box.height / 1.2};});
"""
TALL_MIN_WORD_PX = 44                          # a tall frame: a word a phone reads


def test_the_state_machines_own_example_has_words_a_phone_reads_in_a_tall_frame_defect():
    # Defect: the example, told left to right, was squeezed side by side with boxes built for a downward chain: its
    # names stood 31 px high in a Short and its events 24 px. Fix: side by side the boxes fit their words, and a chart
    # whose words would still be small is drawn top to bottom.
    example = json.loads((config.WEB_TEMPLATES_DIR / "state_machine.contract.json").read_text(encoding="utf-8"))["example"]
    events = [(event["animation"], {key: value for key, value in event.items() if key != "animation"}) for event in example["events"]]
    words = probe([make_case("state_machine", example["data"], events, WORD_HEIGHTS_SCRIPT, resolution=TALL)])[0]
    harness.check("the state machine page draws its words", bool(words), str(words))
    if words:
        harness.check(f"every word is at least {TALL_MIN_WORD_PX} px high",
                      all(word["px"] >= TALL_MIN_WORD_PX - 0.5 for word in words), str(words))


def test_a_state_machine_too_long_for_the_tall_frame_is_drawn_top_to_bottom():
    # eight states (the most a machine holds) with long names do not fit sideways in a tall frame
    machine, events = _machine(8, "Awaiting payment")
    tall = probe([make_case("state_machine", machine, events, BOXES_SCRIPT, resolution=TALL)])[0]
    harness.check("the state machine page draws eight long states", bool(tall), str(tall))
    if tall:
        across, down = _spread([box for box in tall if box["text"].startswith("Awaiting")])
        harness.check("eight long states told left to right in a tall frame fall back to top to bottom", down > across, f"across {across}, down {down}")


def test_the_flowchart_form_names_its_directions_and_its_actions_in_words():
    contract = json.loads((config.WEB_TEMPLATES_DIR / "flowchart.contract.json").read_text(encoding="utf-8"))
    direction = contract["data_schema"]["properties"]["direction"]
    harness.check("the flowchart's two directions have words", direction.get("enum_titles") == {"down": "Top to bottom", "right": "Left to right"}, direction)
    harness.check("the direction says that a long chart in a tall video is drawn top to bottom", "top to bottom" in direction.get("hint", ""), direction)
    titles = {name: action.get("menu_title", "") for name, action in contract["actions"].items()}
    harness.check("every flowchart action has a menu title in plain words", all(title and "_" not in title for title in titles.values()), str(titles))
    harness.check("the menu titles differ", len(set(titles.values())) == len(titles), str(titles))
