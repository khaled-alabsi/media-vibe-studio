// An Undo notice for a ticked or unticked thing names the action it belongs to.
// Run: node --test studio/tests/undo_words.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {sayTargetChange} from "../web/src/undo_words.js";

test("a thing ticked in an action is named with that action's menu words", () => {
  // Defect: ticking the pie chart in a "Points at" action read "Pie chart added to animation 4", though the pie was
  // already on the board.
  assert.equal(sayTargetChange({addedName: "Pie chart", actionWords: "Points at", where: "animation 4"}),
               'Pie chart chosen for "Points at" in animation 4');
});

test("a thing unticked, and a change with neither, keep their own words", () => {
  assert.equal(sayTargetChange({takenName: "Fruit", actionWords: "Show", where: "animation 2"}), 'Fruit taken off "Show" in animation 2');
  assert.equal(sayTargetChange({where: "animation 1"}), "Action of animation 1 changed");
  assert.equal(sayTargetChange({addedName: "Fruit", where: "animation 1"}), "Fruit chosen for the action in animation 1");
});
