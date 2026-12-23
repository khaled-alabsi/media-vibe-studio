"""A thing whose place is written as numbers is moved by dragging it on the studio's live view: the page turns the drag into
the new numbers. Each case drags one thing by a known distance in the page and reads what the page answers."""

import json
from pathlib import Path

from support import harness
from support.page_probe import TALL, WIDE, make_case, probe

TEMPLATES = Path(__file__).resolve().parents[2] / "renderer_web" / "templates"
# `size` is what one whole step of the tool's numbers measures on the page: the grid, the recording, or one pixel
DRAG_SCRIPT = """
  const box = (selector) => document.querySelector(selector).getBoundingClientRect();
  const size = SIZE;
  const drag = (field, right, down) => window.D2V.canDrag()
    ? window.D2V.readDrag(field, {dx: right * size.width, dy: down * size.height, x: 0, y: 0}) : "no drag";
  return {moved: drag("FIELD", RIGHT, DOWN), far: drag("FIELD", FAR, FAR)};
"""

ISOMETRIC_STEP = ('(() => { const [a, b] = [...document.querySelectorAll(".tile-label")].map((label) => label.getBoundingClientRect());'
                  'return {width: b.left + b.width / 2 - a.left - a.width / 2, height: b.top - a.top}; })()')
# tool, the dragged thing, the size of one step, the drag, the numbers it must give
CASES = [
    ("matrix", "items.0", '{width: box(".quadrant").width * 2, height: box(".quadrant").height * 2}', 0.1, 0.1,
     {"items.0.x": 0.3, "items.0.y": 0.7}),
    ("physics", "bodies.0", "{width: 1, height: 1}", 100, -50, {"bodies.0.x": 570, "bodies.0.y": 200}),
    ("motion", "objects.0", "{width: 1, height: 1}", 100, -50, {"objects.0.x": 600, "objects.0.y": 650}),
    ("screen_recording", "marks.0", 'box(".rec-view video")', -0.1, 0.1, {"marks.0.x": 0.64, "marks.0.y": 0.28}),
    # isometric: one column to the left of the second device and one row down is a free place; the size is the way between the two
    ("isometric", "tiles.0", ISOMETRIC_STEP, -1, 1, {"tiles.0.column": 0, "tiles.0.row": 1, "tiles.1.column": 1, "tiles.1.row": 0}),
]


# the tool, its extra events, the thing dragged 100 px to the right, and what the page must answer once the thing was moved
LATER_CASES = [
    ("matrix", [{"animation": 3, "action": "move", "targets": ["cache", 0.7, 0.3]}], "items.0", ["animations.2.events.1.targets"]),
    ("motion", [], "objects.1", ["moves.2.to"]),
    ("physics", [], "bodies.0", ["bodies.0.x", "bodies.0.y", "show_animation"]),
]


