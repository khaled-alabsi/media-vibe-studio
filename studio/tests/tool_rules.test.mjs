// Feature: a tool that shows a rule at work follows the rule by itself: a hash table puts each key where its rule sends it, a graph search walks
// the graph from its start, one animation for each step.
// Run: node --test studio/tests/tool_rules.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import path from "node:path";
import {fileURLToPath} from "node:url";
import * as model from "../web/src/project_model.js";
import {followRules, sayRuleChange} from "../web/src/tool_rules.js";

const TEMPLATES_DIR = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../../renderer_web/templates");

function readEntry(name) {
  const contract = JSON.parse(readFileSync(path.join(TEMPLATES_DIR, `${name}.contract.json`), "utf8"));
  return {name: contract.template, useFor: contract.use_for, dataSchema: contract.data_schema, ids: contract.ids,
          actions: contract.actions, example: contract.example};
}

const table = readEntry("hash_table");
const walk = readEntry("graph_walk");
const makeExampleScene = (entry) => model.buildSceneFromTemplate({...entry, example: {...entry.example, starts_with: undefined}}, "scene-1", "Example");
const listSteps = (scene) => scene.animations.map((animation) => animation.events.map((event) => [event.action, ...(event.targets || [])]));

// Give me the scene after its content became `data`, as the page saves it.
const change = (entry, scene, data) => followRules(entry, scene, model.changeSceneContent(entry, scene, {...scene.data, ...data}));

const changeEvent = (scene, place, targets) => ({...scene, animations: scene.animations.map((animation, at) => (at === place
  ? {...animation, events: animation.events.map((event, index) => (index === 0 ? {...event, targets} : event))} : animation))});

test("the examples already are what their rule makes of them", () => {
  for (const entry of [table, walk]) {
    const scene = makeExampleScene(entry);
    assert.deepEqual(followRules(entry, {...scene, data: {}}, scene), scene, entry.name);
  }
});

test("a key goes into the bucket its rule sends it to defect", () => {
  // Defect: "Peter" has five letters and stayed in bucket 3 under "len(key) % 4", and nothing said so.
  // Fix: the table's rule is a choice, and the tool places every key by it.
  const scene = makeExampleScene(table);
  const typed = change(table, scene, {entries: [["Peter", 3], ["dog", 3]]});
  assert.deepEqual(typed.data.entries, [["Peter", 1], ["dog", 3]]);
  const put = changeEvent(scene, 0, ["Anna", 3]);
  assert.deepEqual(followRules(table, scene, put).animations[0].events[0].targets, ["Anna", 0]);
  const sums = change(table, scene, {placed_by: "letter_sum"});
  assert.deepEqual(sums.data.entries, [["cat", (3 + 1 + 20) % 4], ["dog", (4 + 15 + 7) % 4]]);
  assert.equal(sums.data.hash_rule, "sum of letters % 4");
});

test("fewer buckets keep every key inside the table and the rule's words name them defect", () => {
  // Defect: with three buckets the scene stopped, "event names bucket 3; the table has buckets 0 to 2".
  // Fix: the keys, the looked-up ones too, are placed again.
  const changed = change(table, makeExampleScene(table), {buckets: 3});
  assert.deepEqual(changed.data.entries, [["cat", 0], ["dog", 0]]);
  assert.equal(changed.data.hash_rule, "len(key) % 3");
  assert.deepEqual(listSteps(changed).slice(0, 3), [[["put", "owl", 0]], [["get", "dog"], ["get", "eagle", 2]], [["put", "eagle", 2]]]);
  const byHand = change(table, change(table, makeExampleScene(table), {placed_by: "hand"}), {buckets: 3});
  assert.deepEqual(byHand.data.entries, [["cat", 0], ["dog", 0]], "a bucket that is gone is the one the count wraps round to");
});

test("a bucket typed past the table's end stays as typed, so its box can say it is wrong defect", () => {
  // Defect: 9 typed in a table of 4 buckets became 1 with no word. Fix: only another number of buckets moves a key placed by hand.
  const byHand = change(table, makeExampleScene(table), {placed_by: "hand"});
  assert.deepEqual(change(table, byHand, {entries: [["cat", 3], ["dog", 9]]}).data.entries, [["cat", 3], ["dog", 9]]);
});

