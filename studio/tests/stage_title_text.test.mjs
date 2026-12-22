import {test} from "node:test";
import assert from "node:assert/strict";

import {listTextsAt} from "../web/src/stage_text.js";

test("a part that is not shown gives no words to the thing it stands in defect", () => {
  // Defect: a double-click on a recording said “Winner✕Submit does nothing” cannot be typed there, the words of a ribbon and a badge that come later.
  // Fix: only the words a person can see are read.
  const makeElement = (tagName, opacity, childNodes) => ({nodeType: 1, tagName, opacity, childNodes, textContent: childNodes.map((node) => node.textContent).join("")});
  const ribbon = makeElement("DIV", "0", [{nodeType: 3, textContent: "Winner"}]);
  const name = makeElement("DIV", "1", [{nodeType: 3, textContent: "Green tea"}]);
  const card = makeElement("DIV", "1", [ribbon, name]);
  const view = {getComputedStyle: (element) => ({opacity: element.opacity, display: "block", visibility: "visible"})};
  for (const element of [ribbon, name, card]) {
    element.ownerDocument = {defaultView: view};
    element.parentElement = element === card ? null : card;
  }
  assert.deepEqual(listTextsAt({elementsFromPoint: () => [card]}, 1, 1), ["Green tea"]);
});

test("a title that holds the line under it still gives its own words defect", () => {
  // Defect: the page draws the title and the line under it as one element, so a double-click on the title read both
  // together and no box of the form held that text. Fix: an element's own words are read too.
  const textNode = {nodeType: 3, textContent: "Harvest plan"};
  const line = {nodeType: 1, tagName: "SPAN", textContent: "Three fields", childNodes: [{nodeType: 3, textContent: "Three fields"}]};
  const header = {tagName: "H1", textContent: "Harvest planThree fields", childNodes: [textNode, line]};
  const textList = listTextsAt({elementsFromPoint: () => [header]}, 1, 1);
  assert.ok(textList.includes("Harvest plan"), JSON.stringify(textList));
});
