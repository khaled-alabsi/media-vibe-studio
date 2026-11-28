// Moving a thing on the chalkboard: what a drag or an arrow key writes into the scene.
// Run: node --test studio/tests/board_move.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {addMove, isMovableKind, readItemMove, sayMove, setItemMove, stepMove} from "../web/src/board_move.js";

test("a drag of 192 px right and 54 px up on a 1920 x 1080 frame is a tenth across and a twentieth up", () => {
  assert.deepEqual(addMove(undefined, 192, -54, 1920, 1080), [0.1, -0.05]);
});

test("a drag adds to where the thing was moved before", () => {
  assert.deepEqual(addMove([0.1, 0.1], 96, 0, 1920, 1080), [0.15, 0.1]);
});

test("a drag back to the board's own place leaves no move in the scene", () => {
  assert.equal(addMove([0.05, 0], -96, 0, 1920, 1080), undefined);
});

test("a drag past the frame stops at the contract's bound of one whole frame", () => {
  assert.deepEqual(addMove([0.9, 0], 960, 0, 1920, 1080), [1, 0]);
});

test("an arrow key steps a hundredth, with Shift a twentieth; another key does nothing", () => {
  assert.deepEqual(stepMove(undefined, "ArrowRight", false), [0.01, 0]);
  assert.deepEqual(stepMove([0.01, 0], "ArrowDown", true), [0.01, 0.05]);
  assert.equal(stepMove(undefined, "Enter", false), null);
});

test("words, formulas, diagrams and sentences move; arrows, headings and the title do not", () => {
  assert.deepEqual(["cell", "sentence", "arrow", "part", "board"].map(isMovableKind), [true, true, false, false, false]);
});

test("a move is written on the picked thing only, and taken off again when it is put back", () => {
  const data = {cells: [{id: "ich", text: "ich"}, {id: "du", text: "du"}], sentences: [{id: "s", text: "ich + du"}]};
  const moved = setItemMove(data, {kind: "cell", id: "du"}, [0.1, 0]);
  assert.deepEqual(moved.cells, [{id: "ich", text: "ich"}, {id: "du", text: "du", move: [0.1, 0]}]);
  assert.deepEqual(readItemMove(moved, {kind: "cell", id: "du"}), [0.1, 0]);
  assert.deepEqual(setItemMove(moved, {kind: "cell", id: "du"}, undefined).cells[1], {id: "du", text: "du"});
  assert.deepEqual(setItemMove(data, {kind: "sentence", id: "s"}, [0, 0.2]).sentences[0].move, [0, 0.2]);
});

test("a move is said as how far right or left and up or down, in hundredths of the frame", () => {
  assert.equal(sayMove([0.05, -0.02]), "5% right, 2% up of the frame");
  assert.equal(sayMove([-0.1, 0]), "10% left of the frame");
  assert.equal(sayMove([0, 0.3]), "30% down of the frame");
  assert.equal(sayMove(undefined), "");
});
