// What is drawn round the picked thing: a box, or the thing's own shape where a box would run through its neighbours.
// Run: node --test studio/tests/outline_shape.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {describeOutline} from "../web/src/outline_shape.js";

const SLICE = "M0,-300A300,300,0,0,1,0,300L0,150A150,150,0,0,0,0,-150Z";

function makeElement({tagName = "path", fill = "rgb(56, 189, 248)", strokeWidth = "0px", shape = SLICE, clipPath = "", scale = 1} = {}) {
  const style = {fill, strokeWidth};
  return {
    tagName, style: {clipPath},
    ownerDocument: {defaultView: {getComputedStyle: () => style}},
    getBoundingClientRect: () => ({left: 10, top: 20, width: 300, height: 600}),
    getAttribute: (name) => (name === "d" ? shape : null),
    getScreenCTM: () => ({a: scale, b: 0, c: 0, d: scale, e: 960, f: 540}),
  };
}

test("a picked pie slice is outlined along its own shape, not by a box through the slice beside it defect", () => {
  // Defect: the box round the slice "Search" ran through the green slice and through the number in the hole.
  // Fix: a filled shape is outlined along its own edge.
  const outline = describeOutline(makeElement());
  assert.equal(outline.shape, SLICE);
  assert.equal(outline.transform, "matrix(1 0 0 1 960 540)");
  assert.equal(outline.lightWidth, 0);
});

test("a group that holds one shape alone is outlined along that shape, a group of several keeps its box", () => {
  const slice = makeElement();
  const group = {...makeElement({tagName: "g", shape: null}), children: [slice]};
  assert.equal(describeOutline(group).shape, SLICE);
  assert.deepEqual(describeOutline({...group, children: [slice, makeElement({tagName: "text", shape: null})]}), {left: 10, top: 20, width: 300, height: 600});
});

test("the edge of a shape drawn at twice its size is as thin as every other outline", () => {
  assert.equal(describeOutline(makeElement({scale: 2})).drawnScale, 2);
  assert.equal(describeOutline(makeElement({scale: 0.5})).drawnScale, 0.5);
});

test("a line keeps its light, a box keeps its box", () => {
  const line = describeOutline(makeElement({fill: "none", strokeWidth: "8px"}));
  assert.equal(line.lightWidth, 22);
  assert.equal(line.lineWidth, 8);
  assert.deepEqual(describeOutline(makeElement({tagName: "DIV", shape: null})), {left: 10, top: 20, width: 300, height: 600});
});

test("a shape of very many points (a country's coast) keeps the box: the outline is read again at every frame", () => {
  assert.deepEqual(describeOutline(makeElement({shape: `M0,0${"L10,10".repeat(5000)}Z`})), {left: 10, top: 20, width: 300, height: 600});
});
