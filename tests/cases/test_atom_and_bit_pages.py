"""What the atom (`atom`) and the row of bits (`bits`) mark and answer for the studio: one electron is pulled at a time, a click on a bit belongs to the
animation on the screen, and the rows of a tall picture are equally long. Set `D2V_PAGES_UNDER_TEST` to a copy of the pages as they were to see each test
fail on them."""

from support import harness
from support.page_probe import TALL, WIDE, make_case, probe

FRAMES = (("wide", WIDE), ("tall", TALL))
SHOW = (1, {"action": "show"})
SODIUM = {"symbol": "Na", "name": "Sodium", "protons": 11, "neutrons": 12, "shells": [2, 8, 1]}
ATOM_SCRIPT = """
  const ringOf = (shell) => document.querySelector(`circle[data-field="shells.${shell - 1}"][fill="none"]`).getBoundingClientRect();
  const middle = {x: ringOf(1).left + ringOf(1).width / 2, y: ringOf(1).top + ringOf(1).height / 2};
  const dotsOf = (shell) => [...document.querySelectorAll(`circle[data-field="shells.${shell - 1}"]`)].filter((dot) => dot.getAttribute("fill") !== "none" && Number(dot.getAttribute("opacity")) > 0.5);
  const readMiddle = (element) => { const box = element.getBoundingClientRect(); return {x: box.left + box.width / 2, y: box.top + box.height / 2}; };
  // a pull of the first electron of a shell to a distance from the middle, given in radii of another shell
  const pull = (from, share, to) => {
    const start = readMiddle(dotsOf(from)[0]);
    const reach = (ringOf(to).width / 2) * share;
    const goal = {x: middle.x + reach, y: middle.y};
    return {field: `shells.${from - 1}`, move: {dx: goal.x - start.x, dy: goal.y - start.y, ...goal}, goal};
  };
  const readPull = (from, share, to) => { const {field, move} = pull(from, share, to); return window.D2V.readDrag(field, move); };
"""


def _probe_atom(script: str, data: dict | None = None, event_list: list | None = None, time: float = 8.7) -> list:
    """Give me what the script reads from the atom in a wide and in a tall frame."""

    return probe([make_case("atom", data or SODIUM, event_list or [SHOW], ATOM_SCRIPT + script, time=time, resolution=frame) for _, frame in FRAMES])


def test_a_pull_moves_one_electron_and_not_its_shell_defect():
    # Defect: a pulled electron took its whole shell along, so a pull made oxygen 6 and 2.
    # Fix: one electron goes to the shell it is let go on; far outside it leaves the atom.
    for (name, _), found in zip(FRAMES, _probe_atom(
            "return {inward: readPull(3, 1, 2), stays: readPull(2, 1.02, 2), off: readPull(3, 1.6, 3), canPull: window.D2V.canDragField('shells.1')};")):
        harness.check(f"the page says that an electron moves, {name}", found["canPull"] is True, str(found))
        inward = dict(found["inward"] or {})
        note = inward.pop("note", "")
        harness.check(f"one electron goes from shell 3 to shell 2, {name}", inward == {"shells.2": 0, "shells.1": 9}, str(found))
        harness.check(f"the note says so, {name}", note == "One electron moved from shell 3 to shell 2", str(found))
        harness.check(f"let go on its own shell nothing changes, {name}", list(found["stays"] or {}) == ["note"], str(found))
        off = dict(found["off"] or {})
        harness.check(f"let go far outside it leaves, {name}", off.get("shells.2") == 0 and "shells.1" not in off and "left" in off.get("note", ""), str(found))


def test_a_shell_takes_no_more_than_its_box():
    [found, _] = _probe_atom("return readPull(3, 1, 2);", data={**SODIUM, "protons": 21, "shells": [2, 18, 1]})
    harness.check("a full shell says so and nothing changes", list(found or {}) == ["note"] and "18" in found["note"], str(found))


