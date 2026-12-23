"""What a person pulls and picks on the pages of the schedule (gantt) and the task board (board_mock), read from each page's own
picture. Set `D2V_PAGES_UNDER_TEST` to a copy of the pages as they were to see each test fail on them."""

from support import harness
from support.page_probe import STROKES, TALL, WIDE, make_case, probe, rgb

PLAN = {"span": 12, "unit": "day",
        "tasks": [{"id": "plan", "name": "Plan", "start": 0, "length": 2},
                  {"id": "build", "name": "Build", "start": 2, "length": 5, "after": ["plan"]},
                  {"id": "ship", "name": "Ship", "start": 7, "length": 1, "after": ["build"], "colour": "#123456"}]}
SHOWN = [(1, {"action": "show"}), (1, {"action": "grow"})]
MARKED = [*SHOWN, (2, {"action": "today", "targets": [4]}), (2, {"action": "progress", "targets": ["build", 0.4]})]
FRAMES = (("wide", WIDE), ("tall", TALL))

# the places of the bars' drawn parts, the width of a day, and a pull of the Studio: read at the pointer, then drawn
SCHEDULE_TOOLS = """
  const rectOf = (element) => { const {left, top, right, bottom, width, height} = element.getBoundingClientRect(); return {left, top, right, bottom, width, height}; };
  const fillOf = (index) => rectOf(document.querySelectorAll(".bar-fill")[index]);
  const dayWidth = fillOf(1).width / 5;
  const pull = (field, from, days) => {
    const dx = days * dayWidth;
    const values = window.D2V.canDragField(field) ? window.D2V.readDrag(field, {dx, dy: 0, x: from.x + dx, y: from.y}) : "no drag";
    return {values, drawn: values === "no drag" ? false : window.D2V.drawDrag(field, values)};
  };
  const middleOf = (rect) => ({x: rect.left + rect.width / 2, y: rect.top + rect.height / 2});
  const isNear = (one, other) => Math.abs(one - other) < 2;
"""


def test_a_task_keeps_its_own_colour_and_one_without_takes_that_of_its_row_defect():
    # Defect: a bar's colour was its row's, so a task moved up or down changed its colour, and none could be chosen.
    # Fix: the task's own colour is drawn; a task without one takes the colour of its row as before.
    (found,) = probe([make_case("gantt", PLAN, SHOWN, 'return [...document.querySelectorAll(".bar-fill")].map((fill) => getComputedStyle(fill).backgroundColor);')])
    if found:
        harness.check("the third task has the colour chosen for it", found[2] == "rgb(18, 52, 86)", str(found))
        harness.check("the first task has the colour of its row", found[0] == rgb(STROKES["secondary"]), str(found))


def test_a_pulled_end_of_a_bar_moves_alone_and_the_whole_bar_only_when_its_middle_is_pulled_defect():
    # Defect: the whole bar slid along when its end was pulled, so a longer task looked like a later one.
    # Fix: the page draws the pull: the end moves and the start stands, and a pull of the middle moves both by whole days.
    script = SCHEDULE_TOOLS + """
      const before = fillOf(1);
      const end = {x: before.right - 3, y: middleOf(before).y};
      const longer = pull("tasks.1", end, 2);
      const longerFill = fillOf(1);
      const longest = pull("tasks.1", end, 4);                   // the same pull goes on: the end moved under the pointer, the grip stays the end
      window.D2V.drawDrag("tasks.1", null, true);
      const backFill = fillOf(1);
      const later = pull("tasks.1", middleOf(before), 2);
      const laterFill = fillOf(1);
      return {longer, longest: longest.values, later, isStartKept: isNear(longerFill.left, before.left), isEndMoved: isNear(longerFill.right, before.right + 2 * dayWidth),
              isBack: isNear(backFill.left, before.left) && isNear(backFill.right, before.right),
              isAllMoved: isNear(laterFill.left, before.left + 2 * dayWidth) && isNear(laterFill.right, before.right + 2 * dayWidth)};
    """
    for (name, _), found in zip(FRAMES, probe([make_case("gantt", PLAN, SHOWN, script, resolution=frame) for _, frame in FRAMES])):
        if not found:
            continue
        harness.check(f"the end pulled two days makes the task longer and the page draws it, {name}", found["longer"] == {"values": {"tasks.1.length": 7}, "drawn": True}, str(found))
        harness.check(f"its start stands and its end moves, {name}", found["isStartKept"] and found["isEndMoved"], str(found))
        harness.check(f"the same pull further on still changes the length, {name}", found["longest"] == {"tasks.1.length": 9}, str(found))
        harness.check(f"a pull that changes nothing puts the bar back, {name}", found["isBack"], str(found))
        harness.check(f"the middle pulled moves the whole bar, {name}", found["later"]["values"] == {"tasks.1.start": 4} and found["isAllMoved"], str(found))