test("the grown table holds the keys the table has when it grows defect", () => {
  // Defect: a key added after the resize was set stopped the scene: "resize.entries names Ana ..., but the table holds ...".
  // Fix: the grown table's keys are worked out from the keys before it.
  const scene = makeExampleScene(table);
  const typed = change(table, scene, {entries: [["cat", 3], ["Peter", 3]]});
  assert.deepEqual(typed.data.resize.entries, [["cat", 3], ["Peter", 5], ["owl", 3], ["eagle", 5]]);
  assert.deepEqual(followRules(table, scene, changeEvent(scene, 0, ["Anna", 3])).data.resize.entries, [["cat", 3], ["dog", 3], ["Anna", 4], ["eagle", 5]]);
  assert.equal(change(table, scene, {buckets: 8 - 1}).data.resize.buckets, 8);
});

test("a key pulled into another bucket turns the rule off", () => {
  const pulled = change(table, makeExampleScene(table), {entries: [["cat", 2], ["dog", 3]]});
  assert.equal(pulled.data.placed_by, "hand");
  assert.deepEqual(pulled.data.entries, [["cat", 2], ["dog", 3]]);
  const {placed_by, ...older} = makeExampleScene(table).data;
  const old = {...makeExampleScene(table), data: older};
  assert.deepEqual(change(table, old, {entries: [["Peter", 3], ["dog", 3]]}).data.entries, [["Peter", 3], ["dog", 3]], "a scene from before keeps its keys where they are");
});

const list = readEntry("linked_list");

test("a step of a linked list stays with its node when the nodes change places defect", () => {
  // Defect: after Dana was dragged to the front, "Remove a node" took out Ann instead of Ben, since the step names place 1.
  // Fix: the steps follow the node they were made for.
  const scene = {...makeExampleScene(list), data: {values: ["Ann", "Ben", "Cleo", "Dana"], show_null: true}};
  assert.deepEqual(listSteps(scene), [[["show"], ["point", "head", 0]], [["insert", 2, 9]], [["remove", 1]]]);
  const moved = change(list, scene, {values: ["Dana", "Ann", "Ben", "Cleo"]});
  assert.deepEqual(listSteps(moved), [[["show"], ["point", "head", 1]], [["insert", 3, 9]], [["remove", 2]]], "Ann, before Cleo, Ben");
  const typed = change(list, scene, {values: ["Ann", "Bert", "Cleo", "Dana"]});
  assert.deepEqual(listSteps(typed), listSteps(scene));
  const longer = change(list, scene, {values: ["Eve", "Ann", "Ben", "Cleo", "Dana"]});
  assert.deepEqual(listSteps(longer).slice(1), [[["insert", 3, 9]], [["remove", 2]]]);
  const shorter = change(list, scene, {values: ["Ann", "Cleo", "Dana"]});
  assert.deepEqual(listSteps(shorter), [[["show"], ["point", "head", 0]], [["insert", 1, 9]], []], "the removed node's own step goes with it");
});

test("a list with one node left still draws defect", () => {
  // Defect: 'Action 1 of animation 2: New place is "2", which the content does not hold' stopped the scene.
  // Fix: a place whose node is gone becomes the end of the list.
  let scene = {...makeExampleScene(list), data: {values: ["Ann", "Ben", "Cleo", "Dana"], show_null: true}};
  for (const values of [["Ann", "Ben", "Cleo"], ["Ann", "Ben"], ["Ann"]]) {
    scene = change(list, scene, {values});
  }
  assert.deepEqual(listSteps(scene), [[["show"], ["point", "head", 0]], [["insert", 1, 9]], []]);
});

test("a menu of places names what stands there at that moment", () => {
  const data = {values: ["Ann", "Ben", "Cleo"]};
  const labelsOf = (entry, action, slotPlace, content, priorEvents = []) => model.listPlaceLabels(entry, action, slotPlace, content, priorEvents);
  assert.deepEqual(labelsOf(list, "remove", 0, data, [{action: "insert", targets: [1, "Dana"]}]), {0: "Ann (0)", 1: "Dana (1)", 2: "Ben (2)", 3: "Cleo (3)"});
  assert.deepEqual(labelsOf(list, "insert", 0, data), {0: "before Ann (0)", 1: "before Ben (1)", 2: "before Cleo (2)", 3: "at the end (3)"});
  assert.deepEqual(labelsOf(list, "highlight", null, data), {0: "Ann (0)", 1: "Ben (1)", 2: "Cleo (2)"});
  assert.deepEqual(labelsOf(readEntry("data_structure"), "swap", 1, {kind: "array", values: [5, 7]}, [{action: "swap", targets: [0, 1]}]), {0: "7 (0)", 1: "5 (1)"});
  assert.deepEqual(labelsOf(readEntry("bits"), "flip", null, {bits: "0110"}), {0: "1", 1: "2", 2: "4", 3: "8"}, "a bit by what it is worth");
});

