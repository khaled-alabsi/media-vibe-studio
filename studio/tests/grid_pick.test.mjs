// A grid of numbers changed on the picture (a heat map): its rows and columns are added, moved and removed with their numbers, and
// a number stays under its row and its column. Also the box beside a number that takes words. Run: node --test studio/tests/grid_pick.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {addBeside, findWordsPath, isLoneItem, moveFieldItem, removeFieldItem, sayOrderUnseen} from "../web/src/field_pick.js";

const schema = {properties: {
  rows: {type: "array", items: {type: "string"}}, columns: {type: "array", items: {type: "string"}},
  values: {type: "array", items: {type: "array", items: {type: "number"}}, grid_of: {rows: "rows", columns: "columns"}},
  blocks: {type: "array", items: {type: "object", properties: {value: {type: "number", words_into: "text"}, text: {type: "string"}}}},
}};
const data = {rows: ["Mon", "Tue"], columns: ["8", "9"], values: [[1, 2], [3, 4]]};

test("a row or a column added, moved or removed on the picture takes its numbers along defect", () => {
  // Defect: the picture's bar changed only the names, so every number after the place stood under the wrong name. Fix: the grid
  // follows its two lists on the picture as it does in the form.
  assert.deepEqual(addBeside(data, "rows.0", "rows", schema).data, {...data, rows: ["Mon", "New", "Tue"], values: [[1, 2], [0, 0], [3, 4]]});
  assert.deepEqual(addBeside(data, "columns.0", "columns", schema).data, {...data, columns: ["8", "New", "9"], values: [[1, 0, 2], [3, 0, 4]]});
  assert.deepEqual(removeFieldItem(data, "rows.0", schema), {...data, rows: ["Tue"], values: [[3, 4]]});
  assert.deepEqual(removeFieldItem(data, "columns.0", schema), {...data, columns: ["9"], values: [[2], [4]]});
  assert.deepEqual(moveFieldItem(data, "rows.0", "rows.1", schema), {...data, rows: ["Tue", "Mon"], values: [[3, 4], [1, 2]]});
  assert.deepEqual(moveFieldItem(data, "columns.1", "columns.0", schema), {...data, columns: ["9", "8"], values: [[2, 1], [4, 3]]});
});

test("a number of a grid is typed, never added, removed or pulled to another place", () => {
  assert.equal(addBeside(data, "values.0.1", "values", schema), null);
  assert.equal(removeFieldItem(data, "values.0.1", schema), null);
  assert.equal(sayOrderUnseen(schema, "values.0.1"), "A number stays under its row and its column. Double-click it to type another");
  assert.equal(sayOrderUnseen(schema, "rows.1"), "");
});

test("a grid's number and an action's value stand alone, a row does not", () => {
  assert.deepEqual(["values.0.1", "animations.0.events.1", "rows.1", "blocks.0"].map((path) => isLoneItem(schema, path)), [true, true, false, false]);
});

test("a value under another list's name is never added or taken out alone", () => {
  const screen = {properties: {players: {type: "array", items: {type: "object", properties: {name: {type: "string"}}}},
                               rows: {type: "array", items: {type: "object", properties: {values: {type: "array", follows_places: "players", items: {type: "object", properties: {text: {type: "string"}}}}}}}}};
  const scores = {players: [{name: "Ana"}, {name: "Ben"}], rows: [{values: [{text: "1"}, {text: "2"}]}]};
  assert.equal(isLoneItem(screen, "rows.0.values.1"), true);
  assert.equal(addBeside(scores, "rows.0.values.1", "text", screen), null);
  assert.equal(removeFieldItem(scores, "rows.0.values.1", screen), null);
  assert.equal(isLoneItem(screen, "rows.0"), false);
});

test("the box for words typed in a number's place is the one the tool names", () => {
  assert.equal(findWordsPath(schema, "blocks.1.value"), "blocks.1.text");
  assert.equal(findWordsPath(schema, "blocks.1.text"), "");
});
