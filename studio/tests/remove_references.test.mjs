// Removing a thing on the picture takes what points at it along, so the drawing never names a thing that is gone.
// Run: node --test studio/tests/remove_references.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {removeFieldItem} from "../web/src/field_pick.js";

test("a removed box takes its arrows with it defect", () => {
  // Defect: the box went and its edges stayed, so the page refused the whole drawing.
  const data = {nodes: [{id: "a"}, {id: "b"}, {id: "c"}], edges: [{from: "a", to: "b"}, {from: "b", to: "c"}, {from: "a", to: "c"}]};
  assert.deepEqual(removeFieldItem(data, "nodes.1", {}).edges, [{from: "a", to: "c"}]);
});

test("a removed commit leaves no child naming it, and a removed body takes its pendulum", () => {
  const history = {commits: [{id: "c1"}, {id: "c2", parents: ["c1"]}, {id: "c3", parents: ["c2", "c1"]}]};
  assert.deepEqual(removeFieldItem(history, "commits.0", {}).commits,
                   [{id: "c2", parents: []}, {id: "c3", parents: ["c2"]}]);
  const world = {bodies: [{id: "ball"}, {id: "bob"}], pendulums: [{id: "swing", body: "bob"}]};
  assert.deepEqual(removeFieldItem(world, "bodies.1", {}).pendulums, []);
});

test("a removed place takes its flight, and a removed tile its link", () => {
  assert.deepEqual(removeFieldItem({places: [{id: "fra"}, {id: "tyo"}], arcs: [{id: "f", from: "fra", to: "tyo"}]}, "places.1", {}).arcs, []);
  assert.deepEqual(removeFieldItem({tiles: [{id: "a"}, {id: "b"}], links: [{from: "a", to: "b"}]}, "tiles.0", {}).links, []);
});

test("a removed memory block is no place for a part any more", () => {
  const pc = {blocks: [{id: "gpu"}, {id: "ram"}], parts: [{id: "model", place: [{block: "gpu", gb: 4}, {block: "ram", gb: 8}]}]};
  assert.deepEqual(removeFieldItem(pc, "blocks.0", {}).parts, [{id: "model", place: [{block: "ram", gb: 8}]}]);
});

test("removing the right quiz answer on the picture marks no other as right defect", () => {
  // Defect: the number of the right answer stayed, so the next answer took its place and the video taught it as right.
  const schema = {properties: {choices: {type: "array"}, answer: {type: "integer", index_of: "choices"}}};
  const quiz = {choices: ["Venus", "Mercury", "Mars"], answer: 1};
  assert.deepEqual(removeFieldItem(quiz, "choices.1", schema), {choices: ["Venus", "Mars"]});
  assert.equal(removeFieldItem(quiz, "choices.0", schema).answer, 0, "the right answer follows its words");
  assert.equal(removeFieldItem(quiz, "choices.2", schema).answer, 1);
});

test("a removed plain word of a list changes nothing else", () => {
  assert.deepEqual(removeFieldItem({choices: ["x", "y"], edges: [{from: "x", to: "y"}]}, "choices.0", {}),
                   {choices: ["y"], edges: [{from: "x", to: "y"}]});
});
