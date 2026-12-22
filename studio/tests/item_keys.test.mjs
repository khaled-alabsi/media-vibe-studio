// A card of a list's form follows its item when others are added, removed or moved.
// Run: node --test studio/tests/item_keys.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {followItemKeys} from "../web/src/item_keys.js";

const row = (id, label = id) => ({id, label});

test("a card keeps its item when a new one comes in before it defect", () => {
  // Defect: a row added before another showed that one's numbers, since the cards were told apart by their place.
  // Fix: a card belongs to its item, by the item itself or its id.
  const [first, second] = [row("build"), row("round")];
  const before = followItemKeys(null, [first, second]);
  const added = followItemKeys(before, [first, row("new"), {...second}]);
  assert.deepEqual([added.keyList[0], added.keyList[2]], before.keyList);
  assert.equal(before.keyList.includes(added.keyList[1]), false);
  const removed = followItemKeys(added, [added.itemList[1], added.itemList[2]]);
  assert.deepEqual(removed.keyList, added.keyList.slice(1));
  const later = followItemKeys(removed, [...removed.itemList, row("late")]);
  assert.equal(new Set([...added.keyList, later.keyList[2]]).size, 4, "a new card never takes the key of a removed one");
});

test("two items that change places take their cards along", () => {
  const before = followItemKeys(null, [row("a"), row("b")]);
  assert.deepEqual(followItemKeys(before, [before.itemList[1], before.itemList[0]]).keyList, [...before.keyList].reverse());
});

test("a card stays while its item's words or its id are typed", () => {
  const before = followItemKeys(null, [row("a"), row("b")]);
  assert.deepEqual(followItemKeys(before, [row("a"), row("bc")]).keyList, before.keyList);
  const words = followItemKeys(null, ["one", "two"]);
  assert.deepEqual(followItemKeys(words, ["one", "tw"]).keyList, words.keyList);
  assert.equal(followItemKeys(before, before.itemList), before);
});
