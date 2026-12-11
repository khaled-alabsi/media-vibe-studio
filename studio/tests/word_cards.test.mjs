// The text card is offered as four kinds of word card, each with its own example, actions and boxes.
// Run: node --test studio/tests/word_cards.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {buildSceneFromTemplate, changeSceneContent, makeDefaultSceneTitle, sayToolName} from "../web/src/project_model.js";
import {isShownForRecord, pickFieldsForValue} from "../web/src/schema_rules.js";
import {listKindEntries} from "../web/src/tool_families.js";

const contract = JSON.parse(readFileSync(new URL("../../renderer_web/templates/text_card.contract.json", import.meta.url), "utf8"));
const entry = {name: "text_card", example: contract.example, dataSchema: contract.data_schema};

test("each kind of word card starts with its own example, actions and name defect", () => {
  // Defect: the four cards were one tool starting as a myth, and a new quiz had to be made out of it.
  const kinds = listKindEntries(entry);
  assert.deepEqual(kinds.map((kind) => kind.title), ["Quiz", "Quote", "Definition", "Myth and fact"]);
  for (const {title, entry: kindEntry} of kinds) {
    const scene = buildSceneFromTemplate(kindEntry, "scene-1", "T", "1920x1080");
    const actions = scene.animations.flatMap((animation) => animation.events.map((event) => event.action));
    assert.deepEqual(actions, contract.example.starts_by_kind[scene.data.kind], title);
    assert.equal(makeDefaultSceneTitle(kindEntry, []), title);
  }
  assert.deepEqual(listKindEntries({name: "pie", example: {}}), []);
});

test("changing the kind of card to an empty kind starts from that kind's example defect", () => {
  // Defect: the new kind had no words, so the old card stayed on the picture, dimmed, with an error.
  const quiz = listKindEntries(entry)[0].entry;
  const scene = buildSceneFromTemplate(quiz, "scene-1", "T", "1920x1080");
  const quote = changeSceneContent(entry, scene, {...scene.data, kind: "quote"});
  assert.equal(quote.data.text, contract.example.by_kind.quote.text);
  assert.equal(quote.data.author, contract.example.by_kind.quote.author);
  const own = changeSceneContent(entry, quote, {...quote.data, text: "Mine", author: "Me"});
  const back = changeSceneContent(entry, changeSceneContent(entry, own, {...own.data, kind: "quiz"}),
                                  {...own.data, kind: "quote"});
  assert.deepEqual([back.data.text, back.data.author], ["Mine", "Me"], "a kind that has words keeps them");
});

test("the text card is called a word card everywhere, as its card in the picker is defect", () => {
  assert.equal(sayToolName("text_card"), "word card");
  assert.equal(sayToolName("scene_3d"), "scene 3d");
});

test("a kind's form shows no box of another kind defect", () => {
  const shownKeys = (kind) => {
    const hidden = pickFieldsForValue(entry.dataSchema, {kind}).hiddenKeySet;
    return Object.entries(entry.dataSchema.properties)
      .filter(([key, child]) => !hidden.has(key) && isShownForRecord(child, entry.dataSchema, {kind}))
      .map(([key]) => key).sort();
  };
  assert.deepEqual(shownKeys("quiz"), ["answer", "choices", "kind", "question"]);
  assert.deepEqual(shownKeys("quote"), ["author", "face", "kind", "text"]);
  assert.deepEqual(shownKeys("definition"), ["example", "kind", "meaning", "term", "word_kind"]);
  assert.deepEqual(shownKeys("myth_fact"), ["claim", "fact", "fact_word", "kind", "myth_word"]);
});
