// Features: the editor's keys as the WAI-ARIA Authoring Practices give them: Delete and Backspace remove the scene card or the
// item of the details the focus is on and do nothing in a box where the person types or in a dialog; arrow keys, Home and End
// move between the scene cards; and a box's name is made from its label.
// Run: node --test studio/tests/keyboard_shortcuts.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {decideDeleteKey, findCardToFocus, findItemRemoveButton, readKeyPlace} from "../web/src/keyboard_shortcuts.js";
import {nameInput} from "../web/src/input_name.js";

const DELETE = {key: "Delete", ctrl: false, meta: false, alt: false, shift: false};
const PLACE = {isTyping: false, isInOverlay: false, isOnSceneCard: false, hasRemovableItem: false};

// A stand-in for a page element: `closeSet` lists the selectors `closest` answers with the element itself, `ownRemove` the
// Remove button `querySelector` finds under it.
function makeNode({parent = null, closeSet = {}, ownRemove = null, attributes = {}} = {}) {
  return {
    parentElement: parent,
    closest: (selector) => closeSet[selector] ?? null,
    querySelector: (selector) => (ownRemove && selector.includes(ownRemove.under) ? ownRemove.button : null),
    getAttribute: (name) => attributes[name] ?? null,
  };
}

test("Delete on a scene card removes that scene", () => {
  assert.equal(decideDeleteKey(DELETE, {...PLACE, isOnSceneCard: true}), "delete-scene");
  assert.equal(decideDeleteKey({...DELETE, key: "Backspace"}, {...PLACE, isOnSceneCard: true}), "delete-scene");
});

test("Delete in an item of the details removes that item", () => {
  assert.equal(decideDeleteKey(DELETE, {...PLACE, hasRemovableItem: true}), "delete-item");
});

test("Delete does nothing where the person types, in a dialog, with a modifier key, or on another key", () => {
  assert.equal(decideDeleteKey(DELETE, {...PLACE, isOnSceneCard: true, isTyping: true}), "");
  assert.equal(decideDeleteKey(DELETE, {...PLACE, hasRemovableItem: true, isTyping: true}), "");
  assert.equal(decideDeleteKey(DELETE, {...PLACE, isOnSceneCard: true, isInOverlay: true}), "");
  assert.equal(decideDeleteKey({...DELETE, ctrl: true}, {...PLACE, isOnSceneCard: true}), "");
  assert.equal(decideDeleteKey({...DELETE, shift: true}, {...PLACE, isOnSceneCard: true}), "");
  assert.equal(decideDeleteKey({...DELETE, key: "a"}, {...PLACE, isOnSceneCard: true}), "");
  assert.equal(decideDeleteKey(DELETE, PLACE), "");
});

test("the Remove button found is the one of the nearest item round the focus", () => {
  const button = {name: "Remove animation 2"};
  const details = makeNode();
  const animation = makeNode({parent: details, ownRemove: {under: ".animation-head", button}});
  const field = makeNode({parent: animation});
  field.closest = (selector) => (selector === ".details" ? details : null);
  assert.equal(findItemRemoveButton(field), button);
  const outside = makeNode({parent: null});
  assert.equal(findItemRemoveButton(outside), null, "a target outside the details has none");
});

test("the place of a key press knows a scene card by its index", () => {
  const card = makeNode({attributes: {"data-scene-index": "3"}});
  const target = makeNode({closeSet: {".scene-card": card}});
  const place = readKeyPlace(target, () => false);
  assert.equal(place.isOnSceneCard, true);
  assert.equal(place.sceneIndex, 3);
  assert.equal(readKeyPlace(makeNode(), () => true).isTyping, true);
});

test("the arrow keys, Home and End move between the scene cards and stop at the ends", () => {
  assert.equal(findCardToFocus("ArrowDown", 0, 4), 1);
  assert.equal(findCardToFocus("ArrowUp", 2, 4), 1);
  assert.equal(findCardToFocus("Home", 2, 4), 0);
  assert.equal(findCardToFocus("End", 1, 4), 3);
  assert.equal(findCardToFocus("ArrowUp", 0, 4), -1, "no wrap at the top");
  assert.equal(findCardToFocus("ArrowDown", 3, 4), -1, "no wrap at the bottom");
  assert.equal(findCardToFocus("Enter", 1, 4), -1);
});

test("a box's name is its label in lower case with dashes, and never empty", () => {
  assert.equal(nameInput("Scene 2 title"), "scene-2-title");
  assert.equal(nameInput("Cell 1: (x, y)"), "cell-1-x-y");
  assert.equal(nameInput(""), "field");
  assert.equal(nameInput(undefined), "field");
});
