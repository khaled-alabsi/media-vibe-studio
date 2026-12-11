// A table's cells follow its column titles (`follows_places: "columns"` on a row's cells): a title removed, moved or added takes its
// cell of every row with it, a new row comes with one empty cell per title, and each cell is headed by its title.
import assert from "node:assert/strict";
import {test} from "node:test";
import {readFileSync} from "node:fs";

import {findPlaceNames, followPlaces} from "../web/src/schema_rules.js";

const SCHEMA = JSON.parse(readFileSync(new URL("../../renderer_web/templates/results_table.contract.json", import.meta.url), "utf8")).data_schema;
const DATA = {columns: ["Baker", "Works", "Partly"],
              rows: [{id: "a", cells: ["Anna", "13", "1"]}, {id: "b", cells: ["Ben", "12", "2"]}]};

const cellsOf = (data) => data.rows.map((row) => row.cells);

test("removing a column title removes that cell of every row defect", () => {
  // Defect: after "Baker" was removed the titles stood over the old cells, so "Works" headed the names.
  const changed = {...DATA, columns: DATA.columns.slice(1)};
  assert.deepEqual(cellsOf(followPlaces(SCHEMA, changed, "columns", {kind: "remove", index: 0})), [["13", "1"], ["12", "2"]]);
});

test("moving a column title moves that cell of every row with it", () => {
  const changed = {...DATA, columns: ["Works", "Baker", "Partly"]};
  assert.deepEqual(cellsOf(followPlaces(SCHEMA, changed, "columns", {kind: "move", index: 1, direction: -1})),
                   [["13", "Anna", "1"], ["12", "Ben", "2"]]);
});

test("a new column title gives every row an empty cell to type defect", () => {
  // Defect: a number 0 was put in a cell that takes words, and before that the cell was missing.
  const changed = {...DATA, columns: [...DATA.columns, "Broken"]};
  assert.deepEqual(cellsOf(followPlaces(SCHEMA, changed, "columns", {kind: "add", index: 3})),
                   [["Anna", "13", "1", ""], ["Ben", "12", "2", ""]]);
});

test("a new row comes with one empty cell for each column title defect", () => {
  // Defect: a new row had one cell for five columns and was drawn as an empty stripe.
  const changed = {...DATA, rows: [...DATA.rows, {id: "c", cells: [""]}]};
  assert.deepEqual(cellsOf(followPlaces(SCHEMA, changed, "rows", {kind: "add", index: 2}))[2], ["", "", ""]);
});

test("a cell is headed by the title of its column", () => {
  const cells = SCHEMA.properties.rows.items.properties.cells;
  assert.deepEqual(findPlaceNames(cells, SCHEMA, DATA), ["Baker", "Works", "Partly"]);
});
