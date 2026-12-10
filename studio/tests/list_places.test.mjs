// A list inside each item of another list can follow a list beside it by place (a bar chart's numbers, one per measure):
// removing, moving or adding a measure does the same to each case's numbers.
// Run: node --test studio/tests/list_places.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";

import {followPlaces} from "../web/src/schema_rules.js";
import {removeFieldItem} from "../web/src/field_pick.js";

const SCHEMA = JSON.parse(readFileSync(new URL("../../renderer_web/templates/bar_panels.contract.json", import.meta.url), "utf8")).data_schema;
const DATA = {series: [{id: "planned", title: "Planned"}, {id: "spent", title: "Spent"}, {id: "left", title: "Left"}],
              cases: [{id: "rent", title: "Rent", values: [900, 950, 0]}, {id: "food", title: "Food", values: [300, 280, 20]}]};

const valuesOf = (data) => data.cases.map((item) => item.values);

test("removing a measure removes that number of every case defect", () => {
  // Defect: after "Planned" was removed, the bars of "Spent" showed the planned numbers.
  const changed = {...DATA, series: DATA.series.slice(1)};
  assert.deepEqual(valuesOf(followPlaces(SCHEMA, changed, "series", {kind: "remove", index: 0})), [[950, 0], [280, 20]]);
});

test("moving a measure moves that number of every case with it", () => {
  const changed = {...DATA, series: [DATA.series[1], DATA.series[0], DATA.series[2]]};
  assert.deepEqual(valuesOf(followPlaces(SCHEMA, changed, "series", {kind: "move", index: 1, direction: -1})),
                   [[950, 900, 0], [280, 300, 20]]);
});

test("a new measure gives every case a number to type", () => {
  const two = {series: DATA.series.slice(0, 2), cases: [{id: "rent", title: "Rent", values: [900, 950]}]};
  assert.deepEqual(valuesOf(followPlaces(SCHEMA, {...two, series: DATA.series}, "series", {kind: "add", index: 2})), [[900, 950, 0]]);
});

test("removing a measure by the bin on the picture takes its numbers with it defect", () => {
  const changed = removeFieldItem(DATA, "series.0", SCHEMA);
  assert.deepEqual(changed.series.map((each) => each.id), ["spent", "left"]);
  assert.deepEqual(valuesOf(changed), [[950, 0], [280, 20]]);
});