def test_a_bar_that_ran_late_is_pulled_from_where_it_stands_defect():
    # Defect: after an action made a task late, its end was looked for where it had been before, so a press on the end moved the bar.
    # Fix: the end is read, and the pull drawn, from the bars as they stand on the screen at that moment.
    script = SCHEDULE_TOOLS.replace("/ 5;", "/ 7;") + """
      const before = fillOf(1);
      const answer = pull("tasks.1", {x: before.right - 3, y: middleOf(before).y}, 1);
      return {answer, isEndMoved: isNear(fillOf(1).right, before.right + dayWidth), isStartKept: isNear(fillOf(1).left, before.left)};
    """
    (found,) = probe([make_case("gantt", PLAN, [*SHOWN, (2, {"action": "delay", "targets": ["build", 2]})], script)])
    if found:
        harness.check("the late task's end pulled one day makes it one day longer", found["answer"]["values"] == {"tasks.1.length": 6}, str(found))
        harness.check("the late bar grows from where it stands", found["isEndMoved"] and found["isStartKept"], str(found))


def test_the_today_line_and_the_done_part_are_picked_and_pulled_defect():
    # Defect: the today line and the done part of a bar could be changed only in the form, a click on them met the bar or nothing.
    # Fix: each is marked with the action that set it; the line is pulled by whole days, the edge of the done part in steps of 0.05.
    script = SCHEDULE_TOOLS + """
      const line = document.querySelector(".today-grip");
      const topField = (point) => document.elementFromPoint(point.x, point.y)?.closest("[data-field]")?.dataset.field;
      const doneEdge = middleOf(rectOf(document.querySelector(".done-grip[data-field]")));
      const onDoneEdge = topField(doneEdge);                     // the line stands on day 4, as the edge does
      const besideBars = topField({x: middleOf(rectOf(line)).x, y: rectOf(line).top + 6});
      const label = document.querySelector(".today-label");
      const grip = document.querySelector(".done-grip[data-field]");
      const lineBefore = middleOf(rectOf(line)).x;
      const today = pull(line.dataset.field, middleOf(rectOf(line)), 3);
      const lineAfter = middleOf(rectOf(line)).x;
      const outside = pull(line.dataset.field, middleOf(rectOf(line)), 40).values;
      const done = grip ? pull(grip.dataset.field, middleOf(rectOf(grip)), 1) : null;
      return {fields: [line.dataset.field, label.dataset.field, grip?.dataset.field], width: rectOf(line).width, onDoneEdge, besideBars, today, outside, done,
              isLineMoved: isNear(lineAfter, lineBefore + 3 * dayWidth), doneWidth: rectOf(document.querySelectorAll(".bar-done")[1]).width / fillOf(1).width};
    """
    early = 'return [...document.querySelectorAll(".today-grip, .today-label, .done-grip")].filter((element) => element.dataset.field).length;'
    wide, tall, before = probe([make_case("gantt", PLAN, MARKED, script), make_case("gantt", PLAN, MARKED, script, resolution=TALL), make_case("gantt", PLAN, MARKED, early, time=1.5)])
    for name, found in (("wide", wide), ("tall", tall)):
        if not found:
            continue
        harness.check(f"the line, its word and the edge of the done part are marked with their actions, {name}",
                      found["fields"] == ["animations.1.events.0", "animations.1.events.0", "animations.1.events.1"], str(found))
        harness.check(f"a press on the line meets it, and one where it crosses a bar meets the bar's own part, {name}",
                      (found["besideBars"], found["onDoneEdge"]) == ("animations.1.events.0", "animations.1.events.1"), str(found))
        harness.check(f"the thin line is wide enough for a press, {name}", found["width"] >= 20, str(found))
        harness.check(f"the line pulled three days stands on day 7 and is drawn there, {name}",
                      found["today"]["values"] == {"animations.1.events.0.targets.0": 7, "note": "The today line stands on day 7"} and found["today"]["drawn"] is True and found["isLineMoved"], str(found))
        harness.check(f"the line never leaves the timeline, {name}", found["outside"]["animations.1.events.0.targets.0"] == 12, str(found))
        harness.check(f"the done part's edge pulled a fifth further says 0.6 and is drawn there, {name}",
                      found["done"]["values"] == {"animations.1.events.1.targets.1": 0.6, "note": "Build is 60% done"} and abs(found["doneWidth"] - 0.6) < 0.01, str(found))
    harness.check("before their actions nothing of them can be picked", before == 0, str(before))