# The thing the tool is about, pulled where it stands. Each row: the tool, what the case shows, the content (None for the example's),
# the events (None for the example's), and a script that gives the pull as [field, from, to] in the page's own pixels; `at` turns a share of
# a turn (clockwise from the top) and a distance into a point round a centre. The last part is what the page must answer.
PULL_SCRIPT = """
  const box = (selector, place = 0) => document.querySelectorAll(selector)[place].getBoundingClientRect();
  const middle = (rect) => ({x: rect.left + rect.width / 2, y: rect.top + rect.height / 2});
  const at = (centre, share, distance) => ({x: centre.x + distance * Math.sin(share * 2 * Math.PI), y: centre.y - distance * Math.cos(share * 2 * Math.PI)});
  const markOf = (point) => { for (const element of document.elementsFromPoint(point.x, point.y)) {
    const marked = element.closest("[data-field]"); if (marked) { return marked.getAttribute("data-field"); } } return ""; };
  const [from, to] = (() => {PULL})();
  const field = markOf(from);
  const move = {dx: to.x - from.x, dy: to.y - from.y, x: to.x, y: to.y};
  const values = window.D2V.canDragField(field) ? window.D2V.readDrag(field, move) : "not pulled";
  const isDrawn = values && values !== "not pulled" ? window.D2V.drawDrag(field, values) : false;
  // the pull is read again once it is drawn, as the studio does at each step and at the let-go: what is drawn must not change the answer
  const again = window.D2V.canDragField(field) ? window.D2V.readDrag(field, move) : "not pulled";
  return {field, values, again, isDrawn};
"""
GAUGE_CENTRE = "const c = {x: 960, y: 600}; const share = (value) => (value - 50) / 100 * 0.75;"
CLOCK_CENTRE = "const c = {x: 960, y: 560};"
CLOCK_DATA = {"mode": "clock", "start": "09:00"}
CLOCK_EVENTS = [(1, {"action": "show"}), (2, {"action": "run", "targets": ["10:15"]})]
BAR_DATA = {"kind": "bars", "min": 0, "max": 100, "unit": "%", "bars": [{"id": "gpu", "label": "GPU"}, {"id": "cpu", "label": "CPU"}]}
BAR_EVENTS = [(1, {"action": "show"}), (2, {"action": "set", "targets": ["gpu", 40]})]
DUEL_DATA = {"left": {"name": "Tea"}, "right": {"name": "Coffee"}, "rows": [{"id": "build", "label": "Cups", "left_value": 30, "right_value": 40}]}
PLANE_CENTRE = "const s = window.TP.state(); const p = (x, y) => ({x: s.origin[0] + x * s.scale, y: s.origin[1] - y * s.scale});"
RAMP_EVENTS = [(1, {"action": "highlight", "targets": ["ball"]})]
CARD_PULL = ('const c = box("[data-field=\\"CARD\\"]"); const t = box(".bm-column", COLUMN);'
             "return [{x: c.left + 20, y: c.top + 20}, {x: t.left + 60, y: t.top + 200}];")
PIECE_PULL = ('const p = box("[data-field=\\"pieces.0\\"]"); const s = box("circle[data-field=\\"stops.STOP\\"]");'
              "return [middle(p), {x: middle(s).x + 15, y: middle(s).y - 60}];")
SPOT_PULL = ('const b = box("[data-field=\\"spots.1\\"]"); const photo = window.STATE.photoRect;'
             "return [middle(b), {x: middle(b).x + 0.1 * photo.width, y: middle(b).y}];")
# where no face was found the page leaves "It is a face" to the person, so the light's photo has a found one
FOUND_FACE_CASE = "the light taken off a face the program found"
FACE_PLACE = {"x": 0.395, "y": 0.16, "w": 0.115, "h": 0.21}
ISOMETRIC_ONTO_THE_OTHER = ('const a = middle(box("[data-field=\\"tiles.0\\"].tile-label")); const b = middle(box("[data-field=\\"tiles.1\\"].tile-label"));'
                            "return [{x: a.x, y: a.y - 170}, {x: b.x, y: b.y - 170}];")
MEMORY_DATA = {"frames": [{"id": "main", "name": "main", "slots": [{"id": "count", "name": "count", "value": 3}]}],
               "objects": [{"id": "u1", "text": "Ana"}, {"id": "u2", "text": "Bo"}]}
