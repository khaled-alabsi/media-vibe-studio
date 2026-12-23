"""What the blocks of large numbers (`stat_blocks`) and the number line (`number_line`) draw and mark for the studio: a number typed with its
sign counts up with it, the numbers of a narrow column stand under each other, a jump and a shaded part are pulled by an end or whole, each
part of an inequality is typed by itself, the ends of the line are typed on it and its bare ground takes a new point. Set
`D2V_PAGES_UNDER_TEST` to a copy of the pages as they were to see each test fail on them."""

from support import harness
from support.page_probe import TALL, WIDE, make_case, probe

FRAMES = (("wide", WIDE), ("tall", TALL))
SHOW = (1, {"action": "show"})

LINE = {"range": [-5, 5], "step": 1,
        "points": [{"id": "a", "at": -3, "label": "a"}, {"id": "b", "at": 2, "label": "b"}],
        "jumps": [{"id": "j", "from": 0, "by": 3}],
        "intervals": [{"id": "i", "from": -1, "to": 4, "closed": [True, False]}]}
LINE_EVENTS = [SHOW, (2, {"action": "mark", "targets": ["a", "b"]}), (2, {"action": "jump", "targets": ["j"]}), (3, {"action": "shade", "targets": ["i"]})]

# where a number of the line stands on the page, read from the two drawn dots of the points: -3 and 2
PLACES = """
  const centreOf = (path) => { const box = document.querySelector(`circle[data-field='${path}']`).getBoundingClientRect();
                               return {x: box.left + box.width / 2, y: box.top + box.height / 2}; };
  const [low, high] = [centreOf("points.0"), centreOf("points.1")];
  const at = (value) => ({x: low.x + (value + 3) * (high.x - low.x) / 5, y: low.y + (value + 3) * (high.y - low.y) / 5});
  const pull = (field, from, to) => { const [start, end] = [at(from), at(to)];
                                      return window.D2V.readDrag(field, {...end, dx: end.x - start.x, dy: end.y - start.y}); };
"""

PULL_SCRIPT = PLACES + """
  return {
    landing: pull("jumps.0", 2.9, 5), start: pull("jumps.0", 0.1, -2), whole: pull("jumps.0", 1.5, 3.4), nowhere: pull("jumps.0", 2.9, 0),
    right: pull("intervals.0", 3.9, 1), left: pull("intervals.0", -0.9, -4), all: pull("intervals.0", 1.5, -0.6), pastEnd: pull("intervals.0", 1.5, 5),
  };
"""

DRAW_SCRIPT = PLACES + """
  const arc = document.querySelector("path[data-field='jumps.0']");
  const widthOf = () => { const box = arc.getBoundingClientRect(); return Math.round(Math.max(box.width, box.height)); };
  const before = widthOf();
  const isDrawn = window.D2V.drawDrag("jumps.0", {"jumps.0.by": 5});
  const after = widthOf();
  const words = [...document.querySelectorAll("div[data-field='jumps.0']")].map((one) => one.textContent.trim());
  const isBack = window.D2V.drawDrag("jumps.0", null);
  const isShadeDrawn = window.D2V.drawDrag("intervals.0", {"intervals.0.to": 2});
  const note = [...document.querySelectorAll("div[data-field='intervals.0']")].map((one) => one.textContent.trim());
  return {before, isDrawn, after, words, isBack, last: widthOf(), isShadeDrawn, note};
"""

MARKS_SCRIPT = PLACES + """
  const partsOf = (path) => [...document.querySelectorAll(`[data-field-text='${path}']`)].map((one) => one.textContent.trim());
  const made = window.D2V.readEmptyPlace(at(-2.1));
  return {
    left: partsOf("intervals.0.from"), letter: partsOf("intervals.0.variable"), right: partsOf("intervals.0.to"),
    first: partsOf("range.0"), last: partsOf("range.1"), made, off: window.D2V.readEmptyPlace({x: at(-2).x + 200, y: at(-2).y + 200}),
  };
"""

NAMES_SCRIPT = """
  return [...document.querySelectorAll("div[data-field^='points.']")].map((one) => {
    const box = one.getBoundingClientRect();
    return {left: box.left, right: box.right, top: box.top, bottom: box.bottom, words: one.textContent.trim()};
  });
"""

VALUES_SCRIPT = """return [...document.querySelectorAll(".sb-value")].map((one) => one.textContent);"""

# laid out by offsets: the named block grows a little, the others do not
TAG_SCRIPT = """
  const block = document.querySelectorAll(".sb-block")[1];
  const [tag, label] = [block.querySelector(".sb-star"), block.querySelector(".sb-label")].map((one) => {
    const range = document.createRange();
    range.selectNodeContents(one);
    return one.className === "sb-star" ? one.getBoundingClientRect() : range.getBoundingClientRect();
  });
  const isInside = [...document.querySelectorAll(".sb-block")].every((one) => {
    const row = one.querySelector(".sb-numbers");
    return row.offsetTop + row.offsetHeight <= one.clientHeight && one.querySelector(".sb-label").offsetTop >= 0;
  });
  return {isCovered: tag.left < label.right && label.left < tag.right && tag.top < label.bottom && label.top < tag.bottom, isInside,
          labelTops: [...document.querySelectorAll(".sb-label")].map((one) => one.offsetTop)};
"""

