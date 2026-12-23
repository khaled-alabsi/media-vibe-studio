// Features: the form's rules of round 14, each finishing a fix an earlier round left half done: a new item goes on from the items before it (a period's
// name, a funnel level's number), a new gauge bar has a name, a key added to a hash table is copied into the table it grows to, a quiz's right answer is
// chosen by the answers' own words, a new pendulum and a new 3D place stand free, and a tree walk starts at the top.
// Run: node --test studio/tests/round14_tool_rules.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync, readdirSync} from "node:fs";
import path from "node:path";
import {fileURLToPath} from "node:url";
import * as model from "../web/src/project_model.js";
import * as rules from "../web/src/schema_rules.js";
import {isSectionOpen, readSectionStates, writeSectionState} from "../web/src/section_memory.js";

const TEMPLATES_DIR = path.resolve(path.dirname(fileURLToPath(import.meta.url)),
                                   "../../renderer_web/templates");

// Give me a tool as the studio's catalogue gives it, read from the tool's own contract file, its schema laid out as the page lays it.
function readEntry(name) {
  const contract = JSON.parse(readFileSync(path.join(TEMPLATES_DIR, `${name}.contract.json`), "utf8"));
  return {name: contract.template, useFor: contract.use_for, hint: contract.hint, dataSchema: rules.expandSchemaRefs(contract.data_schema), ids: contract.ids,
          actions: contract.actions, example: contract.example};
}

const racing = readEntry("racing_bars");
const funnel = readEntry("funnel");
const gauge = readEntry("gauge");

test("a new period of racing bars starts with the last period's values defect", () => {
  // Defect: a new period started with every racer at 0, so Play ended with all the bars collapsing.
  const periodSchema = racing.dataSchema.properties.periods.items;
  const siblings = [{label: 2000, values: {a: 5, b: 3}}, {label: 2020, values: {a: 4, b: 9}}];
  const added = rules.continueSeries({label: "", values: {}}, periodSchema, siblings);
  assert.deepEqual(added.values, {a: 4, b: 9});
  assert.notEqual(added.values, siblings[1].values, "a copy, so changing the new period leaves the old one");
  assert.deepEqual(rules.continueSeries({label: "", values: {a: 1}}, periodSchema, siblings).values, {a: 1}, "values already given stay");
});

test("a new period of racing bars is named after the last one defect", () => {
  // Defect: a new period of a racing bars chart started with an empty name, which the page then marked red.
  // Fix: the name goes on from the periods before it ("2025" after "2024", "Q3" after "Q2", 2040 after 2000 and 2020).
  const periodSchema = racing.dataSchema.properties.periods.items;
  const next = (labels) => rules.continueSeries({label: "", values: {}}, periodSchema, labels.map((label) => ({label, values: {}}))).label;
  assert.equal(next(["2023", "2024"]), "2025");
  assert.equal(next(["Q1", "Q2"]), "Q3");
  assert.equal(next(["Week 9"]), "Week 10");
  assert.equal(next(["07"]), "08");
  assert.equal(next([2000, 2020]), 2040);
  assert.equal(next([2000]), 2001);
  assert.equal(next(["Spring"]), "Spring 2");
  assert.equal(next([]), "");
});

test("a new period never takes a name another period holds defect", () => {
  // Defect: periods named alike would race as one.
  // Fix: a name another period already holds is skipped, the one after it is taken.
  const periodSchema = racing.dataSchema.properties.periods.items;
  const siblings = ["2024", "2025", "2023"].map((label) => ({label, values: {}}));
  assert.equal(rules.continueSeries({label: "", values: {}}, periodSchema, siblings).label, "2026");
});

test("a new funnel level keeps the narrowing of the levels around it defect", () => {
  // Defect: a new funnel level copied the number of the example's last level, so it was as wide as the one above it.
  // Fix: its number follows the narrowing of the last two levels (1000, 300, 90 go on to 27), half of the only level, and nothing when a level has none.
  const levelSchema = funnel.dataSchema.properties.levels.items;
  const levels = (numbers) => numbers.map((value, index) => ({id: `l${index}`, name: `Level ${index}`, ...(value === null ? {} : {value})}));
  const next = (numbers) => rules.continueSeries({id: "", name: "x", value: 5}, levelSchema, levels(numbers)).value;
  assert.equal(next([1000, 300, 90]), 27);
  assert.equal(next([100, 50]), 25);
  assert.equal(next([80]), 40);
  assert.equal(next([100, null]), 5, "a level with no number leaves the new level's own");
});