CELL_PULL = 'return [middle(box(".hs-cell", FROM)), middle(box(".hs-cell", TO))];'
PC_HALF_SHARE = {"parts.0.place.0.gb": 5.5}
CART_PULL = 'return [middle(box(".cart-name")), middle(box(\'[data-field="blocks.BLOCK"]\'))];'
PC_EMPTY = {"model": {"id": "qwen", "title": "Qwen4", "note": "9.5 GB"}, "blocks": [{"id": "gpu1", "title": "RTX", "kind": "card", "gb": 16}]}
SLOT_ONTO_OBJECT ='return [middle(box(".slot")), middle(box(".object"))];'
PULLS = [
    ("gauge", "the needle", None, None, GAUGE_CENTRE + "return [at(c, share(92), 200), at(c, share(40), 300)];",
     {"animations.1.events.0.targets.0": 40}),
    ("gauge", "the border of two zones", None, None, GAUGE_CENTRE + "return [at(c, share(59), 380), at(c, share(70), 380)];", {"zones.0.to": 70}),
    ("gauge", "a border pulled past the next zone", None, None, GAUGE_CENTRE + "return [at(c, share(59), 380), at(c, share(95), 380)];", {"zones.0.to": 84}),
    ("gauge", "a bar's end", BAR_DATA, BAR_EVENTS,
     'const b = document.querySelector("[data-field=\\"bars.0\\"]:not(.bar-label)").getBoundingClientRect();'
     "return [{x: b.left + b.width * 0.4 - 6, y: b.top + 20}, {x: b.left + b.width * 0.7 - 6, y: b.top + 24}];",
     {"animations.1.events.0.targets.1": 70}),
    ("clock", "the minute hand", CLOCK_DATA, CLOCK_EVENTS, CLOCK_CENTRE + "return [at(c, 0.25, 200), at(c, 0.75, 200)];",
     {"animations.1.events.0.targets.0": "10:45"}),
    ("clock", "the hour hand", CLOCK_DATA, CLOCK_EVENTS, CLOCK_CENTRE + "return [at(c, 10.25 / 12, 100), at(c, 4.25 / 12, 100)];",
     {"animations.1.events.0.targets.0": "04:15"}),
    ("clock", "the hour hand before it runs", CLOCK_DATA, [(1, {"action": "show"})], CLOCK_CENTRE + "return [at(c, 9 / 12, 100), at(c, 7 / 12, 100)];",
     {"start": "07:00"}),
    ("clock", "the ring of a countdown", None, None, CLOCK_CENTRE + "return [at(c, 0.02, 270), at(c, 0.5, 270)];",
     {"animations.1.events.0.targets.0": 15}),
    ("pie", "the border of two slices", None, None,
     'const g = [...document.querySelectorAll("svg g[data-field]")]; const t = g[1].querySelector("path").getAttribute("transform").match(/[-0-9.]+/g).map(Number);'
     "const c = {x: t[0], y: t[1]}; return [at(c, 0.728, 300), at(c, 0.8, 300)];", {"slices.1.value": 28, "slices.2.value": 20}),
    ("bar_panels", "a bar's end", None, None,
     "const b = box(\".bp-bar\", 0); return [{x: b.left + b.width / 2, y: b.top + b.height / 2}, {x: b.left + b.width * 1.5, y: b.top + b.height / 2 + 5}];",
     {"cases.0.values.0": 334}),
    ("bar_panels", "a bar's end pulled in", None, None,
     "const b = box(\".bp-bar\", 0); return [{x: b.right - 10, y: b.top + b.height / 2}, {x: b.right - 10 - b.width / 2, y: b.top + b.height / 2 + 5}];",
     {"cases.0.values.0": 84}),
    ("hardware_stack", "a share of a memory, one cell further", None, None, CELL_PULL.replace("FROM", "2").replace("TO", "3"), {"parts.0.place.0.gb": 12.4}),
    ("hardware_stack", "a share of a memory, never past the room left", None, None, CELL_PULL.replace("FROM", "2").replace("TO", "7"),
     {"parts.0.place.0.gb": 14.3}),
    ("hardware_stack", "what a memory already holds", None, None, CELL_PULL.replace("FROM", "9").replace("TO", "10"), {"blocks.1.used_gb": 8}),
    ("pc_build", "a share of a card, to half its size", None, None,
     'const s = box("rect[data-field=\\"parts.0.place.0\\"]"); return [{x: s.right - 4, y: middle(s).y}, {x: s.right - 4 - s.width / 2, y: middle(s).y}];',
     PC_HALF_SHARE),
    ("pc_build", "the cartridge onto the card, which has room for 5 GB more", None, None, CART_PULL.replace("BLOCK", "0"),
     {"note": "5 GB of Model moved to RTX 5060 Ti", "parts.0.place": [{"block": "gpu1", "gb": 16}, {"block": "ram", "gb": 14.1}]}),
    ("pc_build", "the cartridge onto a machine that holds nothing yet", PC_EMPTY, [(1, {"action": "show"})], CART_PULL.replace("BLOCK", "0"),
     {"note": "9.5 GB of the model put into RTX", "parts.0": {"id": "model", "title": "Model", "kind": "model", "place": [{"block": "gpu1", "gb": 9.5}]},
      "animations.2.events.0": {"action": "fill", "targets": ["model"]}}),
    ("duel_rows", "the end of a right bar, whose words follow", None, None,
     "const b = box(\".dr-bar\", 3); return [{x: b.right - 10, y: b.top + b.height / 2}, {x: b.right - 10 + b.width / 2, y: b.top + b.height / 2}];",
     {"rows.1.right_value": 9, "rows.1.right_text": "9 of 14"}),
    ("duel_rows", "the end of a left bar, never past its total", None, None,
     "const b = box(\".dr-bar\", 2); return [{x: b.left + 10, y: b.top + b.height / 2}, {x: b.left + 10 - b.width / 2, y: b.top + b.height / 2}];",
     {"rows.1.left_value": 14, "rows.1.left_text": "14 of 14"}),
    ("duel_rows", "a bar of the plain look with no words of its own", {**DUEL_DATA, "look": "plain"}, None,
     "const b = box(\".dr-solid\", 1); return [{x: b.right - 10, y: b.top + b.height / 2}, {x: b.right - 10 - b.width / 2, y: b.top + b.height / 2}];",
     {"rows.0.right_value": 20}),
    ("transform_plane", "the tip of a typed matrix's first arrow", None, [(1, {"action": "show", "targets": ["fan"]}), (2, {"action": "matrix", "targets": [2, 0, 0, 1]})],
     PLANE_CENTRE + "return [p(1.95, 0), p(3, 1)];", {"animations.1.events.0.targets.0": 3, "animations.1.events.0.targets.2": 1}),
    ("transform_plane", "the tip of an arrow before any step", {"dimension": "2d", "range": 4}, [(1, {"action": "show", "targets": ["grid"]})],
     PLANE_CENTRE + "return [p(0, 0.95), p(1, 2)];", {"start_matrix": [[1, 1], [0, 2]]}),
    ("transform_plane", "a square on the stretched grid", {"dimension": "2d", "range": 4, "shapes": [{"id": "sq", "kind": "polygon", "shown": True}]},
     [(1, {"action": "stretch", "targets": ["x", 2]})], PLANE_CENTRE + "return [p(1.5, 0.3), p(-0.5, 1.3)];", {"shapes.0.at": [-1, 1]}),
    ("physics", "the middle of a ramp", None, RAMP_EVENTS, "return [{x: 650, y: 600}, {x: 750, y: 550}];", {"ramps.0.x": 750, "ramps.0.y": 550}),
    ("physics", "the end of a ramp", None, RAMP_EVENTS, "return [{x: 876, y: 790}, {x: 996, y: 790}];",
     {"ramps.0.x": 710, "ramps.0.y": 600, "ramps.0.length": 696, "ramps.0.angle": 34}),
    ("board_mock", "a card that was pulled to a column", None, None, CARD_PULL.replace("CARD", "columns.0.cards.0").replace("COLUMN", "2"),
     {"animations.1.events.0.targets.1": "no"}),
    ("board_mock", "a card that was not pulled yet", None, None, CARD_PULL.replace("CARD", "columns.0.cards.1").replace("COLUMN", "1"),
     {"columns.0.cards": [{"id": "r1", "title": "Laptop", "note": "1,800 euros"}], "columns.1.cards": [{"id": "r2", "title": "Chairs", "note": "600 euros"}]}),
    ("board_path", "a piece that moved", None, None, PIECE_PULL.replace("STOP", "2"), {"animations.1.events.0.targets.1": "repair"}),
    ("board_path", "a piece at the start", None, [(1, {"action": "show"})], PIECE_PULL.replace("STOP", "1"),
     {"animations.2.events.0": {"action": "move", "targets": ["big", "check"]}}),
    ("git_history", "a commit", None, None,
     'const d = box("circle[data-field=\\"commits.2\\"]"); const o = box("circle[data-field=\\"commits.0\\"]");'
     "return [middle(d), {x: middle(d).x, y: middle(o).y + 10}];", {"commits.2.branch": "main"}),
    ("spotlight_photo", "the light", None, None, SPOT_PULL.replace("STATE", "spotlightState"), {"spots.1.x": 0.26, "spots.1.y": 0.545}),
    ("spotlight_photo", FOUND_FACE_CASE, None, [(1, {"action": "light_up", "targets": []}), (2, {"action": "focus", "targets": ["face"]})],
     'const b = window.spotlightState.spotBoxList.face; const photo = window.spotlightState.photoRect; const from = {x: b.left + b.width / 2, y: b.top + b.height / 2};'
     "return [from, {x: photo.left + 0.2 * photo.width, y: from.y}];", {"spots.0.x": 0.142, "spots.0.y": 0.129, "spots.0.person": False}),   # the middle of the light, which is larger than the face
    ("brush_photo", "a mark", None, None, SPOT_PULL.replace("STATE", "brushState"), {"spots.1.x": 0.495, "spots.1.y": 0.545}),
    ("isometric", "a device let go on another one, which the studio joins to it", None, None, ISOMETRIC_ONTO_THE_OTHER, None),
    ("memory", "a variable let go on an object", MEMORY_DATA, [(1, {"action": "show"})], SLOT_ONTO_OBJECT,
     {"frames.0.slots.0.points_to": "u1", "note": "Arrow from count to Ana, in place of its value 3"}),
    ("memory", "a variable whose arrow was moved before", MEMORY_DATA, [(1, {"action": "show"}), (2, {"action": "point", "targets": ["count", "u2"]})],
     SLOT_ONTO_OBJECT, {"animations.1.events.0.targets.1": "u1", "note": "Arrow from count to Ana"}),
]
# these pages leave the pull to the studio, which shifts the pulled thing itself; so does a page with nothing to write
SHIFTED_TOOLS = {"board_mock", "board_path", "git_history", "memory"}


