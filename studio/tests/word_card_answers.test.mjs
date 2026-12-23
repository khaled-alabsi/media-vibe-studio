// The word card as a person builds with it: the right answer of a quiz stays right when an answer is added before it, the bar goes with the kind it
// belonged to, a scene nobody named is called by its kind, and the word "New" is typed over.
// Run: node --test studio/tests/word_card_answers.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";

import {addBeside, findPictureBox, isShownByKind, moveFieldItem, removeFieldItem} from "../web/src/field_pick.js";
import {isNewWord} from "../web/src/new_item.js";
import {followKindTitle} from "../web/src/project_model.js";
import {followItemPlace} from "../web/src/schema_rules.js";

const contract = JSON.parse(readFileSync(new URL("../../renderer_web/templates/text_card.contract.json", import.meta.url), "utf8"));
const CARD = {name: "text_card", dataSchema: contract.data_schema, actions: contract.actions, example: contract.example};
const SCHEMA = contract.data_schema;
const QUIZ = {kind: "quiz", question: "Closest to the sun?", choices: ["Venus", "Mercury", "Mars"], answer: 1};

const sayRight = (data) => data.choices[data.answer];

test("the right answer stays right when another answer is added, moved or removed defect", () => {
  // Defect: an answer added before the right one took its place, so the video marked "New" as the planet closest to the sun.
  // Fix: the number that marks the right answer follows its answer past a new one too.
  assert.equal(sayRight(addBeside(QUIZ, "choices.0", "choices.0", SCHEMA).data), "Mercury");
  assert.equal(sayRight(addBeside(QUIZ, "choices.1", "choices.1", SCHEMA).data), "Mercury");
  assert.equal(sayRight(addBeside(QUIZ, "choices.2", "choices.2", SCHEMA).data), "Mercury");
  assert.equal(sayRight(moveFieldItem(QUIZ, "choices.0", "choices.2", SCHEMA)), "Mercury");
  assert.equal(sayRight(removeFieldItem(QUIZ, "choices.0", SCHEMA)), "Mercury");
  assert.equal(followItemPlace(1, {kind: "add", index: 1}, 4), 2);
  assert.equal(followItemPlace(1, {kind: "add", index: 3}, 4), 1);
});

test("a thing its card no longer draws is not the picked one defect", () => {
  // Defect: the bar of a quiz's answer stayed over the definition the card had become, and its Add changed answers nobody saw.
  // Fix: a thing whose box the chosen kind hides is not picked any more.
  assert.equal(isShownByKind(SCHEMA, QUIZ, "choices.1"), true);
  assert.equal(isShownByKind(SCHEMA, {...QUIZ, kind: "definition", term: "Word", meaning: "What it says"}, "choices.1"), false);
  assert.equal(isShownByKind(SCHEMA, {...QUIZ, kind: "myth_fact"}, "fact_word"), true);
  assert.equal(isShownByKind(SCHEMA, {...QUIZ, kind: "quote"}, "fact_word"), false, "a box shown for another kind only");
  assert.equal(isShownByKind(SCHEMA, QUIZ, "animations.1.events.0"), true, "an action is no part of the content");
});

test("a scene nobody named is called by the kind its card has now defect", () => {
  // Defect: a definition made into a quiz was still called "Definition" in the list of scenes.
  // Fix: a name the studio gave follows the kind, numbered when another scene has it; a name a person typed stays.
  const definition = {id: "s2", title: "Definition", titleIsDefault: true, template: "text_card", data: {...contract.example.by_kind.definition}};
  const quiz = {...definition, data: QUIZ};
  assert.equal(followKindTitle(CARD, [{id: "s1", title: "Chapter"}, definition], definition, quiz).title, "Quiz");
  assert.equal(followKindTitle(CARD, [{id: "s1", title: "Quiz"}, definition], definition, quiz).title, "Quiz 2");
  const named = {...definition, title: "My words", titleIsDefault: false};
  assert.equal(followKindTitle(CARD, [named], named, {...named, data: QUIZ}).title, "My words");
  assert.equal(followKindTitle(CARD, [quiz], quiz, {...quiz, data: {...QUIZ, question: "Why?"}}).title, "Definition", "the kind stayed: the name does too");
});

test("the photo of a quote is changed by a double-click on it defect", () => {
  // Defect: "Choose a picture" beside the quote took no click. Fix: the page marks the photo as `face`, whose box the bar finds.
  const quote = {...contract.example.by_kind.quote, face: {src: ""}};
  const box = findPictureBox(SCHEMA, quote, "face", "face.src");
  assert.equal(box.path, "face.src");
});

test("the word a new thing starts with is known, so a tap on its box selects it defect", () => {
  // Defect: on a phone, typing after Add gave "NewJupiter". Fix: a tap on the box selects the word "New", and nothing a person typed.
  for (const word of ["New", "New 2", "New 13", "new"]) {
    assert.equal(isNewWord(word), true, word);
  }
  for (const word of ["", "Newton", "New York", "Venus", "New 2 you", 7]) {
    assert.equal(isNewWord(word), false, String(word));
  }
});
