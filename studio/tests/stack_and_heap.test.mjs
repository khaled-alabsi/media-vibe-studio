// The tool that shows a program's stack and heap (memory): functions, their variables and the objects they point to, changed from the picture.
// Run: node --test studio/tests/stack_and_heap.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {addBeside, addUnder, isChoiceField, isSmallLine, readFieldSchema, removeFieldItem, removeSmallLine, sayItemName} from "../web/src/field_pick.js";
import {removeStep, sayPointer, sayStep} from "../web/src/picked_step.js";
import {changeSceneContent, collectIdFields} from "../web/src/project_model.js";
import {followRules, sayRuleChange} from "../web/src/tool_rules.js";

const contract = JSON.parse(readFileSync(new URL("../../renderer_web/templates/memory.contract.json", import.meta.url), "utf8"));
const entry = {name: "memory", example: contract.example, dataSchema: contract.data_schema, actions: contract.actions, ids: contract.ids};

// Give me the tool's example as a scene of three animations, each with its actions.
function makeScene() {
  const animations = [1, 2, 3].map((number) => ({words: "", mood: "calm", events: contract.example.events.filter((event) => event.animation === number)
    .map(({action, targets = []}) => ({action, targets}))}));
  return {id: "scene-1", title: "T", template: "memory", data: structuredClone(contract.example.data), animations};
}

const addAt = (scene, field, textKey) => changeSceneContent(entry, scene, addBeside(scene.data, field, textKey, entry.dataSchema).data);
const removeAt = (scene, field) => changeSceneContent(entry, scene, removeFieldItem(scene.data, field, entry.dataSchema), {isRemoval: true});
const listSteps = (scene) => scene.animations.map(({events}) => events.map(({action, targets}) => [action, ...targets].join(" ")));

test("two functions added one after the other are two of their own, with no variable nobody asked for defect", () => {
  // Defect: each new function came with a variable "New = 3" whose hidden id was "New" too, so the second one stopped the scene and no renaming helped.
  // Fix: a list of things with ids that may be empty starts empty.
  const twice = addAt(addAt(makeScene(), "frames.0", "name"), "frames.0", "name");
  assert.deepEqual(twice.data.frames.map(({name, slots}) => [name, slots.length]), [["main", 2], ["New 2", 0], ["New", 0], ["greet", 1]]);
  const idList = [];
  JSON.stringify(twice.data, (key, value) => { if (key === "id") { idList.push(value); } return value; });
  const idSet = new Set();
  collectIdFields(twice.data, idSet);
  assert.equal(idList.length, idSet.size, "no id stands twice");
});

test("a removed function takes the return from it along, never another function's defect", () => {
  // Defect: greet() went and "Return from it" stayed, which then took main() off the stack. Fix: the contract says what a pop takes (`takes_last`).
  assert.deepEqual(listSteps(removeAt(makeScene(), "frames.1")), [["show main u1"]]);
  const deeper = addAt(makeScene(), "frames.1", "name");      // main, greet, New: the pop returns from New
  assert.deepEqual(listSteps(deeper), [["show main u1"], ["push greet"], ["push item"], ["pop"]]);
  assert.deepEqual(listSteps(removeAt(deeper, "frames.2")), [["show main u1"], ["push greet"]]);
  assert.deepEqual(listSteps(removeAt(deeper, "frames.1")), [["show main u1"], ["push item"], ["pop"]], "the return from another function stays");
});