def test_the_thing_a_tool_is_about_is_pulled_where_it_stands_defect():
    # Defect: a needle, a clock's hand, a border of two slices, a bar's end and an arrow of the plane took no pull; only their number in the
    # form changed them. Fix: the page reads the number at the point where the thing is let go, and draws the pull while it goes on.
    cases = []
    for tool, thing, data, event_list, pull, _ in PULLS:
        example = json.loads((TEMPLATES / f"{tool}.contract.json").read_text(encoding="utf-8"))["example"]
        example_event_list = [(event["animation"], {key: value for key, value in event.items() if key != "animation"})
                              for event in example["events"] if event["animation"] <= 3 and event["action"] != "highlight"]
        cases.append(make_case(tool, data or example["data"], event_list or example_event_list, PULL_SCRIPT.replace("PULL", pull),
                               time=8.7, resolution=WIDE))
        if thing == FOUND_FACE_CASE:
            page_data = cases[-1]["timeline"]["data"]
            page_data["photo_faces"] = [{"src": page_data["src"], "faces": [FACE_PLACE]}]
    for (tool, thing, _, _, _, wanted), found in zip(PULLS, probe(cases)):
        if found is None:
            continue
        shown = found
        harness.check(f"{tool}: {thing} goes to where it is let go", found["values"] == wanted, str(shown))
        harness.check(f"{tool}: {thing} still goes there once the pull is drawn", found["again"] == wanted, str(shown))
        harness.check(f"{tool}: {thing} is drawn by the page or shifted by the studio while it is pulled",
                      found["isDrawn"] == ("target" if thing.startswith("the cartridge") else tool not in SHIFTED_TOOLS and wanted is not None), str(shown))


