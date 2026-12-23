"""What the figure of points and lines (`geometry`) and the world of balls and boxes (`physics`) draw and mark for the studio: the words of an angle
stay at their own corner in a small figure, a point pulled after a move changes that move, a world stays still while a thing is pulled. Set
`D2V_PAGES_UNDER_TEST` to a copy of the pages as they were to see each test fail on them."""

import json

import config
from support import harness
from support.page_probe import TALL, WIDE, make_case, probe

FRAMES = (("wide", WIDE), ("tall", TALL))
FIGURE = json.loads((config.WEB_TEMPLATES_DIR / "geometry.contract.json").read_text(encoding="utf-8"))["example"]
ANGLES = ["angA", "angB", "angC"]
DRAWN_EVENTS = [(1, {"action": "place", "targets": ["A", "B", "C"]}), (1, {"action": "draw", "targets": ["tri"]}), (2, {"action": "draw", "targets": ANGLES}),
                (2, {"action": "label", "targets": ANGLES}), (2, {"action": "measure", "targets": ANGLES})]


def _probe_frames(template: str, data: dict, events: list, script: str, time: float = 8.7) -> list[tuple[str, dict]]:
    """Give me, for the wide and the tall frame, what the script reads on the page."""

    case_list = [make_case(template, data, events, script, time=time, resolution=frame) for _, frame in FRAMES]

    return [(name, found) for (name, _), found in zip(FRAMES, probe(case_list)) if found is not None]


# for each angle of the figure: the corner its words stand nearest to, and whether they lie on another angle's words
ANGLE_SCRIPT = """
  const middleOf = (element) => { const box = element.getBoundingClientRect(); return [box.left + box.width / 2, box.top + box.height / 2]; };
  const cornerDict = Object.fromEntries(["A", "B", "C"].map((name, at) => [name, middleOf(document.querySelector(`circle[data-field="points.${at}"]`))]));
  const tagList = [...document.querySelectorAll(".gm-tag")].filter((tag) => /°/.test(tag.textContent));
  return tagList.map((tag) => {
    const middle = middleOf(tag);
    const box = tag.getBoundingClientRect();
    const away = (name) => Math.hypot(middle[0] - cornerDict[name][0], middle[1] - cornerDict[name][1]);
    const isOver = tagList.some((other) => { const rect = other.getBoundingClientRect();
      return other !== tag && box.left < rect.right && box.right > rect.left && box.top < rect.bottom && box.bottom > rect.top; });
    return {words: tag.textContent, nearest: Object.keys(cornerDict).sort((first, second) => away(first) - away(second))[0], isOver, size: Math.round(box.height),
            field: tag.getAttribute("data-field"), textField: tag.getAttribute("data-field-text")};
  });
"""


def test_the_words_of_an_angle_stay_at_their_own_corner_in_a_small_figure_defect():
    # Defect: in a figure drawn small the words of the angles stood at other corners: gamma beside A, so the video said something false.
    # Fix: they are written smaller, by their own arc, and never nearer to another corner.
    wanted = {"α": "A", "β": "B", "γ": "C"}
    for size_name, view in (("small", [-8, 16, -6, 12]), ("very small", [-20, 28, -14, 20]), ("large", None)):
        data = {**FIGURE["data"], **({"view": view} if view else {})}
        for frame_name, found in _probe_frames("geometry", data, DRAWN_EVENTS, ANGLE_SCRIPT):
            harness.check(f"the three angles are written, {size_name}, {frame_name}", len(found) == 3, str(found))
            for tag in found:
                harness.check(f"{tag['words']} stands at its own corner, {size_name}, {frame_name}", tag["nearest"] == wanted[tag["words"][0]], str(found))
                harness.check(f"{tag['words']} lies on no other angle's words, {size_name}, {frame_name}", not tag["isOver"], str(found))


def test_the_words_of_an_angle_pick_that_angle_defect():
    # Defect: a click on the words of an angle picked another thing or nothing, and a double-click said "Change it in the form".
    for frame_name, found in _probe_frames("geometry", FIGURE["data"], DRAWN_EVENTS, ANGLE_SCRIPT):
        marks = {tag["words"][0]: [tag["field"], tag["textField"]] for tag in found}
        harness.check(f"each angle's words are marked with the angle and its text, {frame_name}",
                      marks == {letter: [f"parts.{at}", f"parts.{at}.text"] for at, letter in enumerate("αβγ", start=1)}, str(marks))


MOVE_SCRIPT = """
  const dot = document.querySelector('circle[data-field="points.2"]').getBoundingClientRect();
  const from = {x: dot.left + dot.width / 2, y: dot.top + dot.height / 2};
  return window.D2V.readDrag("points.2", {dx: 60, dy: 40, x: from.x + 60, y: from.y + 40});
"""


