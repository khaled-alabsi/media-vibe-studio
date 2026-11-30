// The functions behind a ready-made diagram's rows of names and numbers: each change keeps the two saved lists the same length
// and the name and the number of a row at the same place.
// Run: node --test studio/tests/diagram_pairs.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import path from "node:path";
import {fileURLToPath} from "node:url";
import {CHART_FIELD_DICT} from "../web/src/chalkboard_model.js";
import {PAIR_WORD_DICT, addShare, changeShareName, changeShareNumber, isPairedKind, listShareRows, makeNewShareName, moveShare,
        removeShare} from "../web/src/diagram_pairs.js";

const CONTRACT_FILE = path.resolve(path.dirname(fileURLToPath(import.meta.url)),
                                   "../../renderer_web/templates/chalkboard.contract.json");
const CHART_PROPERTIES = JSON.parse(readFileSync(CONTRACT_FILE, "utf8")).data_schema.properties.cells.items.properties.chart.properties;

test("a kind is paired exactly when its form lists both names and numbers", () => {
  const kindList = CHART_PROPERTIES.kind.enum;
  for (const kind of kindList) {
    const fieldList = CHART_FIELD_DICT[kind];
    assert.equal(isPairedKind(kind), fieldList.includes("names") && fieldList.includes("values"),
                 `${kind} is paired only when it lists names and numbers`);
  }
  assert.deepEqual(Object.keys(PAIR_WORD_DICT).sort(), ["bar_chart", "line_chart", "pie_chart"]);
});

test("the rows read two lists place by place, a missing place shown empty or zero", () => {
  assert.deepEqual(listShareRows(["A", "B", "C"], [50, 30, 20]), [{name: "A", number: 50}, {name: "B", number: 30}, {name: "C", number: 20}]);
  assert.deepEqual(listShareRows(["A", "B"], [50]), [{name: "A", number: 50}, {name: "B", number: 0}]);
  assert.deepEqual(listShareRows([], [4]), [{name: "", number: 4}]);
});

test("a changed number lands at its own place and the names stay as they were", () => {
  const nameList = ["A", "B", "C"];
  const valueList = [50, 30, 20];
  assert.deepEqual(changeShareNumber(nameList, valueList, 1, 35), {names: ["A", "B", "C"], values: [50, 35, 20]});
  assert.deepEqual(changeShareName(nameList, valueList, 2, "Hats"), {names: ["A", "B", "Hats"], values: [50, 30, 20]});
  assert.deepEqual([nameList, valueList], [["A", "B", "C"], [50, 30, 20]], "the lists it was given are not changed");
});

test("a change to a pair of unequal lists makes them equally long", () => {
  assert.deepEqual(changeShareNumber(["A", "B", "C"], [50], 0, 60), {names: ["A", "B", "C"], values: [60, 0, 0]});
  assert.deepEqual(changeShareName(["A"], [1, 2], 1, "B"), {names: ["A", "B"], values: [1, 2]});
});

test("adding a row adds a name and a number together", () => {
  assert.deepEqual(addShare(["A", "B", "C"], [50, 30, 20], "share"), {names: ["A", "B", "C", "D"], values: [50, 30, 20, 0]});
  assert.deepEqual(addShare(["Mon", "Tue"], [2, 4], "point"), {names: ["Mon", "Tue", "Point 3"], values: [2, 4, 0]});
  assert.deepEqual(addShare([], [], "bar"), {names: ["Bar 1"], values: [0]});
  assert.equal(makeNewShareName("Z", 27, "share"), "Share 27", "after Z no letter is left");
});

test("removing a row takes its name and its number", () => {
  assert.deepEqual(removeShare(["A", "B", "C"], [50, 30, 20], 1), {names: ["A", "C"], values: [50, 20]});
  assert.deepEqual(removeShare(["A"], [5], 0), {names: [], values: []});
});

test("moving a row swaps its name and its number with the next row's, and stops at an end", () => {
  assert.deepEqual(moveShare(["A", "B", "C"], [50, 30, 20], 0, 1), {names: ["B", "A", "C"], values: [30, 50, 20]});
  assert.deepEqual(moveShare(["A", "B", "C"], [50, 30, 20], 2, -1), {names: ["A", "C", "B"], values: [50, 20, 30]});
  assert.deepEqual(moveShare(["A", "B"], [1, 2], 0, -1), {names: ["A", "B"], values: [1, 2]});
  assert.deepEqual(moveShare(["A", "B"], [1, 2], 1, 1), {names: ["A", "B"], values: [1, 2]});
});

test("a name made for a new row fits the contract's longest name and the most rows", () => {
  const maxLength = CHART_PROPERTIES.names.items.maxLength;
  const maxItems = CHART_PROPERTIES.names.maxItems;
  for (const {one} of Object.values(PAIR_WORD_DICT)) {
    assert.ok(makeNewShareName("", maxItems, one).length <= maxLength, `a new ${one} fits ${maxLength} characters`);
  }
});
