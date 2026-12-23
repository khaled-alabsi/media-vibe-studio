// Words drawn large or small are chosen with a button; the stars that hold them in the content are never shown.
// Run: node --test studio/tests/word_sizes.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {dropStars, fitTyped, followTypedWords, listChosenWords, readStarred, writeStarred} from "../web/src/word_sizes.js";

test("a phrase is shown without its stars, and written back as it was (defect)", () => {
  // Defect: a word was made large by typing stars round it, which stood in the box over the picture, the bar and the notes too.
  // Fix: the words are shown alone, each with its size beside it, and the stars are written by the page.
  for (const text of ["Every record is **copied** to *three* brokers", "One broker fails, **nothing is lost**", "plain words", "**1 in 3** people", "", "Now (**here**), and *there*!"]) {
    const {plain, starList} = readStarred(text);
    assert.ok(!plain.includes("*"), plain);
    assert.equal(writeStarred(plain, starList), text);
  }
  assert.deepEqual(readStarred("Is **copied**, now"), {plain: "Is copied, now", starList: ["", "**", ""]});
});

test("a name says the words without the stars, and a sum keeps its own", () => {
  assert.equal(dropStars("Bees **dance** to show *where* food is"), "Bees dance to show where food is");
  assert.equal(dropStars("Nothing is **lost**, ever"), "Nothing is lost, ever");
  assert.equal(dropStars("2*3*4 = 24"), "2*3*4 = 24");
  assert.equal(dropStars(undefined), "");
});

test("typing keeps the size of every word that stays, also of the one being typed", () => {
  const starList = ["", "**", "", "*"];
  assert.deepEqual(followTypedWords("Bees dance to where", starList, "Bees dances to where"), starList);
  assert.deepEqual(followTypedWords("Bees dance to where", starList, "Our bees dance to where"), ["", "", "**", "", "*"]);
  assert.deepEqual(followTypedWords("Bees dance to where", starList, "Bees to where"), ["", "", "*"]);
  assert.equal(writeStarred("Bees dance ", followTypedWords("Bees dance", ["", "**"], "Bees dance ")), "Bees **dance** ", "the space just typed stays");
});

test("the button takes the word at the cursor, or every word the choice touches", () => {
  const plain = "Bees dance to show";
  assert.deepEqual(listChosenWords(plain, 7, 7), [1]);
  assert.deepEqual(listChosenWords(plain, 5, 5), [1], "right before a word is that word");
  assert.deepEqual(listChosenWords(plain, 0, plain.length), [0, 1, 2, 3]);
  assert.deepEqual(listChosenWords(plain, 7, 12), [1, 2]);
  assert.deepEqual(listChosenWords("", 0, 0), []);
});

test("letters over the limit are said to be left out, and the end of the text stays (defect)", () => {
  // Defect: a title longer than its box lost its last letters in the middle of a word, with only "32/32 full" to say so.
  // Fix: the box says that the rest was left out; letters typed into the middle never push the end out.
  assert.deepEqual(fitTyped("", "Why bees dance", 8), {text: "Why bees", isCut: true});
  assert.deepEqual(fitTyped("Why bees", "Why bees!", 9), {text: "Why bees!", isCut: false});
  assert.deepEqual(fitTyped("Why bees", "Why, bees", 8), {text: "Why bees", isCut: true});
  assert.deepEqual(fitTyped("a", "abc", undefined), {text: "abc", isCut: false});
});

test("a text put in at once is cut after its last whole word, a letter typed at the limit stops there (defect)", () => {
  // Defect: a sentence pasted over the limit ended inside a word or on a space ("the Northern Valley Weekly Heral").
  // Fix: what is put in at once ends with its last whole word; one long word, and letters typed one by one, fill the box as before.
  assert.deepEqual(fitTyped("", "The Northern Valley Weekly Herald", 32), {text: "The Northern Valley Weekly", isCut: true});
  assert.deepEqual(fitTyped("", "asks nothing back from anyone", 23), {text: "asks nothing back from", isCut: true}, "no space at the end");
  assert.deepEqual(fitTyped("", "Donaudampfschifffahrt", 10), {text: "Donaudampf", isCut: true});
  assert.deepEqual(fitTyped("Weekly Hera", "Weekly Heral", 11), {text: "Weekly Hera", isCut: true});
  assert.deepEqual(fitTyped("We end", "We all went home end", 14), {text: "We all end", isCut: true}, "the end of the text stays");
});
