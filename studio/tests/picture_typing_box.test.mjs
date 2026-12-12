import {test} from "node:test";
import assert from "node:assert/strict";
import {chooseTypingBox} from "../web/src/picture_typing.js";

test("two cells with the same value: the box of the marked cell under the point is typed into, not the first box with that text defect", () => {
  const firstCell = {value: "8"};
  const markedCell = {value: "8"};
  assert.equal(chooseTypingBox(firstCell, markedCell, ["8"]), markedCell);
});

test("without a mark the first box holding a drawn text is typed into", () => {
  const box = {value: "Hello"};
  assert.equal(chooseTypingBox(box, null, ["hello"]), box);
});

test("a marked box whose words are not the ones drawn there gives way to the box of the drawn text", () => {
  const drawnBox = {value: "Title"};
  const otherBox = {value: "Other"};
  assert.equal(chooseTypingBox(drawnBox, otherBox, ["Title"]), drawnBox);
});

test("a box that holds a part as JSON is never typed into defect", () => {
  // Defect: a double-click on a place's words of a screen recording opened the place's JSON box and typing wrote over its code.
  const json = {value: '{"id": "a"}', classList: {contains: (name) => name === "json-input"}};
  assert.equal(chooseTypingBox(null, json, ["words"]), null);
  const plain = {value: "words"};
  assert.equal(chooseTypingBox(plain, json, ["words"]), plain);
});

test("no drawn text: the marked item's box, and null when there is none", () => {
  const markedBox = {value: "x"};
  assert.equal(chooseTypingBox(null, markedBox, []), markedBox);
  assert.equal(chooseTypingBox(null, null, []), null);
});
