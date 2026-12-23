// Which box of the form a double-click on the picture types into, and when it opens none and says why.
// Run: node --test studio/tests/picture_typing_box.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {chooseTypingBox, findToolsOwnWords, findTypingSize, isSameDrawnText} from "../web/src/picture_typing.js";
import {isNumberText, listBoxesOfText} from "../web/src/stage_text.js";

test("two cells with the same value: the box of the marked cell under the point is typed into, not the first box with that text defect", () => {
  const firstCell = {value: "8"};
  const markedCell = {value: "8"};
  assert.equal(chooseTypingBox({fieldBox: markedCell, matchText: "8", matchList: [firstCell, markedCell], textList: ["8"], isMarkedPage: true}).box, markedCell);
});

test("the box over a big number is as large as the number defect", () => {
  // Defect: a double-click on a score of 250 px opened a white box over half the picture, with a small number at its top.
  // Fix: a number is typed near its own size in a box a little wider than it; words keep a size of which many letters are seen.
  const scale = 0.4;
  const number = findTypingSize({drawnWidth: 150, drawnHeight: 250, isNumber: true, scale});
  assert.ok(number.width <= 420 && number.height >= 250 && number.height <= 400, JSON.stringify(number));
  assert.ok(number.fontSize >= 120, JSON.stringify(number));
  const title = findTypingSize({drawnWidth: 900, drawnHeight: 120, isNumber: false, scale});
  assert.equal(title.fontSize, 24 / scale);
  assert.ok(title.width >= 900 && title.height >= 120, JSON.stringify(title));
});

test("words on several lines are typed near their own size, over all their lines defect", () => {
  // Defect: a quote of four lines opened in letters twice as large as drawn, so the box ran out of the picture. Fix: the letters follow the drawn
  // ones where a text has several lines, never under what a person reads on the screen, and the box covers every line.
  const quote = findTypingSize({drawnWidth: 690, drawnHeight: 292, drawnLetter: 70, isNumber: false, scale: 0.25});
  assert.deepEqual(quote, {fontSize: 70, width: 690, height: 292});
  assert.ok(findTypingSize({drawnWidth: 690, drawnHeight: 292, drawnLetter: 20, isNumber: false, scale: 0.25}).fontSize > 40, "small letters are typed larger");
  const line = {drawnWidth: 900, drawnHeight: 120, isNumber: false, scale: 0.4};
  assert.deepEqual(findTypingSize({...line, drawnLetter: 100}), findTypingSize(line), "one line stays as it was");
});

test("words the page draws in quotation marks are the words of their box defect", () => {
  // Defect: a clipping's quote was typed in a small box in its middle, the old words beside it: the page draws “ and ” round them, so the
  // drawn text was never found again. Fix: the marks round a text are left out when it is compared; those inside it count.
  assert.equal(isSameDrawnText("“I never wanted  to be famous.”", "I never wanted to be famous."), true);
  assert.equal(isSameDrawnText("„Hallo“", "Hallo"), true);
  assert.equal(isSameDrawnText("He said “no” twice", "He said no twice"), false);
  assert.equal(isSameDrawnText("1971“I never”", "I never"), false, "a part round two texts is not one of them");
  assert.equal(isSameDrawnText("“”", ""), true);
});

test("a box left empty is typed into from the words the tool draws in its place defect", () => {
  // Defect: a double-click on "hash(key)", which the tool writes while its box is empty, opened an empty white box over it.
  // Fix: the typing box starts with the words the picture shows; an arrow with no word, a number and a filled box start as they did.
  const press = (words) => ({box: {value: "", type: "text"}, words, isMarked: true, isMade: false});
  assert.equal(findToolsOwnWords(press("hash(key)")), "hash(key)");
  assert.equal(findToolsOwnWords({...press("hash(key)"), box: {value: "MD5", type: "text"}}), "", "a filled box holds its own words");
  assert.equal(findToolsOwnWords({...press("35"), box: {value: "", type: "number"}}), "");
  assert.equal(findToolsOwnWords({...press("HK"), isMade: true}), "", "letters made of a name are not its words");
  assert.equal(findToolsOwnWords({...press("Paris"), isMarked: false}), "", "words with no mark belong to something else");
});

test("without a mark the one box holding a drawn text is typed into", () => {
  const box = {value: "Hello"};
  assert.equal(chooseTypingBox({matchText: "hello", matchList: [box], textList: ["hello"]}).box, box);
});

test("a text several boxes hold opens none of them, and the line under the picture says so defect", () => {
  // Defect: with two equal numbers in a matrix, the one typed on the picture went into the first box of that value, the wrong one.
  // Fix: without a mark, only a text that one single box holds is typed into.
  const found = chooseTypingBox({matchText: "1.25", matchList: [{value: "1.25"}, {value: "1.25"}], textList: ["1.25"]});
  assert.equal(found.box, null);
  assert.equal(found.note, "2 boxes of the form hold “1.25”. Type it in the one you mean.");
});

test("of several boxes with the drawn text, the one inside the marked thing is typed into", () => {
  const speed = {value: "1"};
  const chip = {value: "1"};
  const name = {value: "Lives"};
  const found = chooseTypingBox({fieldBox: name, matchText: "1", matchList: [speed, chip], itemBoxList: [name, chip], textList: ["1"], isMarkedPage: true});
  assert.equal(found.box, chip);
});