BOARD = {"columns": [{"id": "todo", "title": "To approve", "colour": "warning",
                      "cards": [{"id": "r1", "title": "Laptop", "note": "1,800 euros"}, {"id": "r2", "title": "Chairs", "note": "600 euros"}]},
                     {"id": "ok", "title": "Approved", "colour": "success", "cards": []},
                     {"id": "no", "title": "Rejected", "colour": "danger", "cards": []}]}
BOARD_EVENTS = [(1, {"action": "show", "targets": ["todo", "r1", "r2", "ok", "no"]}), (2, {"action": "drag", "targets": ["r1", "ok"]}),
                (2, {"action": "note", "targets": ["ok"], "text": "a manager decides by dragging"})]
LONG_CARD = {"title": "Replacement of old printers", "note": "waits for the budget of May"}
FULL_BOARD = {"columns": [{"id": f"c{column}", "title": "Waiting for approval", "cards": [{"id": f"k{column}{card}", **LONG_CARD, "title": LONG_CARD["title"][:26]} for card in range(4)]}
                          for column in range(4)]}
FULL_EVENTS = [(1, {"action": "show", "targets": [name for column in FULL_BOARD["columns"] for name in [column["id"], *[card["id"] for card in column["cards"]]]]})]

# where the columns, the cards and the note stand, the size of their words, and the words that run out of their box
BOARD_SCRIPT = """
  const rectOf = (element) => { const {left, top, right, bottom} = element.getBoundingClientRect(); return {left, top, right, bottom}; };
  const listOf = (selector) => [...document.querySelectorAll(selector)];
  const isInside = (one, other) => one.left >= other.left - 2 && one.right <= other.right + 2 && one.top >= other.top - 2 && one.bottom <= other.bottom + 2;
  const area = window.D2V.contentArea();
  const [columnList, cardList, wordList] = [listOf(".bm-column"), listOf(".bm-card"), listOf(".bm-column-title, .bm-card-title, .bm-card-note, .bm-note")];
  const cardRects = cardList.map(rectOf);
  return {columns: columnList.map(rectOf), cards: cardRects, note: listOf(".bm-note").map(rectOf)[0],
          sizes: wordList.map((element) => parseFloat(getComputedStyle(element).fontSize)),
          isOnArea: [...columnList, ...cardList].every((element) => isInside(rectOf(element), area)),
          spilled: cardList.filter((card) => card.scrollHeight > card.clientHeight + 1 || card.scrollWidth > card.clientWidth + 1).length,
          covered: cardRects.filter((one, at) => cardRects.some((other, place) => place > at && one.left < other.right - 2 && other.left < one.right - 2
                                                                                   && one.top < other.bottom - 2 && other.top < one.bottom - 2)).length};
"""


def test_a_board_in_a_tall_frame_stands_its_columns_one_under_the_other_defect():
    # Defect: the board was drawn for a wide video only, and a tall one (the usual) could not have it.
    # Fix: in a tall frame the columns stand one under the other at the frame's width, with words a phone reads and no camera move.
    arcade = {**BOARD, "arcade": True}
    found, before, pixel = probe([make_case("board_mock", BOARD, BOARD_EVENTS, BOARD_SCRIPT, resolution=TALL), make_case("board_mock", BOARD, BOARD_EVENTS, BOARD_SCRIPT, time=2.9, resolution=TALL),
                                  make_case("board_mock", arcade, BOARD_EVENTS, BOARD_SCRIPT, resolution=TALL)])
    if not (found and before and pixel):
        return
    first, second, third = found["columns"]
    harness.check("each column stands under the one before, at the same side", first["left"] == second["left"] == third["left"] and first["bottom"] < second["top"] and second["bottom"] < third["top"], str(found))
    harness.check("the columns take most of the frame's free width and height", first["right"] - first["left"] > 800 and third["bottom"] - first["top"] > 900, str(found))
    harness.check("every word of the example is at least 44 px high", min(found["sizes"]) >= 44, str(found["sizes"]))
    harness.check("everything stands in the free part, nothing on anything", found["isOnArea"] and found["covered"] == 0 and found["spilled"] == 0, str(found))
    harness.check("the first card is carried from the first column into the second",
                  before["cards"][0]["bottom"] <= first["bottom"] and second["top"] < found["cards"][0]["top"] and found["cards"][0]["bottom"] <= second["bottom"], str((before, found)))
    harness.check("the note stands in its column, under the card", found["note"]["top"] >= found["cards"][0]["bottom"] - 2 and found["note"]["bottom"] <= second["bottom"] + 2, str(found))
    harness.check("no camera moves", before["columns"] == found["columns"], str((before["columns"], found["columns"])))
    harness.check("the arcade look stands in the tall frame too", pixel["isOnArea"] and pixel["covered"] == 0 and pixel["spilled"] == 0, str(pixel))


