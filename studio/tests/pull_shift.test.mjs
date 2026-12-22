// A thing pulled on the picture stays under the pointer, however large the page draws its content.
// Run: node --test studio/tests/pull_shift.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {listPulledElements, measurePull} from "../web/src/pull_shift.js";

// a thing whose page draws a shift `zoom` times as large, or turned a quarter
const makeThing = (draw) => ({style: {translate: ""}, getBoundingClientRect() {
  const [x, y] = this.style.translate.split(" ").map((part) => Number.parseFloat(part) || 0);
  const [left, top] = draw(x, y);
  return {left: 40 + left, top: 70 + top};
}});

test("a thing of an enlarged picture is moved by the pointer's own way defect", () => {
  // Defect: a pulled box of a small tree ran 1.4 times as far as the mouse, since the tree is enlarged to fill the frame. Fix: the shift is measured on the box.
  const thing = makeThing((x, y) => [x * 1.4, y * 1.4]);
  thing.style.translate = measurePull(thing)(70, -28);
  assert.deepEqual(thing.getBoundingClientRect(), {left: 110, top: 42});
  const turned = makeThing((x, y) => [-y, x]);
  turned.style.translate = measurePull(turned)(10, 20);
  assert.deepEqual(turned.getBoundingClientRect(), {left: 50, top: 90});
  assert.equal(measurePull(makeThing(() => [0, 0]))(5, 6), "5px 6px", "a thing that cannot be measured is shifted as asked");
});

test("the things under a pulled one go along, each once defect", () => {
  // Defect: a pulled branch left its smaller boxes behind. Fix: whatever hangs under it moves too, and a name inside its box is not moved twice.
  const make = (field, inner = []) => ({field, getAttribute: () => field, contains: (other) => inner.includes(other)});
  const name = make("root.children.1");
  const [root, box, child, other] = [make("root"), make("root.children.1", [name]), make("root.children.1.children.0"), make("root.children.10")];
  assert.deepEqual(listPulledElements([root, box, name, child, other], "root.children.1").map((element) => element.field), ["root.children.1", "root.children.1.children.0"]);
});