def test_a_point_pulled_after_it_was_moved_changes_that_move_defect():
    # Defect: C pulled in animation 7 changed the place it starts from, and the picture stayed, since animation 6 moves C again.
    # Fix: the pull writes the end of the last move played before it; before any move it writes the point's own place.
    events = [*DRAWN_EVENTS, (3, {"action": "move", "targets": ["C", 6.6108, 7.8785]})]
    case_list = [make_case("geometry", FIGURE["data"], events, MOVE_SCRIPT, time=time, resolution=frame) for _, frame in FRAMES for time in (2.8, 8.9)]
    found_list = probe(case_list)
    for (frame_name, _), (early, late) in zip(FRAMES, (found_list[:2], found_list[2:])):
        harness.check(f"before the move the start is written, {frame_name}", early is not None and list(early) == ["points.2.at"], str(early))
        targets = (late or {}).get("animations.2.events.0.targets") or []
        harness.check(f"after it the end of the move is written, {frame_name}", len(targets) == 3 and targets[0] == "C" and targets[1] > 6.6 and targets[2] < 7.9, str(late))


WORLD = json.loads((config.WEB_TEMPLATES_DIR / "physics.contract.json").read_text(encoding="utf-8"))["example"]["data"]
LIT = (1, {"action": "highlight", "targets": ["ball"]})
LET_GO = [LIT, (2, {"action": "release", "targets": ["ball"]})]
# where a thing stands on the screen, as [left, top, width, height] in whole pixels
BOX_OF = """
  const boxOf = (field, kind = "rect,circle") => { const element = [...document.querySelectorAll(`[data-field="${field}"]`)].find((each) => each.matches(kind));
    const box = element.getBoundingClientRect(); return [box.left, box.top, box.width, box.height].map(Math.round); };
"""


def _write_values(data: dict, values: dict) -> dict:
    """Give me the data with the values a pull answered with written at their paths, as the studio writes them."""

    changed = json.loads(json.dumps(data))
    for path, value in values.items():
        if path in ("note", "show_animation"):
            continue
        *key_list, last = [int(key) if key.isdigit() else key for key in path.split(".")]
        owner = changed
        for key in key_list:
            owner = owner[key]
        owner[last] = value

    return changed


def test_a_tall_world_stays_while_a_thing_is_pulled_defect():
    # Defect: in a tall frame one pull of the box moved and enlarged the whole world, and the pulled box left the frame.
    # Fix: the pull keeps the part of the world that is shown, and a thing stops at its sides.
    script = (BOX_OF + "const find = (dx, dy) => window.D2V.readDrag('bodies.1', {dx, dy, x: 0, y: 0});"
              "return {ball: boxOf('bodies.0'), box: boxOf('bodies.1'), near: find(-120, -300), far: find(5000, -200), left: find(-5000, 0)};")
    before = probe([make_case("physics", WORLD, LET_GO, script, time=0.1, resolution=TALL)])[0]
    if before is None:
        return
    case_list = [make_case("physics", _write_values(WORLD, before[name]), LET_GO, script, time=0.1, resolution=TALL) for name in ("near", "far", "left")]
    for name, after in zip(("near", "far", "left"), probe(case_list)):
        harness.check(f"the ball stands where it stood after the box is pulled, {name}", after is not None and all(abs(now - then) <= 2 for now, then in zip(after["ball"], before["ball"])),
                      f"{before} then {after}")
        if after is None:
            continue
        left, _, width, _ = after["box"]
        harness.check(f"the box stands inside the frame, {name}", left >= 0 and left + width <= TALL[0], str(after["box"]))
        if name == "near":
            moved = [after["box"][0] - before["box"][0], after["box"][1] - before["box"][1]]
            harness.check("the box stands where it was let go", abs(moved[0] + 120) <= 3 and abs(moved[1] + 300) <= 3, str(moved))


def test_everything_of_a_tall_world_stays_in_the_frame_defect():
    # Defect: the tall frame showed as much of the world as the bodies rolled through, so they were small in a low band.
    # Fix: it shows the part they start in, with walls at its sides.
    script = (BOX_OF + "const found = []; for (const time of [0.1, 3, 5, 8.7]) { D2V.seek(time); found.push(...[0, 1, 2].map((at) => boxOf(`bodies.${at}`))); } return found;")
    found = probe([make_case("physics", WORLD, LET_GO, script, resolution=TALL)])[0]
    if found is None:
        return
    harness.check("every body is inside the frame at every moment", all(left >= 0 and left + width <= TALL[0] for left, _, width, _ in found), str(found))
    harness.check("the ball of 110 is at least 80 px large on the screen", found[0][2] >= 80, str(found[0]))