test("a new gauge bar has a name of its own defect", () => {
  // Defect: a new bar of a gauge started with an empty name, which the page marked red.
  // Fix: it is named "Bar 1", then "Bar 2" (the first number no other bar's name holds).
  const barSchema = gauge.dataSchema.properties.bars.items;
  const listSchema = gauge.dataSchema.properties.bars;
  const name = (siblings) => rules.fillNewShownName({id: "bar1", label: ""}, listSchema, barSchema, "bar", siblings.map((label) => ({id: label, label}))).label;
  assert.equal(name([]), "Bar 1");
  assert.equal(name(["Bar 1"]), "Bar 2");
  assert.equal(name(["CPU", "Bar 1"]), "Bar 2");
  const named = {id: "x", label: "Disk"};
  assert.deepEqual(rules.fillNewShownName(named, listSchema, barSchema, "bar", []), named, "a name already there stays");
});

const hashTable = readEntry("hash_table");
const textCard = readEntry("text_card");
const physics = readEntry("physics");
const scene3d = readEntry("scene_3d");
const tree = readEntry("tree");

test("a key added to a hash table that grows is copied into the grown table, and one removed or renamed follows defect", () => {
  // Defect: a key added to the table was missing from the table it grows to, so the page told the writer the grown table lacked the key.
  // Fix: the key is added to the grown table in the same bucket (the last one when the grown table has fewer), a removed key leaves it, a renamed key is renamed there.
  const scene = model.buildSceneFromTemplate(hashTable, "s1", "Table");
  const data = scene.data;
  const grown = (entries) => model.changeSceneContent(hashTable, scene, {...data, entries}).data.resize.entries;
  assert.deepEqual(grown([...data.entries, ["fox", 2]]).map((pair) => pair[0]), ["cat", "dog", "owl", "eagle", "fox"], "the new key is in the grown table");
  assert.deepEqual(grown([...data.entries, ["fox", 2]]).at(-1), ["fox", 2]);
  assert.deepEqual(grown([["cat", 3]]).map((pair) => pair[0]), ["cat", "owl", "eagle"], "a key taken out of the table leaves the grown table");
  assert.deepEqual(grown([["cat", 3], ["hound", 3]]).map((pair) => pair[0]), ["cat", "hound", "owl", "eagle"], "one key renamed is renamed in its place in the grown table");
  const smaller = model.changeSceneContent(hashTable, scene, {...data, resize: {...data.resize, buckets: 3}, entries: [...data.entries, ["fox", 3]]});
  assert.deepEqual(smaller.data.resize.entries.at(-1), ["fox", 2], "a bucket past the grown table's last is the last one");
  const noGrowth = {...data};
  delete noGrowth.resize;
  const plain = model.changeSceneContent(hashTable, {...scene, data: noGrowth}, {...noGrowth, entries: [...noGrowth.entries, ["fox", 1]]});
  assert.equal(plain.data.resize, undefined, "a table that does not grow gets no grown table made up");
});

