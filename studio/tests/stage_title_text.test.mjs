import {test} from "node:test";
import assert from "node:assert/strict";

import {listTextsAt} from "../web/src/stage_text.js";

test("a title that holds the line under it still gives its own words defect", () => {
  // Defect: the page draws the title and the line under it as one element, so a double-click on the title read both
  // together and no box of the form held that text. Fix: an element's own words are read too.
  const textNode = {nodeType: 3, textContent: "Harvest plan"};
  const line = {nodeType: 1, tagName: "SPAN", textContent: "Three fields", childNodes: [{nodeType: 3, textContent: "Three fields"}]};
  const header = {tagName: "H1", textContent: "Harvest planThree fields", childNodes: [textNode, line]};
  const textList = listTextsAt({elementsFromPoint: () => [header]}, 1, 1);
  assert.ok(textList.includes("Harvest plan"), JSON.stringify(textList));
});