COLUMNS_SCRIPT = """
  return [...document.querySelectorAll(".sb-block")].map((block) => {
    const frame = block.getBoundingClientRect();
    const numbers = [...block.querySelectorAll(".sb-number")].map((one) => one.getBoundingClientRect());
    return {
      isStacked: numbers.length < 2 || numbers[1].top >= numbers[0].bottom - 1,
      isInside: numbers.every((box) => box.bottom <= frame.bottom && box.top >= frame.top),
      rows: Math.max(...[...block.querySelectorAll(".sb-unit")].map((unit) => Math.round(unit.getBoundingClientRect().height / parseFloat(getComputedStyle(unit).lineHeight)))),
      valuePx: Math.min(...[...block.querySelectorAll(".sb-value")].map((value) => parseFloat(getComputedStyle(value).fontSize))),
    };
  });
"""


def test_a_jump_and_a_shaded_part_are_pulled_by_an_end_or_whole_defect():
    # Defect: a pull of a jump's arc or of a shaded part said "This does not move", though a point of the same line does.
    # Fix: the end under the pointer takes the number under the drop, a pull of the middle moves the whole thing.
    expected = {
        "landing": {"jumps.0.by": 5, "note": "The jump goes from 0 to 5"},
        "start": {"jumps.0.from": -2, "jumps.0.by": 5, "note": "The jump goes from −2 to 3"},
        "whole": {"jumps.0.from": 2, "note": "The jump goes from 2 to 5"},
        "nowhere": {"note": "A jump goes from one number to another"},
        "right": {"intervals.0.to": 1, "note": "The shaded part goes from −1 to 1"},
        "left": {"intervals.0.from": -4, "note": "The shaded part goes from −4 to 4"},
        "all": {"intervals.0.from": -3, "intervals.0.to": 2, "note": "The shaded part goes from −3 to 2"},
        "pastEnd": {"intervals.0.from": 0, "intervals.0.to": 5, "note": "The shaded part goes from 0 to 5"},
    }
    for (frame_name, _), found in zip(FRAMES, probe([make_case("number_line", LINE, LINE_EVENTS, PULL_SCRIPT, resolution=frame) for _, frame in FRAMES])):
        for name, values in expected.items():
            seen = (found or {}).get(name)
            harness.check(f"the pull “{name}” writes its numbers, {frame_name}", seen == values, f"{seen} against {values}")


def test_a_jump_is_drawn_while_it_is_pulled():
    for (frame_name, _), found in zip(FRAMES, probe([make_case("number_line", LINE, LINE_EVENTS, DRAW_SCRIPT, resolution=frame) for _, frame in FRAMES])):
        if not found:
            continue
        harness.check(f"the page draws the pulled arc itself, {frame_name}", found["isDrawn"] is True and found["after"] > found["before"] * 1.4, str(found))
        harness.check(f"its size follows, {frame_name}", found["words"] == ["+5"], str(found["words"]))
        harness.check(f"it goes back where a pull changes nothing, {frame_name}", found["isBack"] is True and found["last"] == found["before"], str(found))
        harness.check(f"the inequality follows a pulled shading, {frame_name}", found["isShadeDrawn"] is True and found["note"] == ["−1≤x<2"], str(found["note"]))


def test_each_part_of_an_inequality_and_the_ends_of_the_line_are_typed_defect():
    # Defect: a double-click on "−1 ≤ x < 4" opened a box with "x" whose words replaced all of it; one on the line's own number said that "−" cannot be typed.
    # Fix: the letter and each number are marked with their own box, the first and the last number of the line with its ends.
    for (frame_name, _), found in zip(FRAMES, probe([make_case("number_line", LINE, LINE_EVENTS, MARKS_SCRIPT, resolution=frame) for _, frame in FRAMES])):
        if not found:
            continue
        harness.check(f"the parts of the inequality have their own boxes, {frame_name}", [found["left"], found["letter"], found["right"]] == [["−1"], ["x"], ["4"]], str(found))
        harness.check(f"the line's first and last number are its ends, {frame_name}", [found["first"], found["last"]] == [["−5"], ["5"]], str(found))


def test_a_double_click_on_the_bare_line_puts_a_point_there_defect():
    # Defect: the line and its ticks did nothing when clicked. Fix: the number under the pointer takes a new point with the next free letter.
    for (frame_name, _), found in zip(FRAMES, probe([make_case("number_line", LINE, LINE_EVENTS, MARKS_SCRIPT, resolution=frame) for _, frame in FRAMES])):
        if not found:
            continue
        made = found["made"] or {}
        harness.check(f"a point c on −2, {frame_name}", made.get("values") == {"points.2": {"id": "c", "at": -2, "label": "c"}}, str(made))
        harness.check(f"it is picked and named, {frame_name}", (made.get("picks"), made.get("label")) == ("points.2", "Point c put on −2"), str(made))
        harness.check(f"beside the line nothing is made, {frame_name}", found["off"] is None, str(found["off"]))


