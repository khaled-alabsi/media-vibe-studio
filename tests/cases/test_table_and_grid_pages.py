"""The results table and the heat map as a person sees and picks them on the live view: an empty cell is a box of its own, a column is picked by its
title, a long cell takes more lines and leaves the others as they are, and the numbers of a grid grow with their cells. Set `D2V_PAGES_UNDER_TEST` to a
copy of the pages as they were to see each test fail on them."""

import json
import sys

import config
from support import harness
from support.page_probe import TALL, WIDE, make_case, probe

READ_SCRIPT = """
  const rectOf = (element) => { const {left, right, top, bottom, width, height} = element.getBoundingClientRect(); return {left, right, top, bottom, width, height}; };
  const scaleOf = (element) => element.offsetWidth > 0 ? element.getBoundingClientRect().width / element.offsetWidth : 1;
  const read = (selector) => [...document.querySelectorAll(selector)].map((element) => { const range = document.createRange(); range.selectNodeContents(element); return {
    text: element.textContent, field: element.getAttribute("data-field"), textField: element.getAttribute("data-field-text"), box: rectOf(element), words: rectOf(range),
    fontSize: parseFloat(getComputedStyle(element).fontSize) * scaleOf(element), background: getComputedStyle(element).backgroundColor, border: parseFloat(getComputedStyle(element).borderTopWidth)}; });
"""
TABLE_SCRIPT = READ_SCRIPT + 'return {cells: read(".is-body .results-cell"), titles: read(".results-head .results-cell"), rows: read(".results-row")};'
GRID_SCRIPT = READ_SCRIPT + 'return {cells: read(".cell"), columns: read(".column-label"), ends: read(".legend-end"), frames: read(".frame")};'
SHOW = [(1, {"action": "show"})]
TABLE = {"columns": ["Model", "Works", "Partly", "Broken"],
         "rows": [{"id": "a", "cells": ["Claude Haiku", "13", "1", "0"]}, {"id": "b", "cells": ["HotRod Q2", "", "2", "0"]}, {"id": "c", "cells": ["Qwen3.6", "0", "7", "7"]}]}
GRID = {"rows": ["North", "South"], "columns": ["Jan", "Jul"], "values": [[2, 18], [9, 27]], "unit": "°"}


def _find(part_list: list[dict], text_field: str) -> dict:
    return next(part for part in part_list if part["textField"] == text_field)


def test_an_empty_cell_and_a_column_title_are_things_to_pick_defect():
    # Defect: an empty cell had no height, so a double-click on it typed over the row's name; a column's title picked nothing.
    # Fix: an empty cell is as high as a line of words, and each title carries the mark of its column.
    for frame, found in zip((WIDE, TALL), probe([make_case("results_table", TABLE, SHOW, TABLE_SCRIPT, resolution=frame) for frame in (WIDE, TALL)])):
        if found:
            empty = _find(part_list=found["cells"], text_field="rows.1.cells.1")
            harness.check(f"{frame}: the empty cell is a line high and as wide as its column", empty["box"]["height"] >= 30 and empty["box"]["width"] >= 60, str(empty["box"]))
            harness.check(f"{frame}: each title is its column", [title["field"] for title in found["titles"]] == [f"columns.{place}" for place in range(4)], str(found["titles"]))


def test_a_press_on_a_cell_meets_that_cell_defect():
    # Defect: the light of a row lay over its cells, unseen until the row is lit, so a press on any cell met the row and picked its name.
    # Fix: the light takes no press.
    script = """return [...document.querySelectorAll(".is-body .results-cell")].map((cell) => { const {left, top, width, height} = cell.getBoundingClientRect();
      const met = document.elementsFromPoint(left + width / 2, top + height / 2)[0]?.closest("[data-field-text]");
      return [cell.getAttribute("data-field-text"), met?.getAttribute("data-field-text")]; });"""
    lit = [*SHOW, (2, {"action": "highlight", "targets": ["b"]})]
    for frame, events in ((WIDE, SHOW), (TALL, SHOW), (WIDE, lit)):
        (found,) = probe([make_case("results_table", TABLE, events, script, resolution=frame)])
        if found:
            wrong_list = [pair for pair in found if pair[0] != pair[1]]
            harness.check(f"{frame}, {len(events)} events: each of the 12 cells is met at its middle", len(found) == 12 and not wrong_list, str(wrong_list))


def test_one_long_cell_leaves_the_rest_of_the_table_as_it_is_defect():
    # Defect: one long cell shrank every word of the table to 26 px and turned its column of numbers to the left. Fix: the long cell alone takes more lines.
    long_table = {**TABLE, "rows": [TABLE["rows"][0], {"id": "b", "cells": ["HotRod Q2", "12 of them after the second build", "2", "0"]}, TABLE["rows"][2]]}
    for frame in (WIDE, TALL):
        plain, worded = probe([make_case("results_table", data, SHOW, TABLE_SCRIPT, resolution=frame) for data in (TABLE, long_table)])
        if not (plain and worded):
            continue
        number, same = (_find(part_list=found["cells"], text_field="rows.0.cells.1") for found in (plain, worded))
        harness.check(f"{frame}: the other cells keep at least 85% of their size", same["fontSize"] >= 0.85 * number["fontSize"], f"{same['fontSize']} of {number['fontSize']}")
        harness.check(f"{frame}: the numbers stay at the right of their column", same["box"]["right"] - same["words"]["right"] < 60, str(same))
        long_cell = _find(part_list=worded["cells"], text_field="rows.1.cells.1")
        lines = round(long_cell["words"]["height"] / (long_cell["fontSize"] * 1.15))
        harness.check(f"{frame}: the long cell takes 2 to 4 lines and stays in its row", 2 <= lines <= 4 and long_cell["box"]["bottom"] <= worded["rows"][2]["box"]["bottom"] + 1, f"{lines} {long_cell}")
        harness.check(f"{frame}: the table stays in the frame", all(0 <= row["box"]["left"] and row["box"]["right"] <= frame[0] and row["box"]["bottom"] <= frame[1] for row in worded["rows"]))


