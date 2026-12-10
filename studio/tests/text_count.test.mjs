import {test} from "node:test";
import assert from "node:assert/strict";

import {readTextCount} from "../web/src/text_count.js";

test("a box that reached its limit says it is full defect", () => {
  // Defect: a name pasted into a box was cut at the box's limit without a word: the count read "18/18" in quiet grey.
  // Fix: at the limit the count says "full" in orange, and past it (a scene written elsewhere) it is red.
  assert.deepEqual(readTextCount(5, 18), {text: "5/18", colour: "dimmed", isMarked: false});
  assert.deepEqual(readTextCount(18, 18), {text: "18/18 full", colour: "orange", isMarked: true});
  assert.deepEqual(readTextCount(20, 18), {text: "20/18", colour: "red", isMarked: true});
  assert.equal(readTextCount(5, undefined), null);
  assert.equal(readTextCount(5, -1), null, "an input with no limit gives -1");
});