def test_an_electron_an_action_takes_away_stays_in_its_shell():
    [found, _] = _probe_atom("return readPull(3, 1, 2);", event_list=[SHOW, (3, {"action": "remove", "targets": [3]})], time=2.9)
    harness.check("the page says which animation needs it", list(found or {}) == ["note"] and "Animation 3" in found["note"], str(found))


def test_only_the_pulled_electron_follows_the_pointer_defect():
    # Defect: the ring and every electron of the shell moved with the pointer. Fix: the page draws the one electron there.
    script = """
      const {field, move, goal} = pull(2, 1, 1);
      const before = dotsOf(2).map(readMiddle);
      const ringBefore = ringOf(2).left;
      const isDrawn = window.D2V.drawDrag(field, window.D2V.readDrag(field, move));
      const during = dotsOf(2).map(readMiddle);
      const movedList = during.filter((spot, at) => Math.hypot(spot.x - before[at].x, spot.y - before[at].y) > 2);
      window.D2V.drawDrag(field, null, true);
      const after = dotsOf(2).map(readMiddle);
      return {isDrawn, movedCount: movedList.length, off: movedList[0] && Math.hypot(movedList[0].x - goal.x, movedList[0].y - goal.y), ringMoved: ringOf(2).left - ringBefore,
              backBy: Math.max(...after.map((spot, at) => Math.hypot(spot.x - before[at].x, spot.y - before[at].y)))};
    """
    for (name, _), found in zip(FRAMES, _probe_atom(script)):
        harness.check(f"the page draws the pull, one electron of eight moves, {name}", found["isDrawn"] is True and found["movedCount"] == 1, str(found))
        harness.check(f"it stands under the pointer and the ring stays, {name}", found["off"] is not None and found["off"] < 2 and abs(found["ringMoved"]) < 1, str(found))
        harness.check(f"a pull taken back puts it where it was, {name}", found["backBy"] < 1, str(found))


def test_the_line_of_the_electrons_belongs_to_the_shells_defect():
    # Defect: a tap on "11 electrons" opened the neutrons, and a double-click named no box. Fix: the line is marked with the shells and says how it is changed.
    script = """
      return [...document.querySelectorAll(".element-facts span")].map((line) => ({words: line.textContent, field: line.dataset.field ?? null, note: line.dataset.typingNote ?? null}));
    """
    for (name, _), line_list in zip(FRAMES, _probe_atom(script)):
        electrons = next((line for line in line_list if line["words"] == "11 electrons"), None)
        charge = next((line for line in line_list if line["words"] == "neutral"), None)
        harness.check(f"the electrons are a line of their own, marked with the shells, {name}", electrons is not None and electrons["field"] == "shells", str(line_list))
        harness.check(f"its note names the box, {name}", "Electrons on each shell" in ((electrons or {}).get("note") or ""), str(line_list))
        harness.check(f"the charge says what it follows from, {name}", "protons" in ((charge or {}).get("note") or ""), str(line_list))


BIT_SCRIPT = """
  const cellList = [...document.querySelectorAll(".bit")];
  const tapOn = (position) => {
    const box = cellList[position].getBoundingClientRect();
    return window.D2V.readTap("bits", {x: box.left + box.width / 2, y: box.top + box.height / 2});
  };
  const number = document.querySelector(".value");
"""
BYTE = {"bits": "00101101", "label": "a byte"}


def _probe_bits(event_list: list, script: str, time: float = 5.8, data: dict | None = None, resolution: tuple[int, int] = WIDE) -> object:
    """Give me what the script reads from the row of bits."""

    [found] = probe([make_case("bits", data or BYTE, event_list, BIT_SCRIPT + script, time=time, resolution=resolution)])

    return found