test("a quiz's right answer is chosen by the answers' own words and follows the answer when the answers change defect", () => {
  // Defect: the right answer was a number counted from 0, so a writer had to count the answers and a removed answer made the number point at another one.
  // Fix: `index_of` makes it a choice of the answers' words, and the number follows an answer that is removed or moved.
  const choices = rules.listItemChoices(["Paris", "", "Rome", "Paris"], "answer");
  assert.deepEqual(choices.map((choice) => choice.label), ["Paris", "(empty answer 2)", "Rome", "Paris (2)"]);
  assert.deepEqual(choices.map((choice) => choice.value), ["0", "1", "2", "3"]);
  assert.equal(textCard.dataSchema.properties.answer.index_of, "choices");
  assert.equal(rules.followItemPlace(2, {kind: "remove", index: 0}, 3), 1, "an answer before the right one is removed");
  assert.equal(rules.followItemPlace(1, {kind: "remove", index: 2}, 2), 1, "an answer after it is removed");
  assert.equal(rules.followItemPlace(2, {kind: "remove", index: 2}, 2), undefined,
               "the right answer itself is removed: no other answer is marked right by that, the person chooses again");
  assert.equal(rules.followItemPlace(1, {kind: "move", index: 1, direction: -1}, 3), 0, "the right answer moves up");
  assert.equal(rules.followItemPlace(0, {kind: "move", index: 1, direction: -1}, 3), 1, "the answer it swapped with");
  assert.equal(rules.followItemPlace(2, {kind: "move", index: 1, direction: -1}, 3), 2, "an answer that did not move");
});

test("a new pendulum starts a step from the others and bodies keep off each other, a pendulum's ball included defect", () => {
  // Defect: a new pendulum hung from the same point as the last one, and the form never said so.
  // Fix: the pendulums' `distinct` names the pivot (a pair of numbers) as the place, so a new one takes a free place and a shared one is reported.
  const pendulumList = physics.dataSchema.properties.pendulums;
  assert.deepEqual(pendulumList.distinct.keys, ["pivot"]);
  const placed = rules.findFreePlace(physics.example.data.pendulums, pendulumList.items, pendulumList.distinct);
  assert.ok(Array.isArray(placed.pivot) && placed.pivot.length === 2, "the new place is a pair");
  assert.notDeepEqual(placed.pivot, physics.example.data.pendulums[0].pivot, "not where the first pendulum hangs");
  assert.ok(placed.pivot[0] >= 0 && placed.pivot[0] <= 1920 && placed.pivot[1] >= 0 && placed.pivot[1] <= 1080, "inside the picture");
  const twin = [{id: "a", pivot: [500, 100], body: "x"}, {id: "b", pivot: [500, 100], body: "y"}];
  assert.deepEqual(rules.findSharedPlaces(twin, pendulumList.distinct), [{index: 1, otherIndex: 0}], "two pendulums on one point are reported");
  const bodyList = physics.dataSchema.properties.bodies;
  const bodyPlaced = rules.findFreePlace(physics.example.data.bodies, bodyList.items, bodyList.distinct);
  assert.ok(!physics.example.data.bodies.some((body) => body.x === bodyPlaced.x && body.y === bodyPlaced.y), "a new body is not on the ball (a body) of a pendulum");
});

test("a 3D move to a place starts a step from the person it belongs to defect", () => {
  // Defect: a new walk, run or drive started at 0 and 0, the middle of the picture, wherever the person stood.
  // Fix: `start_between` with one name and a step starts the place a step from the person or the thing.
  const toField = scene3d.dataSchema.properties.moves.items.properties.to;
  const data = {people: [{id: "lena", x: 2, z: 1}], objects: [{id: "car", x: -4, z: 0.5}]};
  assert.deepEqual(model.findStartBetween(toField.start_between, {who: "lena", do: "walk"}, data), [4, 1]);
  assert.deepEqual(model.findStartBetween(toField.start_between, {who: "car", do: "drive"}, data), [-2, 0.5], "a thing of the second list");
  assert.equal(model.findStartBetween(toField.start_between, {who: "nobody"}, data), undefined, "a person the scene lacks leaves the plain start");
  const moveSchema = scene3d.dataSchema.properties.moves.items;
  const record = {who: "lena", animation: 1, do: "idle"};
  const followed = rules.followShownBoxes(moveSchema, {...record, do: "walk"}, "do", (child, shown) => model.findStartBetween(child.start_between, shown, data) ?? [0, 0]);
  assert.deepEqual(followed.to, [4, 1], "choosing Walk gives the place a step from the person");
});