def test_the_word_of_a_body_is_on_the_body_or_above_it_defect():
    # Defect: "1 kg" was wider than its ball in a tall frame. Fix: a word is written as large as fits into its body, and above it where that is too small to read.
    data = {**WORLD, "bodies": [{**WORLD["bodies"][0]}, {**WORLD["bodies"][1], "label": "20 kg", "size": 60, "y": 925}, {**WORLD["bodies"][2], "label": "swinging"}]}
    script = ("return [0, 1, 2].map((at) => { const part = (kind) => [...document.querySelectorAll(`[data-field=\"bodies.${at}\"]`)].find((each) => each.matches(kind)).getBoundingClientRect();"
              "const word = part('.body-label'); const body = part('rect,circle');"
              "return {isInside: word.left >= body.left && word.right <= body.right && word.top >= body.top && word.bottom <= body.bottom,"
              " isAbove: word.bottom <= body.top + 4 && word.bottom >= body.top - 40, size: Math.round(word.height)}; });")
    for frame_name, found in _probe_frames("physics", data, LET_GO, script, time=0.1):
        for at, word in enumerate(found):
            harness.check(f"the word of body {at + 1} lies on it or right above it, {frame_name}", word["isInside"] or word["isAbove"], str(found))
        harness.check(f"the words are large enough to read, {frame_name}", all(word["size"] >= (44 if frame_name == "tall" else 22) for word in found), str(found))


def test_a_body_lifted_off_the_floor_is_held_there_defect():
    # Defect: a box pulled into the air was drawn on the floor again. Fix: a body that rested is held where it is let go until an action lets it fall, and a
    # push lets a held body go.
    script = ("const find = (field, dy) => window.D2V.readDrag(field, {dx: 0, dy, x: 0, y: 0});"
              "return {lifted: find('bodies.1', -300), slid: window.D2V.readDrag('bodies.1', {dx: 60, dy: 0, x: 0, y: 0}), held: find('bodies.0', -20)};")
    for frame_name, found in _probe_frames("physics", WORLD, LET_GO, script, time=0.1):
        harness.check(f"the lifted box is held, {frame_name}", found["lifted"].get("bodies.1.held") is True and "note" in found["lifted"], str(found))
        harness.check(f"the box slid along the floor is not, {frame_name}", "bodies.1.held" not in found["slid"], str(found))
        harness.check(f"a body that is held already is only moved, {frame_name}", "bodies.0.held" not in found["held"], str(found))
    held = {**WORLD, "bodies": [WORLD["bodies"][0], {**WORLD["bodies"][1], "y": 500, "held": True}, WORLD["bodies"][2]]}
    places = BOX_OF + "const before = boxOf('bodies.1'); D2V.seek(8.7); return [before, boxOf('bodies.1')];"
    before, after = probe([make_case("physics", held, [LIT, (2, {"action": "push", "targets": ["box", 3, 0]})], places, time=2.5)])[0] or (None, None)
    harness.check("a push lets the held box go", before is not None and after[0] > before[0] + 20 and after[1] > before[1] + 200, f"{before} then {after}")


def test_the_ends_of_a_ramp_and_the_point_a_pendulum_hangs_from_are_pulled_defect():
    # Defect: an end pulled too steep moved nothing, and the string and its fixed point could not be picked. Fix: the ramp stops at the steepest slope, and
    # a pull of the string moves the point it hangs from.
    script = """
      const line = [...document.querySelectorAll('[data-field="ramps.0"]')].find((each) => each.matches("line"));
      const on = (x, y) => { const point = new DOMPoint(x, y).matrixTransform(line.getScreenCTM()); return {x: point.x, y: point.y}; };
      const [low, up] = [on(870, 785), on(870, 1250)];
      const steep = window.D2V.readDrag("ramps.0", {dx: up.x - low.x, dy: up.y - low.y, x: up.x, y: up.y});
      const [pivot, next] = [on(1000, 140), on(1060, 200)];
      const string = document.querySelector('[data-field="pendulums.0"]');
      return {steep, isMarked: Boolean(string), pivot: window.D2V.readDrag("pendulums.0", {dx: next.x - pivot.x, dy: next.y - pivot.y, x: next.x, y: next.y})};
    """
    for frame_name, found in _probe_frames("physics", WORLD, LET_GO, script, time=0.1):
        steep = found["steep"] or {}
        harness.check(f"the ramp stops at 60 degrees, {frame_name}", steep.get("ramps.0.angle") == 60 and steep.get("ramps.0.length", 0) >= 100, str(found))
        harness.check(f"the string is marked, {frame_name}", found["isMarked"], str(found))
        harness.check(f"the point it hangs from is moved, {frame_name}", (found["pivot"] or {}).get("pendulums.0.pivot") == [1060, 200], str(found))