def test_a_click_in_a_later_animation_turns_the_bit_there_defect():
    # Defect: a click on a cell in animation 2 changed the number of every animation.
    # Fix: from animation 2 on the bit goes into that animation's own action, and a second click takes it out.
    flip = (2, {"action": "flip", "targets": [1]})
    found = _probe_bits([SHOW, flip], "return [tapOn(3), tapOn(1)];")
    harness.check("the bit joins the action of the animation", (found[0] or {}).get("values") == {"animations.1.events.0.targets": [1, 3]}, str(found))
    harness.check("the note names the bit and the animation", (found[0] or {}).get("label") == "The bit of 8 turns over in animation 2", str(found))
    harness.check("a click on a turned bit takes it out, and the empty action goes",
                  list((found[1] or {}).get("values", {}).items()) in ([("animations.1.events.0", None)], []) and "stays" in (found[1] or {}).get("label", ""), str(found))
    added = _probe_bits([SHOW, (2, {"action": "highlight", "targets": [0]})], "return tapOn(3);")
    harness.check("an animation without one gets the action", (added or {}).get("values") == {"animations.1.events.1": {"action": "flip", "targets": [3]}}, str(added))
    late = _probe_bits([SHOW, flip, (2, {"action": "shift", "targets": ["left", 1]})], "return tapOn(3);")
    harness.check("after a shift the bit is turned where it stands now", (late or {}).get("values") == {"animations.1.events.2": {"action": "flip", "targets": [3]}}, str(late))
    first = _probe_bits([SHOW, flip], "return tapOn(3);", time=2.9)
    harness.check("in the first animation a click changes the number itself", (first or {}).get("values") == {"bits": "00100101"}, str(first))


def test_a_tall_picture_cuts_the_bits_into_equal_rows_defect():
    # Defect: 10 bits stood as 2 and 8, 12 as 4 and 8, and their place values ran into each other. Fix: equal rows, and place values no wider than a cell.
    script = """
      const rowDict = {};
      cellList.forEach((cell) => { const top = Math.round(cell.getBoundingClientRect().top); rowDict[top] = (rowDict[top] ?? 0) + 1; });
      const boxList = [...document.querySelectorAll(".place")].map((place) => {
        const range = document.createRange(); range.selectNodeContents(place); const box = range.getBoundingClientRect();
        return {left: box.left, right: box.right, top: Math.round(box.top), size: box.height}; });
      const gapList = boxList.flatMap((one) => boxList.filter((other) => other.top === one.top && other.left > one.left).map((other) => other.left - one.right));
      return {rows: Object.values(rowDict), leastGap: gapList.length > 0 ? Math.min(...gapList) : null};
    """
    for count in (5, 6, 7, 8, 9, 10, 11, 12):
        found = _probe_bits([SHOW], script, data={"bits": "1" * count}, resolution=TALL)
        harness.check(f"{count} bits stand in rows that differ by one at most", max(found["rows"]) - min(found["rows"]) <= 1, str(found))
        harness.check(f"the place values of {count} bits keep apart", found["leastGap"] is None or found["leastGap"] >= 8, str(found))


def test_the_number_is_whole_at_the_end_of_a_short_animation_defect():
    # Defect: with 12 bits the number was still half faded when the animation ended. Fix: the parts come in faster when there are more of them.
    script = "return [getComputedStyle(number).opacity, ...cellList.map((cell) => getComputedStyle(cell).opacity)].map(Number);"
    found = _probe_bits([(1, {"action": "show", "at": 0.6})], script, data={"bits": "101100111000"}, time=2.95)
    harness.check("every cell and the number are there", min(found) > 0.98, str(found))


def test_the_number_says_which_bits_it_is_typed_into():
    # The number the bits make is typed on the picture while it is the scene's own; after an action changed the bits it says where to type.
    script = "return {of: number.dataset.numberOf ?? null, base: number.dataset.numberBase ?? null, note: number.dataset.typingNote ?? null, hint: window.D2V.readTapHint()};"
    own = _probe_bits([SHOW, (2, {"action": "flip", "targets": [1]})], script, time=2.9)
    harness.check("the number belongs to the bits", own["of"] == "bits" and own["base"] == "decimal" and own["note"] is None, str(own))
    harness.check("the line under the picture says what a click does", "Click a cell" in (own["hint"] or ""), str(own))
    later = _probe_bits([SHOW, (2, {"action": "flip", "targets": [1]})], script, time=5.8)
    harness.check("after an action it is not typed, and says why", later["of"] is None and "animation 1" in (later["note"] or ""), str(later))
