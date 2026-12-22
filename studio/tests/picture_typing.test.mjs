// What typing on the picture writes into a number box of the form. Run: node --test studio/tests/picture_typing.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {readTypedNumber} from "../web/src/picture_typing.js";

test("a number typed on the picture with commas is read, and words leave the number as it was defect", () => {
  // Defect: "1,200" or a word typed over a bar's number emptied the number, and the scene stopped drawing. Fix: the words
  // are read as a number first, and only a number is written.
  for (const [typed, number] of [["1,200", "1200"], ["12,345,000.5", "12345000.5"], ["1 200", "1200"], ["2,5", "2.5"], [" 642 ", "642"], ["-3", "-3"]]) {
    assert.equal(readTypedNumber(typed), number, typed);
  }
  for (const typed of ["fast", "", "-", "1,", "1.2.3"]) {
    assert.equal(readTypedNumber(typed), null, typed);
  }
});

test("a number typed with its unit, as the picture shows it, gives the number defect", () => {
  // Defect: "11.7 GB" or "35%" typed where the picture shows it so was taken for words, and the number stayed as it was.
  // Fix: the unit round one number is dropped; words that hold a second number are no number.
  for (const [typed, number] of [["11.7 GB", "11.7"], ["35%", "35"], ["+5", "5"], ["1,200 EUR", "1200"], ["$40", "40"], ["-2°", "-2"], ["12 pages", "12"]]) {
    assert.equal(readTypedNumber(typed), number, typed);
  }
  for (const typed of ["5 h 30 min", "about 1.2.3", "from 3 to 4", "GPT5"]) {
    assert.equal(readTypedNumber(typed), null, typed);
  }
});
