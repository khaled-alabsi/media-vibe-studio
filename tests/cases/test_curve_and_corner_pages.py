"""What the plot of curves (`function_plot`) and the four corners (`matrix`) draw and mark for the studio: a bell curve given by its middle and its
width is pulled by its middle, a shaded part by its edges, a corner is picked by its whole ground and takes a new item, and the names of items
near each other never lie on each other. Set `D2V_PAGES_UNDER_TEST` to a copy of the pages as they were to see each test fail on them."""

from support import harness
from support.page_probe import TALL, WIDE, make_case, probe

FRAMES = (("wide", WIDE), ("tall", TALL))

BELL = {"x_range": [0, 100], "grid": False, "curves": [{"id": "bell", "label": "people", "bell": {"middle": 50, "width": 15, "total": 100}}]}
BELL_EVENTS = [(1, {"action": "draw", "targets": ["bell"]}), (1, {"action": "formula", "targets": ["bell"]}), (2, {"action": "area", "targets": ["bell", 35, 65]})]

# a place of the plot, by its numbers on the horizontal axis
PLOT = """
  const box = document.querySelector("#fp-clip rect").getBoundingClientRect();
  const [plotLeft, plotWidth] = [Number(document.querySelector("#fp-clip rect").getAttribute("x")), Number(document.querySelector("#fp-clip rect").getAttribute("width"))];
  const svg = document.querySelector("svg");
  const matrix = svg.getScreenCTM();
  const at = (x) => { const point = new DOMPoint(plotLeft + x / 100 * plotWidth, Number(document.querySelector("#fp-clip rect").getAttribute("y")) + 60).matrixTransform(matrix);
                      return {x: point.x, y: point.y}; };
  const pull = (field, from, to) => { const [start, end] = [at(from), at(to)];
                                      return window.D2V.readDrag(field, {...end, dx: end.x - start.x, dy: end.y - start.y}); };
"""

BELL_SCRIPT = PLOT + """
  const partOf = (path) => [...document.querySelectorAll(`[data-field-text='${path}']`)].map((one) => one.textContent.trim());
  const area = [...document.querySelectorAll(".fp-tag")].map((one) => one.textContent.replace(/\\s+/g, " ")).find((words) => words.startsWith("Area"));
  return {
    middle: partOf("curves.0.bell.middle"), width: partOf("curves.0.bell.width"), area, lowest: document.querySelector(".fp-ytick")?.textContent,
    curve: pull("curves.0", 50, 62), past: pull("curves.0", 50, 99), canPull: window.D2V.canDragField("curves.0"),
  };
"""

AREA_SCRIPT = PLOT + """
  const field = "animations.1.events.0";
  return {right: pull(field, 64, 80), left: pull(field, 36, 20), all: pull(field, 50, 60), over: pull(field, 64, 20), canPull: window.D2V.canDragField(field)};
"""


CORNERS = {"x_axis": {"name": "Effort", "low": "Small", "high": "Large"}, "y_axis": {"name": "Value", "low": "Low", "high": "High"},
           "quadrants": {"top_left": "Quick wins", "top_right": "Big bets", "bottom_left": "Fill-ins", "bottom_right": "Money pits"}}
CORNER_EVENTS = [(1, {"action": "show"}), (2, {"action": "place"})]

GROUND_SCRIPT = """
  const marked = [...document.querySelectorAll(".quadrant")].map((box) => [box.getAttribute("data-field"), box.getAttribute("data-field-ground")]);
  const box = document.querySelector("[data-field='quadrants.bottom_right'].quadrant").getBoundingClientRect();
  const make = (across, down) => { const made = window.D2V.readEmptyPlace?.({x: box.left + box.width * across, y: box.top + box.height * down});
                                   return made ? {values: made.values, picks: made.picks, label: made.label} : null; };
  return {marked, made: make(0.5, 0.5), outside: make(1.5, 0.5)};
"""

# every item's dot and words, and the four corners, as boxes on the screen
BOXES = """
  const boxOf = (element) => { const {left, top, right, bottom} = element.getBoundingClientRect(); return {left, top, right, bottom}; };
  const grid = [...document.querySelectorAll(".quadrant")].map(boxOf);
  const itemList = [...document.querySelectorAll(".item")].map((item) => ({dot: boxOf(item.querySelector(".dot")), words: boxOf(item.querySelector(".item-text")),
    lines: Math.round(item.querySelector(".item-text").getBoundingClientRect().height / (parseFloat(getComputedStyle(item.querySelector(".item-text")).lineHeight) || 1e9))}));
  const nameList = [...document.querySelectorAll(".quadrant-name")].map(boxOf);
"""

