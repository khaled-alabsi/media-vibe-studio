// An Undo notice for a ticked or unticked thing names the action it belongs to.
// Run: node --test studio/tests/undo_words.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {nameTypedBox, sayTargetChange, sayTick} from "../web/src/undo_words.js";

test("a tick that puts a part in says the part came or went defect", () => {
  // Defect: ticking "Set the photo at the end" was noted as "Set The photo at the end changed". Fix: the part itself is named.
  assert.equal(sayTick("Set The photo at the end", true), "The photo at the end added");
  assert.equal(sayTick("Set The photo at the end", false), "The photo at the end removed");
  assert.equal(sayTick("Show the grid", true), "Show the grid changed");
  assert.equal(sayTick(null, true), "Choice changed");
});

test("a thing ticked in an action is named with that action's menu words", () => {
  // Defect: ticking the pie chart in a "Points at" action read "Pie chart added to animation 4", though the pie was
  // already on the board.
  assert.equal(sayTargetChange({addedName: "Pie chart", actionWords: "Points at", where: "animation 4"}),
               'Pie chart chosen for "Points at" in animation 4');
});

test("a number typed over another in an action is a number changed defect", () => {
  // Defect: 500 typed over a needle's 92 said "5 chosen for "Move to a value"", its first letter only.
  // Fix: a number typed over a number is said as changed, with no number that is not whole yet.
  assert.equal(sayTargetChange({addedName: "5", takenName: "92", actionWords: "Move to a value", where: "animation 2"}), 'Number of "Move to a value" in animation 2 changed');
});

test("words typed in a box of an action are named by that box defect", () => {
  // Defect: "POST /buy" typed on a packet said "P chosen for "Send down the left stack"", its first letter only. Fix: the note names the box.
  assert.equal(sayTargetChange({addedName: "P", takenName: "GET /home", actionWords: "Send down the left stack", where: "animation 2", typedBox: "Packet text"}),
               'Packet text of "Send down the left stack" in animation 2 changed');
});

test("a value typed for a new cell or node is a value changed defect", () => {
  // Defect: 15 typed as the new node's value said "1 chosen for "Insert a node"", its first letter only. Fix: a place that takes a typed value is named "Value".
  assert.equal(nameTypedBox({title: "Value", value: true}), "Value");
  assert.equal(nameTypedBox({title: "Shows", value: true}), "Value", "the title of a counter's box makes no sentence");
  assert.equal(nameTypedBox({title: "Packet text", text: 20}), "Packet text");
  assert.equal(nameTypedBox({title: "Arrow", names: ["head"]}), undefined, "a chosen thing is said by its name");
  assert.equal(nameTypedBox(undefined), undefined);
});

test("a thing unticked, and a change with neither, keep their own words", () => {
  assert.equal(sayTargetChange({takenName: "Fruit", actionWords: "Show", where: "animation 2"}), 'Fruit taken off "Show" in animation 2');
  assert.equal(sayTargetChange({where: "animation 1"}), "Action of animation 1 changed");
  assert.equal(sayTargetChange({addedName: "Fruit", where: "animation 1"}), "Fruit chosen for the action in animation 1");
});
