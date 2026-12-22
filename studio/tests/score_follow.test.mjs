// Feature: a changed score takes along what it decides (the words on the badge, the tick or cross, the bar, the BEST tag, the winner that is
// lit), as long as those said the same as the score before the change. What a person set against the score stays.
// Run: node --test studio/tests/score_follow.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import path from "node:path";
import {fileURLToPath} from "node:url";
import * as model from "../web/src/project_model.js";

const TEMPLATES_DIR = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../../renderer_web/templates");

function readEntry(name) {
  const contract = JSON.parse(readFileSync(path.join(TEMPLATES_DIR, `${name}.contract.json`), "utf8"));
  return {name: contract.template, useFor: contract.use_for, dataSchema: contract.data_schema, ids: contract.ids,
          actions: contract.actions, example: contract.example};
}

const makeExampleScene = (entry) => model.buildSceneFromTemplate({...entry, example: {...entry.example, starts_with: undefined}}, "scene-1", "Example");

const listLit = (scene) => scene.animations.flatMap((animation) => animation.events).filter((event) => event.action === "highlight").map((event) => event.targets);

// Give me the scene after the item at `place` of the list `listKey` took `values`.
function changeItem(entry, scene, listKey, place, values) {
  const list = scene.data[listKey].map((item, at) => (at === place ? {...item, ...values} : item));
  return model.changeSceneContent(entry, scene, {...scene.data, [listKey]: list});
}

// Give me the scene after `text` was typed letter by letter into a box, as the form saves it.
const typeInto = (entry, scene, listKey, place, key, text) => [...text].reduce((typed, _, end) => changeItem(entry, typed, listKey, place, {[key]: text.slice(0, end + 1)}), scene);

test("a contender's new score changes its badge, the ticks and the one that is lit defect", () => {
  // Defect: the contender with 14 of 14 got the first place and kept its red cross and "6 of 14 work"; the old winner stayed lit.
  // Fix: what said the same as the score before follows it.
  const lineup = readEntry("lineup");
  const changed = changeItem(lineup, makeExampleScene(lineup), "sides", 1, {score: 14});
  assert.equal(changed.data.sides[1].result, "14 of 14 work");
  assert.deepEqual(changed.data.sides.map((side) => side.result_kind), ["bad", "good", "bad"]);
  assert.deepEqual(listLit(changed), [["qwen"]]);
  const back = changeItem(lineup, changed, "sides", 1, {score: 6});
  assert.deepEqual(back.data, makeExampleScene(lineup).data);
  assert.deepEqual(listLit(back), [["haiku"]]);
});

test("words with a number typed on the badge set the score", () => {
  const lineup = readEntry("lineup");
  const scene = makeExampleScene(lineup);
  const votes = changeItem(lineup, scene, "sides", 1, {result: "14 votes"});
  assert.equal(votes.data.sides[1].score, 14);
  assert.equal(votes.data.sides[1].result, "14 votes");
  const typed = typeInto(lineup, scene, "sides", 1, "result", "9 of 10 work");
  assert.deepEqual([typed.data.sides[1].score, typed.data.sides[1].score_of, typed.data.sides[1].result], [9, 10, "9 of 10 work"]);
  const words = changeItem(lineup, scene, "sides", 1, {result: "Needs 2 hours"});
  assert.equal(words.data.sides[1].score, 6, "a number that is no score changes none");
});

test("a tick, words and a lit side set against the score stay", () => {
  const lineup = readEntry("lineup");
  const own = changeItem(lineup, changeItem(lineup, makeExampleScene(lineup), "sides", 1, {result_kind: "good"}), "sides", 1, {result: "Good enough"});
  const changed = changeItem(lineup, own, "sides", 1, {score: 7});
  assert.deepEqual(changed.data.sides.map((side) => side.result_kind), ["good", "good", "bad"]);
  assert.equal(changed.data.sides[1].result, "Good enough");
  const other = {...own, animations: own.animations.map((animation) => ({...animation,
                 events: animation.events.map((event) => (event.action === "highlight" ? {...event, targets: ["gemma"]} : event))}))};
  assert.deepEqual(listLit(changeItem(lineup, other, "sides", 1, {score: 14})), [["gemma"]]);
});

test("the winner of a duel is the side with more points, never the one with the cross defect", () => {
  // Defect: "Winner" stood on the side with the red cross and 2 of 5 points, against 4 of 5, and nothing was said.
  // Fix: the first scores given to two sides decide the tick and the crown.
  const versus = readEntry("versus");
  const scene = makeExampleScene(versus);
  const half = changeItem(versus, scene, "sides", 0, {score: 2, score_of: 5});
  assert.deepEqual(listLit(half), [["haiku"]]);
  const changed = changeItem(versus, half, "sides", 1, {score: 4, score_of: 5});
  assert.deepEqual(changed.data.sides.map((side) => side.result_kind), ["bad", "good"]);
  assert.deepEqual(listLit(changed), [["qwen"]]);
  const face = readEntry("face_off");
  assert.deepEqual(listLit(changeItem(face, makeExampleScene(face), "sides", 0, {score: 1})), [["small"]]);
});