test("a tree walk starts at the top node, a new one and one changed from another action defect", () => {
  // Defect: a walk down a tree could start at any node, so the dot did not run from the top.
  // Fix: a new walk, and an action changed to a walk, begin with the top node; the first node chosen in an empty walk adds the top node before it.
  const data = tree.example.data;
  assert.equal(model.findPathStartId(tree, "walk", data), "site");
  assert.equal(model.findPathStartId(tree, "show", data), undefined, "an action that walks no tree has no start");
  const fromHighlight = model.completeEvent(tree, data, {action: "walk", targets: ["src", "app"]}, "highlight");
  assert.deepEqual(fromHighlight.targets, ["site", "src", "app"]);
  const alreadyTop = model.completeEvent(tree, data, {action: "walk", targets: ["site", "public"]}, "highlight");
  assert.deepEqual(alreadyTop.targets, ["site", "public"], "a walk that starts at the top stays");
  assert.deepEqual(model.completeEvent(tree, data, {action: "walk", targets: []}, "show").targets, ["site"], "a new walk offers the top node first");
  assert.equal(model.describeTargetRule(tree, "walk", data).startId, "site");
});

test("every action of the typed tools has a box of its own kind for each target defect", () => {
  // Defect: the bits, the clock, the cycle, the data structure, the gantt, the gauge and the hash table took the targets of most actions as one typed text.
  // Fix: each such action has `target_slots`, so every place of its targets has a box or a choice of its own kind.
  const bits = readEntry("bits");
  const clock = readEntry("clock");
  const cycle = readEntry("cycle");
  const dataStructure = readEntry("data_structure");
  const gantt = readEntry("gantt");
  const gauge = readEntry("gauge");
  const kindsOf = (entry, action, data) => model.listTargetSlots(entry, action, data).map((slot) => model.readSlotKind(slot));
  assert.deepEqual(kindsOf(bits, "set"), ["positions", "number"]);
  assert.deepEqual(kindsOf(bits, "shift"), ["names", "number"]);
  assert.deepEqual(["clock", "countdown", "stopwatch"].map((mode) => kindsOf(clock, "run", {mode}).join()), ["value", "number", "number"]);
  assert.deepEqual(kindsOf(clock, "mark"), ["text"]);
  assert.deepEqual(kindsOf(cycle, "start"), ["ids"]);
  assert.deepEqual(kindsOf(cycle, "advance"), ["number"]);
  assert.deepEqual(["compare", "swap", "set", "point", "count", "push", "enqueue"].map((action) => kindsOf(dataStructure, action).join()),
                   ["positions,positions", "positions,positions", "positions,value", "text,positions", "ids,value", "value", "value"]);
  assert.deepEqual(["today", "progress", "delay"].map((action) => kindsOf(gantt, action).join()), ["number", "ids,number", "ids,number"]);
  assert.deepEqual(kindsOf(gauge, "set", {kind: "dial"}), ["number"], "a dial takes one number");
  assert.deepEqual(kindsOf(gauge, "set", {kind: "bars"}), ["ids", "number"], "bars take a bar and a number");
  assert.deepEqual(["put", "get", "remove"].map((action) => kindsOf(hashTable, action).join()), ["value,positions", "value,positions", "value"]);
  const bitScene = {bits: "00101101"};
  assert.deepEqual(model.listSlotPositionLists(bits, "set", bitScene)[0], [7, 6, 5, 4, 3, 2, 1, 0], "the bit places are the characters of the bits");
  assert.deepEqual(model.listSlotPositionLists(hashTable, "put", hashTable.example.data)[1], [0, 1, 2, 3, 4, 5, 6, 7], "the buckets are as many as the table has after it grows");
  const arranged = model.completeEvent(bits, bitScene, {action: "set", targets: []}, "show");
  assert.deepEqual(arranged.targets, [0, 0], "a new set starts with the first bit and the value 0");
  const compared = model.completeEvent(dataStructure, dataStructure.example.data, {action: "compare", targets: []}, "show");
  assert.deepEqual(compared.targets, [0], "a compare starts with one cell: the second is optional");
  const advanced = model.completeEvent(cycle, cycle.example.data, {action: "advance", targets: []}, "show");
  assert.deepEqual(advanced.targets, [], "an advance with no number stays one stage, as the contract says");
  const changed = model.changeSlotTarget(model.listTargetSlots(dataStructure, "compare"), [], [1], 1, 3, {positionLists: [[0, 1, 2, 3], [0, 1, 2, 3]]});
  assert.deepEqual(changed, [1, 3]);
  const cleared = model.changeSlotTarget(model.listTargetSlots(dataStructure, "compare"), [], [1, 3], 1, "", {positionLists: [[0, 1, 2, 3], [0, 1, 2, 3]]});
  assert.deepEqual(cleared, [1], "the optional second cell left out");
});