test("a number the page did not mark, such as an axis' tick, changes no box that holds the same number defect", () => {
  // Defect: 5 typed on the axis' 4 of a schedule moved the line of today, which stood at 4.
  // Fix: on a page that marks its things, a bare number with no mark belongs to no box.
  const today = {value: "4"};
  const found = chooseTypingBox({matchText: "4", matchList: [today], textList: ["4"], isMarkedPage: true});
  assert.equal(found.box, null);
  assert.equal(found.note, "“4” cannot be typed here. Change it in the form.");
});

test("a text drawn beside a thing's name does not open the name defect", () => {
  // Defect: 17 typed on an atom's "11 protons" replaced its name. Fix: the marked box opens only for a text drawn from its value.
  const name = {value: "Chlorine"};
  assert.equal(chooseTypingBox({fieldBox: name, textList: ["11 protons", "Chlorine 11 protons"], isMarkedPage: true}).box, null);
  assert.equal(chooseTypingBox({fieldBox: name, textList: ["Chlorine 11 protons"], isMarkedPage: true}).box, name, "a click on the card itself opens its name");
});

test("a number drawn in parts, its sign apart from its digits, opens its box wherever it is hit defect", () => {
  // Defect: a double-click on the "+" of a jump's "+5" said "+" cannot be typed. Fix: the whole marked text is read, for a number box only.
  const size = {value: "5", type: "number"};
  assert.equal(chooseTypingBox({fieldBox: size, textList: ["+"], markedText: "+5", isMarkedPage: true}).box, size);
  assert.equal(chooseTypingBox({fieldBox: size, textList: ["+"], markedText: "+8", isMarkedPage: true}).box, null);
  assert.equal(chooseTypingBox({fieldBox: {value: "Chlorine", type: "text"}, textList: ["11 protons"], markedText: "Chlorine 11 protons", isMarkedPage: true}).box, null);
});

test("a number the tool draws rounded opens its box, another number does not", () => {
  const open = (value, drawn) => chooseTypingBox({fieldBox: {value}, textList: [drawn], isMarkedPage: true}).box !== null;
  assert.deepEqual([open("35.4", "35%"), open("7.456", "7.46"), open("35.4", "36%"), open("1200.4", "1,200 EUR")], [true, true, false, true]);
});

test("a marked number is typed where it stands with its unit, and a name where it is drawn on several lines", () => {
  const open = (value, drawn) => chooseTypingBox({fieldBox: {value}, textList: [drawn], isMarkedPage: true}).box !== null;
  assert.ok(open("1200", "1,200 EUR"));
  assert.ok(open("5", "+5"));
  assert.ok(open("11.7", "11.7 GB"));
  assert.ok(!open("3", "13 laps"), "another number that holds the digit");
  assert.ok(open("Vapour rises", "Vapour"));
  assert.ok(open("A very long name of a thing", "A very long na…"));
  assert.ok(!open("Level 1", "1"), "a bare number is no part of a name");
  assert.ok(open("", "Name"), "an empty box takes the place of the tool's own words");
});

test("a marked box whose words are not the ones drawn there gives way to the box of the drawn text", () => {
  const drawnBox = {value: "Title"};
  const otherBox = {value: "Other"};
  assert.equal(chooseTypingBox({fieldBox: otherBox, matchText: "Title", matchList: [drawnBox], textList: ["Title"], isMarkedPage: true}).box, drawnBox);
});

test("a box that holds a part as JSON is never typed into defect", () => {
  // Defect: a double-click on a place's words of a screen recording opened the place's JSON box and typing wrote over its code.
  const json = {value: '{"id": "a"}', classList: {contains: (name) => name === "json-input"}};
  assert.equal(chooseTypingBox({fieldBox: json, textList: ["words"]}).box, null);
  const plain = {value: "words"};
  assert.equal(chooseTypingBox({fieldBox: json, matchText: "words", matchList: [plain], textList: ["words"]}).box, plain);
});

test("no drawn text: the marked item's box, and nothing to say when there is none", () => {
  const markedBox = {value: "x"};
  assert.equal(chooseTypingBox({fieldBox: markedBox}).box, markedBox);
  assert.deepEqual(chooseTypingBox({}), {box: null, note: ""});
});

test("the boxes of the longest drawn text are listed, without those a person cannot type in", () => {
  const wordBox = {value: "Sea"};
  const menuBox = {value: "Sea", readOnly: true};
  const letterBox = {value: "S"};
  const root = {querySelectorAll: () => [letterBox, wordBox, menuBox]};
  assert.deepEqual(listBoxesOfText(root, ["S", "sea"]), {text: "sea", boxList: [wordBox]});
  assert.deepEqual(listBoxesOfText(root, ["none"]).boxList, []);
});

test("a bare number is told from words that hold one", () => {
  assert.deepEqual(["4", "+5", "35%", "1,200", "-2.5"].map(isNumberText), [true, true, true, true, true]);
  assert.deepEqual(["4 h", "Level 1", "", "."].map(isNumberText), [false, false, false, false]);
});
