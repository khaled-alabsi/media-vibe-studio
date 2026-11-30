"""The `terminal` page in the studio's live view: its lines start at the top of the window as in a real terminal, so a line
added does not move the others; the one cursor stands at the last command shown; and a line dragged up or down on the live view
moves to the place where it is dropped (the page hands back the new `lines` list, each line keeping its id). Set
`D2V_PAGES_UNDER_TEST` to a copy of the pages as they were to see each test fail on them."""

from support import harness
from support.page_probe import TALL, WIDE, make_case, probe

LINE_LIST = [{"id": "c1", "kind": "command", "text": "ls -la"}, {"id": "o1", "kind": "output", "text": "total 8"},
             {"id": "c2", "kind": "command", "text": "git status"}, {"id": "o2", "kind": "output", "text": "clean"}]
SHORT_LIST = LINE_LIST[:2]
TYPE_ALL = [(1, {"action": "type", "targets": ["c1", "o1", "c2", "o2"]})]
TYPE_SHORT = [(1, {"action": "type", "targets": ["c1", "o1"]})]

ROWS_SCRIPT = """
  const body = document.querySelector(".terminal-body");
  const rowList = [...document.querySelectorAll(".terminal-line")];
  const bodyBox = body.getBoundingClientRect();
  return {bodyTop: bodyBox.top, rowTopList: rowList.map((row) => row.getBoundingClientRect().top),
          rowHeightList: rowList.map((row) => row.getBoundingClientRect().height),
          cursorRowList: [...document.querySelectorAll(".terminal-cursor")].map((cursor) => rowList.indexOf(cursor.closest(".terminal-line")))};
"""

# a drop of line `field` with the pointer at the middle of line `target`'s box, shifted by `shift` pixels down
DRAG_SCRIPT = """
  const rowList = [...document.querySelectorAll(".terminal-line")];
  const drop = (field, fromIndex, targetIndex, shift) => {
    const from = rowList[fromIndex].getBoundingClientRect();
    const to = rowList[targetIndex].getBoundingClientRect();
    const y = to.top + to.height / 2 + shift;
    const result = window.D2V.canDrag() ? window.D2V.readDrag(field, {dx: 0, dy: y - (from.top + from.height / 2), x: from.left + 20, y}) : "no drag";
    return result && result.lines ? result.lines.map((line) => line.id) : result;
  };
  return {firstBelowLast: drop("lines.0", 0, 3, 10), lastAboveFirst: drop("lines.3", 3, 0, -10), inPlace: drop("lines.1", 1, 1, 0),
          textField: drop("lines.2.text", 2, 0, -10), outsideLines: drop("title", 2, 0, -10)};
"""


def make_rows_case(data_list, events, frame):
    return make_case("terminal", {"title": "bash", "prompt": "$", "lines": data_list}, events, ROWS_SCRIPT, resolution=frame)


def test_the_lines_start_at_the_top_of_the_window_and_stay_put_when_a_line_is_added_defect():
    # Defect: in the tall frame the lines were spread over the whole window height, so a line added moved every other line and
    # a tap on the first line missed. Fix: the lines start at the top, one line height apart, whatever their number.
    wide_two, wide_four, tall_two, tall_four = probe([make_rows_case(SHORT_LIST, TYPE_SHORT, WIDE), make_rows_case(LINE_LIST, TYPE_ALL, WIDE),
                                                      make_rows_case(SHORT_LIST, TYPE_SHORT, TALL), make_rows_case(LINE_LIST, TYPE_ALL, TALL)])
    for frame_name, two, four in (("wide", wide_two, wide_four), ("tall", tall_two, tall_four)):
        if not (two and four):
            continue
        harness.check(f"the first line stays where it was when two more are added, {frame_name} frame",
                      abs(two["rowTopList"][0] - four["rowTopList"][0]) < 1 and abs(two["rowTopList"][1] - four["rowTopList"][1]) < 1,
                      str([two["rowTopList"], four["rowTopList"]]))
        harness.check(f"the lines follow one another with no gap, {frame_name} frame",
                      all(abs(four["rowTopList"][index + 1] - four["rowTopList"][index] - four["rowHeightList"][index]) < 1.5 for index in range(3)),
                      str([four["rowTopList"], four["rowHeightList"]]))
        harness.check(f"the first line is near the top of the window's text area, {frame_name} frame",
                      four["rowTopList"][0] - four["bodyTop"] < 60, str([four["bodyTop"], four["rowTopList"]]))


def test_the_one_cursor_stands_on_the_last_command_shown():
    # Guard: the cursor is on the latest command typed and nowhere else, and it is not left on an earlier command.
    (found,) = probe([make_rows_case(LINE_LIST, TYPE_ALL, TALL)])
    if not found:
        return
    harness.check("one cursor, at the end of the second command", found["cursorRowList"] == [2], str(found["cursorRowList"]))


def test_a_line_dragged_on_the_live_view_moves_to_where_it_is_dropped_defect():
    # Defect: a drag of a terminal line on the live view did nothing; lines could only be moved with the arrows in the form.
    # Fix: the page's drag hands back the `lines` list with the line at its new place, every line keeping its id.
    wide, tall = probe([make_case("terminal", {"title": "bash", "prompt": "$", "lines": LINE_LIST}, TYPE_ALL, DRAG_SCRIPT, resolution=frame)
                        for frame in (WIDE, TALL)])
    for frame_name, found in (("wide", wide), ("tall", tall)):
        if not found:
            continue
        harness.check(f"the first line dropped below the last goes last, {frame_name} frame", found["firstBelowLast"] == ["o1", "c2", "o2", "c1"], str(found))
        harness.check(f"the last line dropped above the first goes first, {frame_name} frame", found["lastAboveFirst"] == ["o2", "c1", "o1", "c2"], str(found))
        harness.check(f"a line dropped where it stands changes nothing, {frame_name} frame", found["inPlace"] is None, str(found))
        harness.check(f"a drag that starts on something else than a line changes nothing, {frame_name} frame",
                      found["textField"] is None and found["outsideLines"] is None, str(found))