def test_a_click_turns_the_bit_that_is_seen_in_the_cell_defect():
    # Defect: a click on a bit only picked the whole row, and a bit was turned by typing all of them in the form.
    # Fix: the bit in the clicked cell turns over in the animation on the screen, also after a shift moved it, and the page says so.
    example = json.loads((TEMPLATES / "bits.contract.json").read_text(encoding="utf-8"))["example"]
    flip, shift = {"action": "flip", "targets": [1]}, {"action": "shift", "targets": ["left", 1]}
    script = ('return [0, 2].map((position) => { const box = [...document.querySelectorAll(".bit")][position].getBoundingClientRect();'
              'return window.D2V.readTap("bits", {x: box.left + box.width / 2, y: box.top + box.height / 2}); })'
              '.concat([window.D2V.readTap("bits", {x: 5, y: 5})]);')
    still_case = make_case("bits", example["data"], [(1, {"action": "show"})], script, time=8.7, resolution=WIDE)
    shifted_case = make_case("bits", example["data"], [(1, {"action": "show"}), (2, flip), (3, shift)], script, time=8.7, resolution=WIDE)
    still, shifted = probe([still_case, shifted_case])
    if still is None or shifted is None:
        return
    def make_turn(place, worth, position):
        return {"values": {f"animations.2.events.{place}": {"action": "flip", "targets": [position]}}, "label": f"The bit of {worth} turns over in animation 3"}

    harness.check("the lowest bit turns over in the animation on the screen", still[0] == make_turn(0, 1, 0), str(still))
    harness.check("the third bit turns over in the animation on the screen", still[1] == make_turn(0, 4, 2), str(still))
    harness.check("a click beside the bits turns none", still[2] is None, str(still))
    harness.check("a zero that slid in turns over after the shift", shifted[0] == make_turn(1, 1, 0), str(shifted))
    harness.check("after the shift the third cell turns over after it", shifted[1] == make_turn(1, 4, 2), str(shifted))


