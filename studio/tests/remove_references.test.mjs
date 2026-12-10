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

test("a removed plain word of a list changes nothing else", () => {
  assert.deepEqual(removeFieldItem({choices: ["x", "y"], edges: [{from: "x", to: "y"}]}, "choices.0", {}),
                   {choices: ["y"], edges: [{from: "x", to: "y"}]});
});
