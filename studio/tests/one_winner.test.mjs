// A comparison of two has one winner: lighting a side replaces the side lit before in the same action.
// Run: node --test studio/tests/one_winner.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";

test("the winner action of a two sided comparison takes one side defect", () => {
  // Defect: pressing a second name added a second WINNER ribbon.
  for (const name of ["versus", "face_off"]) {
    const contract = JSON.parse(readFileSync(new URL(`../../renderer_web/templates/${name}.contract.json`, import.meta.url), "utf8"));
    assert.equal(contract.actions.highlight.max_targets, 1, name);
  }
});