def test_the_first_words_of_a_new_column_leave_the_other_cells_as_they_are_defect():
    # Defect: a sentence typed into a new, still empty column shrank every number of the table to about half.
    # Fix: a cell alone in its column is measured against the column's title.
    fresh = {**TABLE, "rows": [{"id": "a", "cells": ["Claude Haiku", "13", "", "0"]}, {"id": "b", "cells": ["HotRod Q2", "12", "", "0"]}]}
    filled = {**fresh, "rows": [{"id": "a", "cells": ["Claude Haiku", "13", "42 words a second in the longest test", "0"]}, fresh["rows"][1]]}
    for frame in (WIDE, TALL):
        plain, worded = probe([make_case("results_table", data, SHOW, TABLE_SCRIPT, resolution=frame) for data in (fresh, filled)])
        if plain and worded:
            before, after = (_find(part_list=found["cells"], text_field="rows.0.cells.1")["fontSize"] for found in (plain, worded))
            harness.check(f"{frame}: the numbers keep at least 85% of their size", after >= 0.85 * before, f"{after} of {before}")
            long_cell = _find(part_list=worded["cells"], text_field="rows.0.cells.2")
            harness.check(f"{frame}: the words stand at the left of their column", long_cell["words"]["left"] - long_cell["box"]["left"] < 60, str(long_cell))


def test_an_empty_cell_of_a_grid_has_no_number_and_no_colour_defect():
    # Defect: a new column was filled with 0, the lowest colour, and the scale began at 0. Fix: an empty cell is drawn without number and colour, and the
    # scale counts the numbers that are there.
    data = {**GRID, "columns": ["Jan", "Oct", "Jul"], "values": [[2, None, 18], [9, None, 27]]}
    found, blank = probe([make_case("heat_map", data, SHOW, GRID_SCRIPT), make_case("heat_map", {**GRID, "values": [[None, None], [None, None]]}, SHOW, GRID_SCRIPT)])
    if found:
        empty = _find(part_list=found["cells"], text_field="values.0.1")
        harness.check("the empty cell has no words", empty["text"] == "", str(empty))
        harness.check("it has no colour", empty["background"] in ("rgba(0, 0, 0, 0)", "transparent"), empty["background"])
        harness.check("the scale still runs from 2 to 27", [end["text"] for end in found["ends"]] == ["2°", "27°"], str(found["ends"]))
    if blank:
        harness.check("a grid with no number yet is drawn, with no ends of a scale", len(blank["cells"]) == 4 and all(end["text"] == "" for end in blank["ends"]), str(blank["ends"]))


def test_the_numbers_of_a_grid_grow_with_their_cells_and_a_long_name_fits_defect():
    # Defect: 28 px numbers stood in cells of 650 x 320 px, and a column's name was cut at 8 letters. Fix: the numbers grow with their cells, and a name of 12
    # letters shrinks to its column.
    months = {"rows": ["North", "South"], "columns": ["September", "Oct", "Nov", "Dec", "Jan", "Wintermonths"], "values": [[2, 18, 3, 4, 5, 6], [9, 27, 8, 7, 1234.5, 5]]}
    small, large, tall = probe([make_case("heat_map", months, SHOW, GRID_SCRIPT), make_case("heat_map", GRID, SHOW, GRID_SCRIPT), make_case("heat_map", months, SHOW, GRID_SCRIPT, resolution=TALL)])
    if large:
        harness.check("the numbers of four large cells are at least 80 px", all(cell["fontSize"] >= 80 for cell in large["cells"]), str(large["cells"][0]))
    for name, found in (("wide", small), ("tall", tall)):
        if found:
            harness.check(f"{name}: every number fits its cell", all(cell["words"]["width"] <= cell["box"]["width"] - 4 for cell in found["cells"] if cell["text"]), str(found["cells"][10]))
            label_list = sorted(found["columns"], key=lambda label: label["box"]["left"])
            harness.check(f"{name}: no column's name touches the next", all(left["words"]["right"] < right["words"]["left"] for left, right in zip(label_list, label_list[1:])),
                          str([(label["text"], label["words"]["left"], label["words"]["right"]) for label in label_list]))
            harness.check(f"{name}: a name stands above its cells", all(label["box"]["bottom"] <= found["cells"][0]["box"]["top"] for label in label_list), str(label_list[0]))


def test_the_frame_round_a_cell_is_seen_defect():
    # Defect: the frame round a lit cell was 5 px thin. Fix: 9 px unless the scene sets another.
    (found,) = probe([make_case("heat_map", GRID, [*SHOW, (2, {"action": "highlight", "targets": ["South|Jul"]})], GRID_SCRIPT)])
    if found:
        harness.check("the frame is 9 px", [frame["border"] for frame in found["frames"]] == [9], str(found["frames"]))


def test_a_grid_with_an_empty_cell_is_a_valid_scene_defect():
    schema = json.loads((config.WEB_TEMPLATES_DIR / "heat_map.contract.json").read_text(encoding="utf-8"))["data_schema"]
    harness.check("the contract takes null for a number", schema["properties"]["values"]["items"]["items"]["type"] == ["number", "null"])


if __name__ == "__main__":
    harness.run_module(sys.modules[__name__])