// A storage that works as the browser's does, in memory.
function makeStorage() {
  const held = new Map();
  return {getItem: (key) => (held.has(key) ? held.get(key) : null), setItem: (key, value) => held.set(key, String(value))};
}

test("a section a user opens or folds stays so for that scene and no other defect", () => {
  // Defect: a section of the scene's details came back open on every visit, so a long form could not be kept folded to the part in use.
  // Fix: the choice is remembered for the scene, and a scene the user has not touched shows each section as its own default says.
  const storage = makeStorage();
  assert.equal(isSectionOpen("folder/scene-1", "Content", true, storage), true, "an untouched section starts as its default");
  assert.equal(isSectionOpen("folder/scene-1", "Language", false, storage), false);
  writeSectionState("folder/scene-1", "Content", false, storage);
  writeSectionState("folder/scene-1", "Language", true, storage);
  assert.equal(isSectionOpen("folder/scene-1", "Content", true, storage), false, "a folded section stays folded");
  assert.equal(isSectionOpen("folder/scene-1", "Language", false, storage), true, "an opened section stays open");
  assert.equal(isSectionOpen("folder/scene-2", "Content", true, storage), true, "another scene keeps its own");
  assert.deepEqual(readSectionStates("folder/scene-1", storage), {Content: false, Language: true});
  const broken = {getItem: () => { throw new Error("blocked"); }, setItem: () => { throw new Error("blocked"); }};
  writeSectionState("folder/scene-1", "Content", false, broken);
  assert.equal(isSectionOpen("folder/scene-1", "Content", true, broken), true, "a page with no storage opens each section as its default says");
  assert.deepEqual(readSectionStates("folder/scene-1", {getItem: () => "not json"}), {});
});

test("a chalkboard mark has a box for the animation that wipes it, and every tool says what it is for in everyday words defect", () => {
  // Defect: the chalkboard's mark had no end the page could show, and the page drew the models' long sentences with code words in backticks.
  // Fix: the mark has an `until` setting (an animation number, empty: the ring stays), and every tool, and each action whose model text holds a code word, has a `hint`.
  const chalkboard = readEntry("chalkboard");
  const fields = model.listEventFields(chalkboard, "mark");
  assert.deepEqual(fields.map((field) => field.key), ["until"]);
  assert.equal(fields[0].schema.title, "Wiped off at the end of animation");
  assert.equal(fields[0].schema.required, undefined, "left empty, the ring stays until the scene ends");
  const completed = model.completeEvent(chalkboard, chalkboard.example.data, {action: "mark", targets: ["wir"]}, "write");
  assert.equal(completed.until, undefined, "a new mark starts with no end");
  const moved = model.completeEvent(chalkboard, chalkboard.example.data, {action: "write", targets: ["wir"], until: 3}, "mark");
  assert.equal(moved.until, undefined, "an end animation does not follow the mark into another action");
  const names = readdirSync(TEMPLATES_DIR).filter((file) => file.endsWith(".contract.json")).map((file) => file.replace(".contract.json", ""));
  for (const name of names) {
    const entry = readEntry(name);
    assert.ok(typeof entry.hint === "string" && entry.hint.length > 0 && !/[`_]/.test(entry.hint), `${name} has a hint with no code word`);
    for (const [action, rule] of Object.entries(entry.actions)) {
      if (/[`]|[a-z]_[a-z]/.test(rule.does || "")) {
        assert.ok(typeof rule.hint === "string" && !/[`_]/.test(rule.hint), `${name} ${action} has a hint in everyday words`);
      }
    }
  }
});