test("a score larger than the number tried makes that number as large", () => {
  const face = readEntry("face_off");
  assert.equal(changeItem(face, makeExampleScene(face), "sides", 0, {score: 20}).data.sides[0].score_of, 20);
});

test("a score larger than the number tried raises that number for every side that had the same defect", () => {
  // Defect: 20 typed on the left side of a duel out of 14 read "20 of 20" there and "14 of 14" on the right. Fix: the sides that shared the number keep sharing it.
  const face = readEntry("face_off");
  const scene = makeExampleScene(face);
  const totalsOf = (changed) => changed.data.sides.map((side) => side.score_of);
  assert.deepEqual(totalsOf(changeItem(face, scene, "sides", 0, {score: 20})), [20, 20]);
  const own = {...scene, data: {...scene.data, sides: [scene.data.sides[0], {...scene.data.sides[1], score_of: 10}]}};
  assert.deepEqual(totalsOf(changeItem(face, own, "sides", 0, {score: 20})), [20, 10], "a number of its own stays");
});

const readRow = (scene) => scene.data.rows[0].values.map((value) => [value.fill, value.best === true]);

function changeValue(entry, scene, place, text) {
  const values = scene.data.rows[0].values.map((value, at) => (at === place ? {...value, text} : value));
  return changeItem(entry, scene, "rows", 0, {values});
}

test("a value typed on the score screen fills its bar and takes the BEST tag defect", () => {
  // Defect: "8 / 10" typed for "14 / 14" left the bar full, longer than the winner's.
  // Fix: the bar and the tag follow the row's numbers.
  const screen = readEntry("score_screen");
  const scene = makeExampleScene(screen);
  assert.deepEqual(readRow(scene), [[1, true], [0.86, false]]);
  const lower = [..."8 / 10"].reduce((typed, _, end) => changeValue(screen, typed, 0, "8 / 10".slice(0, end + 1)), scene);
  assert.deepEqual(readRow(lower), [[0.8, false], [0.86, true]]);
  const times = changeValue(screen, changeValue(screen, lower, 0, "20 s"), 1, "50 s");
  assert.deepEqual(readRow(times), [[0.4, false], [1, true]]);
});

test("the closing line of a score screen takes the new names and the new winner defect", () => {
  // Defect: with both players renamed and the other one ahead, the line still said "Model A wins on score."
  // Fix: the line follows a player's name, and the leader it names.
  const screen = readEntry("score_screen");
  const scene = makeExampleScene(screen);
  const lineOf = (changed) => changed.data.banner.text;
  const renamed = typeInto(screen, typeInto(screen, scene, "players", 0, "name", "Ana"), "players", 1, "name", "Ben");
  assert.equal(lineOf(renamed), "Ana wins on score.");
  assert.equal(lineOf(changeValue(screen, renamed, 0, "8 / 14")), "Ben wins on score.");
  const both = {...renamed, data: {...renamed.data, banner: {id: "result", text: "Ana beat Ben, and Anabel watched."}}};
  assert.equal(lineOf(changeValue(screen, both, 0, "8 / 14")), "Ana beat Ben, and Anabel watched.", "a line that names both is the person's to write");
  assert.equal(lineOf(typeInto(screen, both, "players", 0, "name", "Zoe")), "Zoe beat Ben, and Anabel watched.");
});

test("a row where the smaller number is best keeps that way", () => {
  const screen = readEntry("score_screen");
  const scene = makeExampleScene(screen);
  const seconds = {...scene, data: {...scene.data, rows: [{id: "time", label: "Time", values: [{text: "20 s", fill: 0.4, best: true}, {text: "50 s", fill: 1}]}]}};
  assert.deepEqual(readRow(changeValue(screen, seconds, 1, "10 s")), [[1, false], [0.5, true]]);
});

test("a bar set by hand stays", () => {
  const screen = readEntry("score_screen");
  const scene = makeExampleScene(screen);
  const own = {...scene, data: {...scene.data, rows: [{...scene.data.rows[0], values: [{text: "14 / 14", fill: 0.5}, {text: "12 / 14", fill: 0.3}]}]}};
  assert.deepEqual(readRow(changeValue(screen, own, 0, "13 / 14")), [[0.5, false], [0.3, false]]);
});

test("the block with the best number is the one tagged BEST", () => {
  const blocks = readEntry("stat_blocks");
  const scene = makeExampleScene(blocks);
  const numbers = scene.data.blocks[0].numbers.map((number, at) => (at === 0 ? {...number, value: 2000} : number));
  assert.deepEqual(listLit(changeItem(blocks, scene, "blocks", 0, {numbers})), [["short"]]);
  const writing = scene.data.blocks[0].numbers.map((number, at) => (at === 1 ? {...number, value: 25} : number));
  assert.deepEqual(listLit(changeItem(blocks, scene, "blocks", 0, {numbers: writing})), [["long"]], "the tag was never for this number");
});