const NODES = ["a", "b", "c", "d"].map((id) => ({id, label: id.toUpperCase()}));
const EDGES = [["a", "b"], ["a", "c"], ["b", "d"], ["c", "d"]].map(([from, to]) => ({from, to}));

test("a search walks the graph level by level, and a stack walks it down first defect", () => {
  // Defect: the search was worked out by the person, and after the queue was changed to a stack the order stayed as it was.
  // Fix: with a start the tool makes the steps, one animation each.
  const queue = change(walk, makeExampleScene(walk), {nodes: NODES, edges: EDGES});
  assert.deepEqual(listSteps(queue), [
    [["show"]],
    [["visit", "a"], ["frontier", "b", "c"]],
    [["explore", "a->b"], ["visit", "b"], ["frontier", "c", "d"]],
    [["explore", "a->c"], ["visit", "c"], ["frontier", "d"]],
    [["explore", "b->d"], ["visit", "d"], ["frontier"]],
  ]);
  const stack = change(walk, queue, {frontier: "stack"});
  assert.deepEqual(listSteps(stack).slice(2), [
    [["explore", "a->b"], ["visit", "b"], ["frontier", "d", "c"]],
    [["explore", "b->d"], ["visit", "d"], ["frontier", "c"]],
    [["explore", "a->c"], ["visit", "c"], ["frontier"]],
  ]);
});

test("the words stay with their step, and steps a person changed stay theirs", () => {
  const scene = makeExampleScene(walk);
  const spoken = {...scene, animations: scene.animations.map((animation, at) => ({...animation, words: `Sentence ${at + 1}`}))};
  const stack = change(walk, spoken, {frontier: "stack"});
  assert.deepEqual(stack.animations.map((animation) => animation.words).slice(0, 4), ["Sentence 1", "Sentence 2", "Sentence 3", "Sentence 4"]);
  const shorter = change(walk, spoken, {nodes: NODES.slice(0, 2), edges: EDGES.slice(0, 1)});
  assert.deepEqual(shorter.animations.map((animation) => animation.words), ["Sentence 1", "Sentence 2", "Sentence 3", "Sentence 4"], "a sentence is never dropped");
  const own = changeEvent(scene, 1, ["c"]);
  assert.deepEqual(followRules(walk, scene, own), own, "a step changed by hand is kept");
  assert.deepEqual(listSteps(change(walk, own, {nodes: NODES, edges: [...EDGES.slice(0, 2), {from: "b", to: "d"}]}))[1][0], ["visit", "c"]);
});

test("a line without arrow heads is walked both ways, and a start that is gone becomes the first node", () => {
  const scene = change(walk, makeExampleScene(walk), {directed: false, start: "c"});
  assert.deepEqual(listSteps(scene).slice(1), [[["visit", "c"], ["frontier", "a"]], [["visit", "a"], ["frontier", "b"]], [["explore", "a->b"], ["visit", "b"], ["frontier"]]]);
  const gone = change(walk, change(walk, makeExampleScene(walk), {start: "c"}), {nodes: NODES.slice(0, 2), edges: EDGES.slice(0, 1)});
  assert.equal(gone.data.start, "a");
  assert.deepEqual(listSteps(gone)[1], [["visit", "a"], ["frontier", "b"]]);
});

test("a removed start hands the search to the node that reaches most, and the note names what it cannot reach defect", () => {
  // Defect: the search went on from the first node of the list, left others unvisited, and nothing said so.
  // Fix: the node from which most others are reached takes over, and the note says where the search starts and what it does not reach.
  const nodes = ["a", "b", "c", "d"].map((id) => ({id, label: id.toUpperCase()}));
  const scene = change(walk, makeExampleScene(walk), {nodes, edges: [{from: "a", to: "b"}, {from: "a", to: "c"}, {from: "c", to: "d"}]});
  const gone = change(walk, scene, {nodes: nodes.slice(1), edges: [{from: "c", to: "d"}]});
  assert.equal(gone.data.start, "c");
  assert.equal(sayRuleChange(scene, gone), "The search starts at “C” now. It does not reach “B”");
  const cut = change(walk, scene, {edges: [{from: "a", to: "b"}, {from: "c", to: "d"}]});
  assert.equal(sayRuleChange(scene, cut), "The search does not reach “C” and “D” now");
  assert.equal(sayRuleChange(scene, change(walk, scene, {start: "c"})), "It does not reach “A” and “B”", "a start the person chose is not told again");
  assert.equal(sayRuleChange(scene, scene), "");
});

test("without a start every step is the person's", () => {
  const {start, ...data} = makeExampleScene(walk).data;
  const scene = {...makeExampleScene(walk), data};
  assert.deepEqual(listSteps(change(walk, scene, {frontier: "stack"})), listSteps(scene));
});
