// A list that holds one item for each item of another list (`follows_places`: a bar chart's numbers of a case, one per
// measure) is headed by that other list's names (schema_rules.js, findPlaceNames).
import assert from "node:assert/strict";
import {test} from "node:test";

import {findPlaceNames} from "../web/src/schema_rules.js";

const SCHEMA = {type: "object", properties: {series: {type: "array", shown_text: "title"}, cases: {type: "array"}}};
const VALUES = {type: "array", follows_places: "series"};

test("a number of a case is headed by its measure's name", () => {
  const data = {series: [{title: "Reading"}, {title: "Writing"}]};
  assert.deepEqual(findPlaceNames(VALUES, SCHEMA, data), ["Reading", "Writing"]);
});

test("a measure with no name yet is headed by its place", () => {
  const data = {series: [{title: "Reading"}, {title: ""}]};
  assert.deepEqual(findPlaceNames(VALUES, SCHEMA, data), ["Reading", undefined]);
});

test("a list that follows no other list has no place names", () => {
  assert.equal(findPlaceNames({type: "array"}, SCHEMA, {series: []}), undefined);
  assert.equal(findPlaceNames(VALUES, SCHEMA, {}), undefined);
});