test("a function gets a variable from its bar, and an arrow is a thing of its own that the bin takes away defect", () => {
  // Defect: a click on an arrow did nothing, and it could only be removed in a box deep in the form. Fix: the arrow is picked by the box that holds it.
  const scene = makeScene();
  assert.deepEqual(addUnder(scene.data, "frames.0", "name", entry.dataSchema).data.frames[0].slots.at(-1), {id: "item", name: "New"});
  const [field, textField] = ["frames.0.slots.1", "frames.0.slots.1.points_to"];
  assert.equal(sayPointer(entry.dataSchema, scene.data, field, textField, readFieldSchema(entry.dataSchema, textField)), "Arrow from user to User(\"Ana\")");
  assert.equal(isChoiceField(entry.dataSchema, textField), true, "its hidden id is never offered for typing");
  assert.equal(isSmallLine(entry.dataSchema, scene.data, field, textField), true);
  assert.deepEqual(removeSmallLine(scene.data, textField).frames[0].slots[1], {id: "user", name: "user"});
  const moved = {...scene, animations: [scene.animations[0], {words: "", events: [{action: "point", targets: ["user", "u1"]}]}]};
  assert.equal(sayStep(entry.dataSchema, moved, "animations.1.events.0", entry.actions), "Arrow from user to User(\"Ana\")");
  assert.equal(removeStep(moved, "animations.1.events.0", entry.actions).animations.length, 1);
  assert.equal(removeStep(moved, "animations.0.events.0", entry.actions), null, "an action that brings nothing of its own in is no thing");
});

const tableContract = JSON.parse(readFileSync(new URL("../../renderer_web/templates/hash_table.contract.json", import.meta.url), "utf8"));
const table = {name: "hash_table", example: tableContract.example, dataSchema: tableContract.data_schema, actions: tableContract.actions, ids: tableContract.ids};
const makeTable = () => ({id: "scene-1", title: "T", template: "hash_table", data: structuredClone(tableContract.example.data),
                          animations: [{words: "", events: [{action: "put", targets: ["owl", 3]}]}, {words: "", events: [{action: "get", targets: ["owl"]}]}, {words: "", events: [{action: "resize", targets: []}]}]});

test("a key pulled against the rule makes the buckets the person's own, and the picture writes that rule no more defect", () => {
  // Defect: "owl" stood in bucket 0 under "len(key) % 4", and no word said the rule had gone. Fix: the rule's words go and the note says so.
  const scene = makeTable();
  const pulled = {...scene, animations: [{words: "", events: [{action: "put", targets: ["owl", 0]}]}, ...scene.animations.slice(1)]};
  const after = followRules(table, scene, pulled);
  assert.equal(after.data.placed_by, "hand");
  assert.equal(after.data.hash_rule, undefined);
  assert.equal(after.data.resize.hash_rule, undefined);
  assert.match(sayRuleChange(scene, after), /You now pick each key's bucket yourself/);
  assert.equal(sayRuleChange(scene, scene), "");
  assert.equal(sayItemName(table.dataSchema, scene.data, "entries.0"), "cat", "the note names the key, not its place in the list");
});

test("a second new key has a name of its own, and a key an action puts in is taken away with what is done on it defect", () => {
  // Defect: two keys called "New" were drawn as one, and "owl", put in by an animation, had no bin.
  const scene = makeTable();
  const once = addBeside(scene.data, "entries.0", "0", table.dataSchema).data;
  assert.deepEqual(addBeside(once, "entries.0", "0", table.dataSchema).data.entries.map(([key]) => key), ["cat", "New 2", "New", "dog"]);
  assert.equal(sayStep(table.dataSchema, scene, "animations.0.events.0", table.actions), "owl");
  const left = followRules(table, scene, removeStep(scene, "animations.0.events.0", table.actions));
  assert.deepEqual(left.animations.flatMap(({events}) => events.map(({action}) => action)), ["resize"], "the look-up of owl went with it");
  assert.deepEqual(left.data.resize.entries.map(([key]) => key), ["cat", "dog"]);
});

test("a removed object leaves the variables that pointed to it defect", () => {
  // Defect: `user` and `who` went with the object, without a word. Fix: they stay and point to nothing.
  const {frames, objects} = removeAt(makeScene(), "objects.0").data;
  assert.deepEqual(objects, []);
  assert.deepEqual(frames.map(({slots}) => slots.map(({name, points_to: target}) => [name, target])), [[["count", undefined], ["user", undefined]], [["who", undefined]]]);
});
