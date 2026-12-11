// A number written into a duel side's words ("12 of 14") sets that side's number, so the bar follows the words.
// Run: node --test studio/tests/typed_numbers.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {followTypedNumbers} from "../web/src/schema_rules.js";
import {listTypedValues} from "../web/src/field_pick.js";

const contract = JSON.parse(readFileSync(new URL("../../renderer_web/templates/duel_rows.contract.json", import.meta.url), "utf8"));
const rowSchema = contract.data_schema.properties.rows.items;

function type(row, words) {
  return followTypedNumbers(rowSchema, row, {...row, left_text: words}, "left_text");
}

test("a number typed into the words sets the bar's number defect", () => {
  assert.equal(type({left_value: 13, left_text: "13 of 14"}, "7 of 14").left_value, 7);
  assert.equal(type({left_value: 6.5, left_text: "6,5 s"}, "8,25 s").left_value, 8.25);
  assert.equal(type({left_value: 900, left_text: "900 km"}, "1,200 km").left_value, 1200);
  assert.equal(type({}, "40 %").left_value, 40);
});

test("typing on the picture writes the words and the number by their places", () => {
  const data = {rows: [{label: "a", left_value: 13, left_text: "13 of 14"}]};
  assert.deepEqual(listTypedValues(contract.data_schema, data, "rows.0.left_text", "7 of 14"),
                   {"rows.0.left_text": "7 of 14", "rows.0.left_value": 7});
});

test("a contender's colour is picked in a colour box, not typed as a code defect", () => {
  // Defect: a plain text box took any word, and a wrong one took that half off the picture.
  for (const side of ["left", "right"]) {
    const colour = contract.data_schema.properties[side].properties.colour;
    assert.deepEqual([colour.colour, colour.pattern], [{}, "^#[0-9a-fA-F]{6}$"], side);
  }
});

test("the number stays where the words never showed it, or show none", () => {
  assert.equal(type({left_value: 80, left_text: "1h 20m"}, "2h 20m").left_value, 80);
  assert.equal(type({left_value: 13, left_text: "13 of 14"}, "all of them").left_value, 13);
  assert.equal(type({left_value: 13, left_text: "13 of 14"}, "").left_value, 13);
});
