// What typing on the picture writes into a number box of the form. Run: node --test studio/tests/picture_typing.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {chooseTypingBox, emptyTyped, readTypedNumber, writeTyped} from "../web/src/picture_typing.js";

test("letters a tool makes from a name open the name they are made of defect", () => {
  // Defect: a double-click on the big "QI" of the contender "Qwen3.6 IQ3_XXS" said it cannot be typed there and named no box.
  // Fix: the tool's page says that these letters are made from the name, and the name's box is opened.
  const nameBox = {value: "Qwen3.6 IQ3_XXS"};
  const seen = {fieldBox: nameBox, textList: ["QI"], markedText: "QI", isMarkedPage: true};
  assert.equal(chooseTypingBox({...seen, isMadeFromField: true}).box, nameBox);
  assert.equal(chooseTypingBox(seen).box, null, "other words that are not the box's own still open nothing");
});

// Type `text` on the picture over a number box, with the box for words beside it or none; gives {note, writeList}: why nothing was
// taken, and each [box's name, words] written.
function typeOver(text, {words, maxLength = -1} = {}) {
  const writeList = [];
  const box = {name: "number", type: "number", value: "3.5"};
  const wordsBox = words === undefined ? null : {name: "words", type: "text", value: words, maxLength};
  const note = writeTyped({box, wordsBox}, text, {write: (to, value) => writeList.push([to.name, value]), later: (run) => run()});
  return {note, writeList};
}

test("words typed in a number's place go to the box the tool has for them, and a number after them empties it defect", () => {
  // Defect: "5 h 30 min" typed on a stat was dropped without a word. Fix: it goes to the stat's "Words instead of a number".
  assert.deepEqual(typeOver("5 h 30 min", {words: "", maxLength: 14}), {note: "", writeList: [["words", "5 h 30 min"]]});
  assert.deepEqual(typeOver("about five and a half hours", {words: "", maxLength: 14}).writeList, [["words", "about five and"]]);
  assert.deepEqual(typeOver("7", {words: "5 h 30 min"}).writeList, [["number", "7"], ["words", ""]]);
  assert.deepEqual(typeOver("7", {words: ""}).writeList, [["number", "7"]]);
});

test("a number typed with its unit keeps the unit where the words beside it set the number defect", () => {
  // Defect: "4 pounds" typed on a duel's bar became "4" without a word. Fix: it goes to the bar's words, which set its number.
  const writeList = [];
  const write = (text) => writeTyped({box: {type: "number", value: "3"}, wordsBox: {value: "", maxLength: 14}, isNumberSetByWords: true}, text,
                                     {write: (to, value) => writeList.push([to.type ?? "words", value]), later: (run) => run()});
  assert.equal(write("4 pounds"), "");
  assert.equal(write("£3"), "");
  assert.equal(write("7"), "");
  assert.deepEqual(writeList, [["words", "4 pounds"], ["words", "£3"], ["number", "7"]]);
});

test("words a tool has no box for leave the number, and the line under the picture says so defect", () => {
  // Defect: the typed words vanished on Enter and nothing said why. Fix: the line names them and the number that stays.
  assert.deepEqual(typeOver("fast"), {note: "“fast” is no number. It stays 3.5.", writeList: []});
  assert.deepEqual(typeOver("", {words: ""}), {note: "A number is needed here. It stays 3.5.", writeList: []});
});

test("a number that may be left out is emptied on the picture once the typing ends defect", () => {
  // Defect: emptying the birth year on a memorial said "A number is needed here", though its box in the form may be empty.
  // Fix: the box in the form says it may be empty; nothing is said while the person types, and Enter or a click beside it empties it.
  const writeList = [];
  const write = (to, value) => writeList.push([to.name, value]);
  const optional = {name: "born", type: "number", value: "1931", dataset: {mayBeEmpty: "yes"}};
  assert.equal(writeTyped({box: optional}, "", {write}), "");
  assert.deepEqual(writeList, [], "a new number may still be typed");
  emptyTyped({box: optional}, "1950", {write});
  assert.deepEqual(writeList, []);
  emptyTyped({box: optional}, " ", {write});
  assert.deepEqual(writeList, [["born", ""]]);
  emptyTyped({box: {name: "died", type: "number", value: "2019", dataset: {}}}, "", {write});
  assert.deepEqual(writeList, [["born", ""]], "a needed number stays");
});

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
