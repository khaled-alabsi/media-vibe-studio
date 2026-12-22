// A field that may hold one of several kinds of value (value_kinds.js): what each kind is called in the choice, and
// what the value held becomes when another kind is chosen.
import assert from "node:assert/strict";
import {test} from "node:test";

import {carryNumbers, nameKind, nameTypeKind} from "../web/src/value_kinds.js";

const NUMBER = {title: "A number", type: "number", minimum: 0};
const SPAN = {title: "Smallest and biggest", type: "array", minItems: 2, maxItems: 2,
              prefixItems: [{title: "Smallest", type: "number"}, {title: "Biggest", type: "number"}]};
const POINT = {type: "array", items: {type: "number"}, minItems: 2, maxItems: 2};

test("a kind with a title is called by it, a kind without one by its type", () => {
  assert.equal(nameKind(NUMBER), "a number");
  assert.equal(nameKind(SPAN), "smallest and biggest");
  assert.equal(nameKind(POINT), "coordinates");
  assert.equal(nameKind({type: "string"}), "a name");
});

test("the kinds of one box never share the box's own name defect", () => {
  // Defect: the menu "Object or objects is" of a move offered "object or objects" twice. Fix: "one of them" and "several of them".
  const object = {title: "Object or objects", choose_from: "objects[].id", items: {type: "string", choose_from: "objects[].id"}};
  assert.deepEqual(["string", "array"].map((type) => nameTypeKind({...object, type})), ["one of them", "several of them"]);
  assert.deepEqual(["number", "string"].map((type) => nameTypeKind({title: "Left end", type})), ["a number", "a name"]);
});

test("a number made a smallest and biggest value stays in both places", () => {
  assert.deepEqual(carryNumbers(24.8, SPAN), [24.8, 24.8]);
});

test("a smallest and biggest value made one number keeps the biggest", () => {
  assert.equal(carryNumbers([24.8, 32.8], NUMBER), 32.8);
});

test("nothing is carried into a point or a name, or from a name", () => {
  assert.equal(carryNumbers(3, POINT), undefined);
  assert.equal(carryNumbers(3, {type: "string"}), undefined);
  assert.equal(carryNumbers("A", NUMBER), undefined);
});
