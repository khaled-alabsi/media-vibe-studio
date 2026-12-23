// A tap on the live view picks the thing the person sees, not a hidden one standing at the same place.
// Run: node --test studio/tests/stage_text_shown.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {findFieldAt, isShown} from "../web/src/stage_text.js";

// a stand-in page: each element is {field, opacity, display, parent}; every one covers the point (10, 10)
function buildPage(specList) {
  const styleOf = new Map();
  const pageDocument = {defaultView: {getComputedStyle: (node) => styleOf.get(node)}};
  const elementList = specList.map((spec) => {
    const element = {
      nodeType: 1, tagName: "DIV", ownerDocument: pageDocument, parentElement: null,
      getAttribute: (name) => (name === "data-field" ? spec.field : name === "data-field-text" ? `${spec.field}.text` : null),
      closest() { return this; },
      getBoundingClientRect: () => ({left: 0, top: 0, right: 20, bottom: 20, width: 20, height: 20}),
      querySelectorAll: () => [],
    };
    styleOf.set(element, {opacity: String(spec.opacity ?? 1), display: spec.display || "block", visibility: "visible"});
    return element;
  });
  pageDocument.elementsFromPoint = () => elementList;      // the topmost first
  pageDocument.querySelectorAll = () => elementList;
  return {pageDocument, elementList, styleOf};
}

test("a tap on a shown bubble picks it, though a hidden bubble lies on top of it", () => {
  // Defect: a dialogue's next bubble, not shown yet, stood over the shown one, and a tap put the cursor in the hidden line.
  const {pageDocument} = buildPage([{field: "lines.1", opacity: 0}, {field: "lines.0", opacity: 1}]);
  assert.equal(findFieldAt(pageDocument, 10, 10).field, "lines.0");
});

test("a hidden thing is not picked, though nothing shown is there defect", () => {
  // Defect: a click on an empty spot picked a key that had flown away, and typing there wrote over its name.
  // Fix: only what the person sees at that moment answers a tap.
  const {pageDocument} = buildPage([{field: "lines.1", opacity: 0}]);
  assert.equal(findFieldAt(pageDocument, 10, 10), null);
});

test("an unseen part of a thing lets the tap through to what lies under it defect", () => {
  // Defect: the light of a table's row, faded out, lay over the row's cells, and a tap on a cell picked the row it belongs to.
  // Fix: the part under the tap must be seen itself, not only the marked thing it stands in.
  const {pageDocument, elementList} = buildPage([{field: "light", opacity: 0}, {field: "rows.0.cells.1"}, {field: "rows.0"}]);
  const [light, , row] = elementList;
  light.closest = () => row;
  assert.equal(findFieldAt(pageDocument, 10, 10).field, "rows.0.cells.1");
});

test("a parent's fading counts, and display none hides", () => {
  const {elementList, styleOf} = buildPage([{field: "a", opacity: 1}, {field: "b", opacity: 0.5}, {field: "c", display: "none"}]);
  const [child, parent, gone] = elementList;
  child.parentElement = parent;
  styleOf.get(parent).opacity = "0.02";
  assert.equal(isShown(child), false);
  assert.equal(isShown(parent), false);
  assert.equal(isShown(gone), false);
  styleOf.get(parent).opacity = "0.5";
  assert.equal(isShown(child), true);
});