LABEL_SCRIPT = BOXES + "return {itemList, nameList, left: grid[0].left, right: grid[1].right, top: grid[0].top, bottom: grid[2].bottom, frame: [innerWidth, innerHeight]};"

DROP_SCRIPT = BOXES + """
  const [first, second] = itemList.map(({dot}) => dot);
  const size = {x: grid[1].right - grid[0].left, y: grid[2].bottom - grid[0].top};
  const dropped = window.D2V.readDrag("items.1", {dx: first.left - second.left, dy: first.top - second.top, x: first.left, y: first.top});
  return {dropped, size, dot: first.right - first.left};
"""


def _is_over(first: dict, second: dict) -> bool:
    """Tell me whether two boxes share more than a pixel."""

    return min(first["right"], second["right"]) - max(first["left"], second["left"]) > 1 and min(first["bottom"], second["bottom"]) - max(first["top"], second["top"]) > 1


def _probe_frames(template: str, data: dict, events: list, script: str) -> list[tuple[str, dict]]:
    """Give me, for the wide and the tall frame, what the script reads on the page."""

    case_list = [make_case(template, data, events, script, resolution=frame) for _, frame in FRAMES]

    return [(name, found) for (name, _), found in zip(FRAMES, probe(case_list)) if found]


def test_a_bell_curve_is_given_by_its_middle_and_width_and_pulled_defect():
    # Defect: the middle and the width of a bell curve stood only inside a formula, in three places, and a pull of the curve did nothing.
    # Fix: they are numbers of their own, written and marked beside the curve; a pull of the curve moves its middle.
    found_list = _probe_frames("function_plot", BELL, BELL_EVENTS, BELL_SCRIPT)
    harness.check("the bell curve draws in both frames", len(found_list) == 2, str(found_list))
    for frame_name, found in found_list:
        harness.check(f"its middle and its width are written, each with its own box, {frame_name}", (found["middle"], found["width"]) == (["50"], ["15"]), str(found))
        harness.check(f"68 of 100 lie within one width of the middle, {frame_name}", (found["area"] or "").startswith("Area = 68.2"), str(found["area"]))
        harness.check(f"the curve is pulled to a new middle, {frame_name}",
                      found["canPull"] is True and found["curve"] == {"curves.0.bell.middle": 62, "note": "The middle is 62"}, str(found["curve"]))


def test_a_shaded_part_of_a_plot_is_pulled_by_an_edge_or_whole_defect():
    # Defect: a pull of the shading under a curve said "double-click it to type another", and a double-click did nothing.
    # Fix: the edge under the pointer takes the number under the drop, a pull of the middle moves both.
    expected = {"right": ([35, 80], "35 to 80"), "left": ([20, 65], "20 to 65"), "all": ([45, 75], "45 to 75"), "over": ([20, 35], "20 to 35")}
    for frame_name, found in _probe_frames("function_plot", BELL, BELL_EVENTS, AREA_SCRIPT):
        harness.check(f"the shading can be pulled, {frame_name}", found["canPull"] is True, str(found))
        for name, (ends, words) in expected.items():
            wanted = {"animations.1.events.0.targets": ["bell", *ends], "note": f"The shading goes from {words}"}
            harness.check(f"the pull “{name}” writes its ends, {frame_name}", found[name] == wanted, f"{found[name]} against {wanted}")


