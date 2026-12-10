// A card of another kind brings that kind's own actions: a quiz reveals its answer, a quote names who said it, a
// definition shows its meaning.
// Run: node --test studio/tests/card_kinds.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";

import * as model from "../web/src/project_model.js";

const contract = JSON.parse(readFileSync(new URL("../../renderer_web/templates/text_card.contract.json", import.meta.url), "utf8"));
const CARD = {name: "text_card", ids: {}, dataSchema: contract.data_schema, actions: contract.actions, example: contract.example};

const actionsOf = (scene) => scene.animations.map((animation) => animation.events.map((event) => event.action).join("+"));

function changeKind(scene, kind) {
  return model.changeSceneContent(CARD, scene, {...scene.data, kind});
}

test("each kind of card brings its own actions defect", () => {
  // Defect: a new quiz kept empty animations and never revealed its answer; a quote showed no author.
  const scene = model.buildSceneFromTemplate(CARD, "scene-1", "Card", [1920, 1080]);
  assert.deepEqual(actionsOf(changeKind(scene, "quiz")), ["show", "think", "reveal"]);
  assert.deepEqual(actionsOf(changeKind(scene, "quote")).filter(Boolean), ["show", "author"]);
  assert.deepEqual(actionsOf(changeKind(scene, "definition")).filter(Boolean), ["show", "meaning"]);
  assert.deepEqual(actionsOf(changeKind(changeKind(scene, "quiz"), "myth_fact")), ["show", "stamp", "fact"]);
});

test("the words a person gave each animation stay", () => {
  const scene = model.buildSceneFromTemplate(CARD, "scene-1", "Card", [1920, 1080]);
  const spoken = {...scene, animations: scene.animations.map((animation, at) => ({...animation, words: `line ${at + 1}`}))};
  const quote = changeKind(spoken, "quote");
  assert.deepEqual(quote.animations.map((animation) => animation.words), ["line 1", "line 2", "line 3"]);
});

test("a change that keeps the kind leaves the actions alone", () => {
  const scene = model.buildSceneFromTemplate(CARD, "scene-1", "Card", [1920, 1080]);
  const quiz = changeKind(scene, "quiz");
  const withOwn = {...quiz, animations: quiz.animations.map((animation, at) => (at === 1 ? {...animation, events: []} : animation))};
  assert.deepEqual(actionsOf(model.changeSceneContent(CARD, withOwn, {...withOwn.data, question: "Why?"})), ["show", "", "reveal"]);
});