def test_the_fullest_board_holds_its_words_in_both_frames_defect():
    # Defect: a long card's words ran out of its box in a board of four columns. Fix: the words are written as large as the fullest card takes.
    for (name, _), found in zip(FRAMES, probe([make_case("board_mock", {**FULL_BOARD, "camera_zoom": 1}, FULL_EVENTS, BOARD_SCRIPT, resolution=frame) for _, frame in FRAMES])):
        if found:
            harness.check(f"no words run out of their card and no card covers another, {name}", found["spilled"] == 0 and found["covered"] == 0 and found["isOnArea"], str(found))
            harness.check(f"the words stay readable, {name}", min(found["sizes"]) >= 22, str(sorted(set(found["sizes"]))))


NOTE_SCRIPT = """
  const note = [...document.querySelectorAll(".bm-note")].pop();
  const middleOf = (element) => { const rect = element.getBoundingClientRect(); return {x: rect.left + rect.width / 2, y: rect.top + rect.height / 2}; };
  const from = middleOf(note);
  const onto = (selector, index) => { const to = middleOf(document.querySelectorAll(selector)[index]); return window.D2V.readDrag(note.dataset.field, {dx: to.x - from.x, dy: to.y - from.y, ...to}); };
  const line = document.querySelector(".bm-card-note");
  return {field: note.dataset.field, text: note.dataset.fieldText, canPull: window.D2V.canDragField(note.dataset.field || ""), card: onto(".bm-card", 1), column: onto(".bm-column-title", 2),
          same: onto(".bm-column-title", 1), line: [line.dataset.field, line.dataset.fieldText]};
"""


def test_the_note_and_a_cards_small_line_are_picked_and_the_note_is_pulled_defect():
    # Defect: a click on the note did nothing, and one on a card's small line picked the card's name.
    # Fix: the note is marked with the action that brings it and pulled onto another card or column; the small line is marked as its own box.
    for (name, _), found in zip(FRAMES, probe([make_case("board_mock", BOARD, BOARD_EVENTS, NOTE_SCRIPT, resolution=frame) for _, frame in FRAMES])):
        if not found:
            continue
        path = "animations.1.events.1"
        harness.check(f"the note is marked with its action and its words, {name}", (found["field"], found["text"], found["canPull"]) == (path, f"{path}.text", True), str(found))
        harness.check(f"let go on a card it points at that card, {name}", found["card"] == {f"{path}.targets.0": "r2", "note": "The note is on Chairs"}, str(found))
        harness.check(f"let go on a column it points at that column, {name}", found["column"] == {f"{path}.targets.0": "no", "note": "The note is on Rejected"}, str(found))
        harness.check(f"let go where it belongs nothing changes, {name}", found["same"] is None, str(found))
        harness.check(f"the small line is its own box, {name}", found["line"] == ["columns.0.cards.0", "columns.0.cards.0.note"], str(found))


def test_a_card_pulled_into_a_full_column_says_why_it_goes_back_defect():
    # Defect: a card let go in a column of four went back without a word. Fix: the page says that the column is full.
    data = {"columns": [{"id": "a", "title": "Open", "cards": [{"id": f"k{index}", "title": f"Task {index}"} for index in range(4)]}, {"id": "b", "title": "Done", "cards": [{"id": "z", "title": "Last"}]}]}
    script = """
      const to = document.querySelectorAll(".bm-column-title")[0].getBoundingClientRect();
      return window.D2V.readDrag("columns.1.cards.0", {dx: 0, dy: 0, x: to.left + 40, y: to.top + 20});
    """
    (found,) = probe([make_case("board_mock", data, [(1, {"action": "show", "targets": ["a", "b", "z"]})], script)])
    harness.check("a full column says so", found == {"note": "Open is full: a column holds 4 cards"}, str(found))