def test_a_pulled_device_follows_the_pointer_and_goes_back_when_the_pull_changes_nothing_defect():
    # Defect: a pulled device of the isometric scene stood still until the pointer was over another place of the grid, only its name moved.
    # Fix: the page draws the device under the pointer at every step, also where the pull has no answer yet, and puts it back at the end.
    example = json.loads((TEMPLATES / "isometric.contract.json").read_text(encoding="utf-8"))["example"]
    events = [(event["animation"], {key: value for key, value in event.items() if key != "animation"}) for event in example["events"]]
    script = """
      const label = () => { const box = document.querySelector(".tile-label").getBoundingClientRect(); return {x: box.left, y: box.top}; };
      const start = label();
      const values = window.D2V.readDrag("tiles.0", {dx: 40, dy: 25, x: 0, y: 0});
      const drawn = window.D2V.drawDrag("tiles.0", values);
      const pulled = label();
      window.D2V.drawDrag("tiles.0", null, true);
      const back = label();
      return {values, drawn, right: Math.round(pulled.x - start.x), down: Math.round(pulled.y - start.y), isBack: Math.hypot(back.x - start.x, back.y - start.y) < 1};"""
    for resolution in (WIDE, TALL):
        found = probe([make_case("isometric", example["data"], events, script, time=8.7, resolution=resolution)])[0]
        if found:
            harness.check(f"{resolution}: a short pull changes no place", found["values"] is None, str(found))
            harness.check(f"{resolution}: the device is drawn under the pointer", found["drawn"] is True and abs(found["right"] - 40) <= 2 and abs(found["down"] - 25) <= 2, str(found))
            harness.check(f"{resolution}: it goes back when nothing changed", found["isBack"], str(found))


def test_a_thing_dragged_after_it_was_moved_changes_that_move_and_not_its_unseen_start_defect():
    # Defect: an item that had slid to a new place in animation 3 stayed there when it was dragged, and its start in animation 2 changed unseen.
    # Fix: the page answers with the move the person sees the end of; a body that rolled away starts where it is let go, and the
    # studio goes to the animation that shows it there.
    cases = []
    for tool, extra_event_list, field, _ in LATER_CASES:
        example = json.loads((TEMPLATES / f"{tool}.contract.json").read_text(encoding="utf-8"))["example"]
        events = [(event["animation"], {key: value for key, value in event.items() if key != "animation"})
                  for event in example["events"] + extra_event_list]
        script = f'return window.D2V.readDrag("{field}", {{dx: 100, dy: 0, x: 0, y: 0}});'
        cases.append(make_case(tool, example["data"], events, script, time=8.7, resolution=WIDE))
    for (tool, _, _, wanted_key_list), found in zip(LATER_CASES, probe(cases)):
        if found is None:
            continue
        harness.check(f"{tool}: the drag changes what the person sees at that moment", list(found) == wanted_key_list, str(found))
        if tool == "matrix":
            place = found["animations.2.events.1.targets"]
            harness.check("the move ends where the item was let go", place[0] == "cache" and place[1] > 0.7 and place[2] == 0.3, str(place))
        if tool == "motion":
            harness.check("the cup's flight ends 100 px further right", found["moves.2.to"] == [1400, 640], str(found))
        if tool == "physics":
            harness.check("the start is shown in the animation before the release", found["show_animation"] == 1, str(found))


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
        time = 0.1 if tool == "physics" else 8.7      # before the release: a body that has rolled away starts from where it is let go
        cases.append(make_case(tool, example["data"], events, script, time=time, resolution=WIDE))
    for (tool, field, _, _, _, wanted), found in zip(CASES, probe(cases)):
        if found is None:
            continue
        harness.check(f"{tool}: a drag moves the thing by what the finger moved", found["moved"] == wanted, str(found))
        far = found["far"]
        harness.check(f"{tool}: a drag far off the picture keeps the thing on it",
                      isinstance(far, dict) and all(0 <= value <= 1920 for value in far.values()), str(found))