def test_two_points_on_one_number_do_not_write_over_each_other_defect():
    # Defect: a point pulled onto another one wrote its name over the other's. Fix: the second name stands clear of the first.
    data = {"range": [-5, 5], "points": [{"id": "a", "at": 2, "label": "a"}, {"id": "b", "at": 2, "label": "start"}, {"id": "c", "at": 2, "label": "c"}]}
    events = [SHOW, (2, {"action": "mark", "targets": ["a", "b", "c"]})]
    for (frame_name, _), found in zip(FRAMES, probe([make_case("number_line", data, events, NAMES_SCRIPT, resolution=frame) for _, frame in FRAMES])):
        touching = [(one["words"], other["words"]) for place, one in enumerate(found or []) for other in (found or [])[place + 1:]
                    if one["left"] < other["right"] and other["left"] < one["right"] and one["top"] < other["bottom"] and other["top"] < one["bottom"]]
        harness.check(f"three names, none over another, {frame_name}", len(found or []) == 3 and touching == [], str(touching or found))


def test_a_number_with_its_sign_counts_up_defect():
    # Defect: "45%" lost its sign, and words in a number's place stood still. Fix: a text with one number counts up, its sign beside it.
    numbers = [{"value": 45, "text": "45%", "unit": "of all"}, {"value": 1.5, "text": "€1.5M", "unit": "a year"}, {"value": 5, "text": "5 h 35 min", "unit": "a day"}]
    data = {"blocks": [{"id": "x", "numbers": numbers}, {"id": "y", "numbers": [{"value": 1286, "unit": "d"}]}]}
    events = [SHOW, (2, {"action": "count"})]
    middle, end = probe([make_case("stat_blocks", data, events, VALUES_SCRIPT, time=time) for time in (3.4, 8.7)])
    harness.check("every number ends as it was typed", end == ["45%", "€1.5M", "5 h 35 min", "1,286"], str(end))
    if middle:
        is_counting = middle[0].endswith("%") and 0 <= int(middle[0][:-1]) < 45 and middle[1].startswith("€") and middle[1].endswith("M") and middle[1] != "€1.5M"
        harness.check("on the way the sign stands and the number is smaller", is_counting and middle[2] == "5 h 35 min", str(middle))


def test_the_best_tag_never_stands_on_a_label_defect():
    # Defect: in a wide video with four blocks the "BEST" tag covered the end of its block's label ("37,000 tokens in the prompt").
    # Fix: where the tag would stand on a label, the words of every block start under the tag's line and still end inside the block.
    numbers = [{"value": 1286, "unit": "tokens a second reading"}, {"value": 17.7, "unit": "tokens a second writing"}]
    case_list = []
    for count in (2, 3, 4, 5):
        data = {"blocks": [{"id": f"b{place}", "label": "37,000 tokens in the prompt", "numbers": numbers} for place in range(count)]}
        case_list.append(make_case("stat_blocks", data, [SHOW, (2, {"action": "highlight", "targets": ["b1"]})], TAG_SCRIPT))
    for count, found in zip((2, 3, 4, 5), probe(case_list)):
        harness.check(f"{count} blocks: the tag is clear of the label", bool(found) and not found["isCovered"], str(found))
        harness.check(f"{count} blocks: the words stay inside", bool(found) and found["isInside"], str(found))
        harness.check(f"{count} blocks: the labels start on one line", bool(found) and len(set(found["labelTops"])) == 1, str(found))


def test_the_numbers_of_a_narrow_column_stand_under_each_other_defect():
    # Defect: five blocks with two numbers each broke "tokens a second reading" into four small rows and left the lower part of every column empty.
    # Fix: in a column this narrow the numbers stand under each other, each as wide as the column.
    numbers = [{"value": 1286, "unit": "tokens a second reading"}, {"value": 17.7, "unit": "tokens a second writing"}]
    data = {"blocks": [{"id": f"b{place}", "label": "37,000 tokens in the prompt", "numbers": numbers[:1] if place == 1 else numbers} for place in range(5)]}
    three = {"blocks": [{"id": f"b{place}", "label": "Load", "numbers": [*numbers, {"value": 5, "unit": "hours a day"}]} for place in range(5)]}
    five, full, wide = probe([make_case("stat_blocks", data, [SHOW], COLUMNS_SCRIPT), make_case("stat_blocks", three, [SHOW], COLUMNS_SCRIPT),
                              make_case("stat_blocks", {"blocks": data["blocks"][2:4]}, [SHOW], COLUMNS_SCRIPT)])
    for name, found in (("two numbers", five), ("three numbers", full)):
        harness.check(f"{name}: under each other and inside the block", all(block["isStacked"] and block["isInside"] for block in found or [{"isStacked": False}]), str(found))
        harness.check(f"{name}: a unit takes three rows at most", max(block["rows"] for block in found or [{"rows": 9}]) <= 3, str(found))
    harness.check("two wide blocks keep their numbers side by side", not any(block["isStacked"] for block in wide or [{"isStacked": True}]), str(wide))
