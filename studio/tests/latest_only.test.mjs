// The page's slow requests: one at a time, then only the newest one (`latest_only.js`).
// Run: node --test studio/tests/latest_only.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {createLatestOnly} from "../web/src/latest_only.js";

// a stand-in server: it holds every request until the test answers it
function holdRequests() {
  const heldList = [];
  const run = (name) => new Promise((resolve, reject) => heldList.push({name, resolve, reject}));
  return {heldList, run};
}

test("five edits in a row keep one check open and send only the newest one after it defect", async () => {
  // Defect: every edit asked the server to draw the scene for its check, the server draws one at a time, and the waiting checks took
  // the browser's 6 connections, so a save came through only after a minute. Fix: one check is open, and only the newest one follows.
  const {heldList, run} = holdRequests();
  const ask = createLatestOnly(run);
  const answerList = ["one", "two", "three", "four", "five"].map((name) => ask(name));
  assert.deepEqual(heldList.map((held) => held.name), ["one"], "one request is open");
  heldList[0].resolve("drawn one");
  assert.deepEqual(await Promise.all(answerList.slice(0, 4)), ["drawn one", null, null, null], "the ones a newer edit took over answer nothing");
  assert.deepEqual(heldList.map((held) => held.name), ["one", "five"], "only the newest follows");
  heldList[1].resolve("drawn five");
  assert.equal(await answerList[4], "drawn five");
});

test("a request that fails says so to its own caller and lets the next one start", async () => {
  const {heldList, run} = holdRequests();
  const ask = createLatestOnly(run);
  const first = ask("one");
  const second = ask("two");
  heldList[0].reject(new Error("no answer"));
  await assert.rejects(first, /no answer/);
  heldList[1].resolve("drawn two");
  assert.equal(await second, "drawn two");
});

test("the editor asks for a scene's check through it defect", () => {
  // Defect and fix: as in the first test; this one holds the editor to it.
  const editor = readFileSync(new URL("../web/src/App.jsx", import.meta.url), "utf8");
  assert.match(editor, /createLatestOnly\(api\.checkScene\)/);
  assert.equal(editor.match(/api\.checkScene/g).length, 1, "no other place of the editor sends a check of its own");
});
