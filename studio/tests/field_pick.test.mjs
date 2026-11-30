// A thing tapped on a tool's drawing is an item of the scene's data, named by its dotted path ("nodes.2"); these read its
// words, write them, and remove the item, without touching the rest of the data.
// Run: node --test studio/tests/field_pick.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {readFieldValue, writeFieldValue, removeFieldItem} from "../web/src/field_pick.js";

const data = {centre: {label: "Food", children: [{id: "veg", label: "Vegetables", children: [{id: "kale", label: "Kale"}]}, {id: "fruit", label: "Fruit"}]},
              nodes: [{id: "a", label: "Start"}, {id: "b", label: "Stop"}]};

test("the words at a path are read, nested lists included", () => {
  assert.equal(readFieldValue(data, "nodes.1.label"), "Stop");
  assert.equal(readFieldValue(data, "centre.children.0.children.0.label"), "Kale");
  assert.equal(readFieldValue(data, "nodes.7.label"), undefined, "a path the data does not hold reads as nothing");
});

test("writing words at a path changes only that value, and leaves the old data as it was", () => {
  const changed = writeFieldValue(data, "centre.children.1.label", "Fruits");
  assert.equal(changed.centre.children[1].label, "Fruits");
  assert.equal(data.centre.children[1].label, "Fruit", "the old data is not changed");
  assert.equal(changed.nodes, data.nodes, "an untouched part is the same object");
});

test("removing the item at a path takes it out of its list; a path that is not a list item removes nothing", () => {
  const changed = removeFieldItem(data, "centre.children.0");
  assert.deepEqual(changed.centre.children.map((child) => child.id), ["fruit"]);
  assert.equal(data.centre.children.length, 2);
  assert.equal(removeFieldItem(data, "centre"), null, "the centre is no list item");
  assert.equal(removeFieldItem(data, "nodes.9"), null, "an item the list does not hold");
});
