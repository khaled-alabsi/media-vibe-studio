// The chalkboard arranged by hand: a pull of one thing leaves every other one where and as large as it was, and a line alone is a board.
// Run: node --test studio/tests/board_by_hand.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {isArrangedByHand, keepOthersInPlace, setItemPlace} from "../web/src/board_move.js";
import {canDrawBoard} from "../web/src/chalkboard_model.js";

const DATA = {cells: [{id: "rain", text: "Rain", stage: 1}, {id: "sales", chart: {kind: "bar_chart"}, stage: 2, move: [0.1, 0]}, {id: "old", text: "Old", stage: 1, at: [0.9, 0.9]},
                      {id: "far", text: "Far", stage: 1, part: "Part 2"}],
              sentences: [{id: "s", text: "It rains."}], parts: ["Part 1", "Part 2"]};
const PLACES = {"cell:rain": {at: [0.2, 0.2], size: 1.2}, "cell:sales": {at: [0.5, 0.5], size: 0.6}, "cell:old": {at: [0.9, 0.9], size: 0.8},
                "cell:far": {at: [0.5, 0.5], size: 1}, "sentence:s": {at: [0.5, 0.9], size: 0.5}};

test("a pulled thing keeps its size, and every other thing of its part stays where it was and as large defect", () => {
  // Defect: the board laid out and sized again what was left in its rows, so a pull of one word moved the others and a pulled chart doubled in size.
  // Fix: the pull writes the place and the size of the pulled thing and of all the others on its part of the board.
  const item = {kind: "cell", id: "rain"};
  const moved = keepOthersInPlace(setItemPlace(DATA, item, [0.3, 0.7], 1.2), item, PLACES);
  const placeOfId = Object.fromEntries([...moved.cells, ...moved.sentences].map(({id, at, size, move}) => [id, {at, size, move}]));
  assert.deepEqual(placeOfId.rain, {at: [0.3, 0.7], size: 1.2, move: undefined});
  assert.deepEqual(placeOfId.sales, {at: [0.5, 0.5], size: 0.6, move: undefined}, "its old move goes into the place");
  assert.deepEqual(placeOfId.old, {at: [0.9, 0.9], size: 0.8, move: undefined}, "a place from before sizes were kept gets its size");
  assert.deepEqual(placeOfId.s, {at: [0.5, 0.9], size: 0.5, move: undefined});
  assert.deepEqual(placeOfId.far, {at: undefined, size: undefined, move: undefined}, "another part of the board is laid out by itself");
  assert.deepEqual(keepOthersInPlace(DATA, item, {}).cells, DATA.cells, "nothing the page did not say is written");
});

test("a thing put back where the board puts it has neither place nor size", () => {
  const item = {kind: "cell", id: "rain"};
  assert.deepEqual(setItemPlace(setItemPlace(DATA, item, [0.3, 0.7], 1.2), item, undefined).cells[0], DATA.cells[0]);
});

test("a board counts as arranged by hand on the part where a thing was put somewhere", () => {
  assert.equal(isArrangedByHand(DATA, undefined), true);
  assert.equal(isArrangedByHand(DATA, "Part 1"), true, "the first part by its name");
  assert.equal(isArrangedByHand(DATA, "Part 2"), false);
});

test("a line or a sentence alone is a board to draw defect", () => {
  // Defect: a line drawn on an empty board was not shown, since a board without a word counted as empty.
  assert.equal(canDrawBoard({cells: [], drawings: [{id: "line", points: [[0.1, 0.1], [0.5, 0.5]]}]}), true);
  assert.equal(canDrawBoard({cells: [], sentences: [{id: "s", text: "It rains."}]}), true);
  assert.equal(canDrawBoard({cells: []}), false);
});