def test_a_corner_is_picked_by_its_whole_ground_and_takes_a_new_item_defect():
    # Defect: a tap on the body of a corner did nothing, and an item was added only by the form.
    # Fix: the whole ground of a corner is marked, and a double-click on it puts an item there.
    data = {**CORNERS, "items": [{"id": "item", "text": "Add a cache", "x": 0.2, "y": 0.8}]}
    found_list = _probe_frames("matrix", data, CORNER_EVENTS, GROUND_SCRIPT)
    harness.check("the four corners draw in both frames", len(found_list) == 2, str(found_list))
    for frame_name, found in found_list:
        wanted = [[f"quadrants.{name}", "yes"] for name in ("top_left", "top_right", "bottom_left", "bottom_right")]
        harness.check(f"each corner's ground is marked as a ground, {frame_name}", found["marked"] == wanted, str(found["marked"]))
        item = {"id": "item2", "text": "New", "x": 0.75, "y": 0.25}
        harness.check(f"a new item stands where the ground was clicked, {frame_name}",
                      found["made"] == {"values": {"items.1": item}, "picks": "items.1", "label": "New item in Money pits"}, str(found["made"]))
        harness.check(f"nothing is put outside the table, {frame_name}", found["outside"] is None, str(found["outside"]))
    bare = _probe_frames("matrix", {key: value for key, value in CORNERS.items() if key != "quadrants"}, CORNER_EVENTS[:1], GROUND_SCRIPT)
    for frame_name, found in bare:
        made = found["made"] or {}
        harness.check(f"the first item of a table with none makes the list, {frame_name}", made.get("values") == {"items": [{**item, "id": "item"}]}, str(made))
        harness.check(f"a corner with no name is called by its place, {frame_name}", made.get("label") == "New item in the bottom right corner", str(made))


def test_the_words_of_items_near_each_other_never_lie_on_each_other_defect():
    # Defect: two items side by side, or one over the other, wrote their names letters on letters, and a name of 28 letters did not fit.
    # Fix: a name takes a free side of its dot, on two lines when it is long, inside the table.
    group = [{"id": "a", "text": "Add a cache", "x": 0.7, "y": 0.75}, {"id": "b", "text": "New sign-up page", "x": 0.75, "y": 0.75},
             {"id": "c", "text": "Weekly report", "x": 0.73, "y": 0.68}, {"id": "d", "text": "Rewrite the whole front page", "x": 0.2, "y": 0.2},
             {"id": "e", "text": "Call the bank", "x": 0.2, "y": 0.27}]
    for frame_name, found in _probe_frames("matrix", {**CORNERS, "items": group}, CORNER_EVENTS, LABEL_SCRIPT):
        box_list = [(f"{item['id']} {part}", drawn[part]) for item, drawn in zip(group, found["itemList"]) for part in ("dot", "words")]
        box_list += [(f"corner name {place}", box) for place, box in enumerate(found["nameList"])]
        over_list = [(first, second) for at, (first, first_box) in enumerate(box_list) for second, second_box in box_list[at + 1:] if _is_over(first_box, second_box)]
        harness.check(f"no words and no dot lie on another, {frame_name}", over_list == [], str(over_list))
        out_list = [name for name, box in box_list if box["left"] < found["left"] - 1 or box["right"] > found["right"] + 1 or box["top"] < found["top"] - 1 or box["bottom"] > found["bottom"] + 1]
        harness.check(f"every name stays inside the table, {frame_name}", out_list == [], str(out_list))
        line_list = [item["lines"] for item in found["itemList"]]
        harness.check(f"a name of 28 letters stands on two lines, {frame_name}", line_list[3] == 2, str(found["itemList"]))
        harness.check(f"a short name stands on one line where there is room, {frame_name}", frame_name == "tall" or line_list[2] == 1, str(found["itemList"]))


def test_an_item_dropped_on_another_stands_beside_it_defect():
    # Defect: an item dropped on another one hid it. Fix: it stands beside the one that is there.
    data = {**CORNERS, "items": [{"id": "a", "text": "Add a cache", "x": 0.3, "y": 0.7}, {"id": "b", "text": "Rewrite", "x": 0.7, "y": 0.3}]}
    for frame_name, found in _probe_frames("matrix", data, CORNER_EVENTS, DROP_SCRIPT):
        dropped = found["dropped"]
        away = ((dropped["items.1.x"] - 0.3) * found["size"]["x"]) ** 2 + ((dropped["items.1.y"] - 0.7) * found["size"]["y"]) ** 2
        harness.check(f"the dots stand clear of each other, {frame_name}", found["dot"] < away ** 0.5 < 6 * found["dot"], str(found))
        harness.check(f"the note says why, {frame_name}", dropped.get("note") == "It stands beside Add a cache", str(dropped))


def test_the_four_corners_take_the_width_of_a_wide_video_defect():
    # Defect: the table took 318 of 780 px of a wide picture. Fix: its columns take the width the frame has.
    found = probe([make_case("matrix", {**CORNERS, "items": []}, CORNER_EVENTS[:1], LABEL_SCRIPT, resolution=WIDE)])[0]
    if found:
        share = (found["right"] - found["left"]) / found["frame"][0]
        harness.check("the table is at least 70% of a wide frame", share >= 0.7, f"{share:.2f}")
