// Features: the length line of the "Make a Short from this video" dialog. Run: node --test studio/tests/short_length.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {sayDuration, sayShortLength, sumSceneSeconds} from "../web/src/short_model.js";

const scene = (words) => ({animations: [{words, mood: "calm", events: []}]});

test("a length is said in seconds, or in minutes and seconds", () => {
  assert.equal(sayDuration(45.2), "45 s");
  assert.equal(sayDuration(125), "2 min 5 s");
  assert.equal(sayDuration(180), "3 min 0 s");
});

test("the ticked scenes' spoken seconds are summed from their words, in the numbers asked", () => {
  const project = {scenes: [scene("one two three four five six"), scene(""), scene("a b c")]};

  assert.equal(sumSceneSeconds(project, []), 0);
  assert.ok(Math.abs(sumSceneSeconds(project, [1]) - (6 / 3.1 + 0.63)) < 1e-9);
  assert.ok(Math.abs(sumSceneSeconds(project, [3, 2]) - (3 / 3.1 + 0.63 + 2.0 + 0.63)) < 1e-9);
});

test("the line warns when the kept scenes pass 3 minutes, and only says so: nothing is refused", () => {
  assert.deepEqual(sayShortLength(0, 0), {text: "No scene is ticked yet.", isOver: false});
  assert.deepEqual(sayShortLength(150, 2), {text: "The ticked scenes speak for about 2 min 30 s, within the 3 min 0 s a Short may last on YouTube.", isOver: false});
  assert.deepEqual(sayShortLength(180, 3).isOver, false);
  assert.deepEqual(sayShortLength(200, 4), {text: "The ticked scenes speak for about 3 min 20 s, 20 s over the 3 min 0 s a Short may last on YouTube.", isOver: true});
});
