// Features: a project saved with the old words for an animation ("beats", "beat", "beat_number") still opens: the page reads the old names as
// the new ones, once, where a saved project is loaded; only the new names are ever written.
// Run: node --test studio/tests/retired_names.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {RETIRED_KEYS, upgradeRetiredNames} from "../web/src/retired_names.js";

test("a saved project with the old names opens with the new names, at every depth (defect)", () => {
  // Defect: renaming the word in the page made every project saved before it show no animations. Fix: one list of retired names, applied where a
  // project is loaded.
  const saved = {name: "Old", scenes: [{id: "s1", beats: [{words: "one", moves: [{beat: 2, to: "a"}]}], content: {flag: {beat_number: 1}}}]};
  assert.deepEqual(upgradeRetiredNames(saved), {
    name: "Old",
    scenes: [{id: "s1", animations: [{words: "one", moves: [{animation: 2, to: "a"}]}], content: {flag: {animation_number: 1}}}],
  });
});

test("a project that already has the new names is left as it is, and the new name wins when both are there", () => {
  const current = {scenes: [{animations: [{words: "x"}]}]};
  assert.deepEqual(upgradeRetiredNames(current), current);
  assert.deepEqual(upgradeRetiredNames({beats: [{words: "old"}], animations: [{words: "new"}]}), {animations: [{words: "new"}]});
});

test("a project saved with a concept and a taste opens with its playbook and its type", () => {
  assert.deepEqual(upgradeRetiredNames({concept: "who-is", videoStyle: "who-is-actor", taste: "film-set", tasteReason: "he lived on film sets"}),
                   {playbook: "who-is", videoStyle: "who-is-actor", videoType: "film-set", videoTypeReason: "he lived on film sets"});
});

test("the retired names are listed in one place, and values that are text or numbers are never touched", () => {
  assert.deepEqual(RETIRED_KEYS, {beats: "animations", beat: "animation", beat_number: "animation_number",
                                  concept: "playbook", taste: "videoType", tasteReason: "videoTypeReason"});
  assert.deepEqual(upgradeRetiredNames({words: "a beat of the drum", list: ["beat", 1, null]}), {words: "a beat of the drum", list: ["beat", 1, null]});
});
