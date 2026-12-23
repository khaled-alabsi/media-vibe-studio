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
