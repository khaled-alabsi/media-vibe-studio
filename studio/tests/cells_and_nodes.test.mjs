// The cells of an array, a stack or a queue (data_structure) and the nodes of a linked list, changed from the picture: what the bar offers for a
// picked one at the moment on the screen, and what follows it when it moves.
// Run: node --test studio/tests/cells_and_nodes.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {findListLimits, listPickedChoices, moveFieldItem, readNumberOrWord, removeFieldItem, sayDrop, sayPickedName, sayTyped, writePickedChoice} from "../web/src/field_pick.js";
import {removeStep, sayStep} from "../web/src/picked_step.js";
import {findPlaceAtMoment, playList} from "../web/src/played_list.js";
import {changeSceneContent, completeEvent, findNextAction} from "../web/src/project_model.js";
import {followRules} from "../web/src/tool_rules.js";
import {listThingActions, toggleThingAction} from "../web/src/thing_actions.js";

function readEntry(name) {
  const contract = JSON.parse(readFileSync(new URL(`../../renderer_web/templates/${name}.contract.json`, import.meta.url), "utf8"));
  return {name, example: contract.example, dataSchema: contract.data_schema, actions: contract.actions, ids: contract.ids};
}

const structure = readEntry("data_structure");
const list = readEntry("linked_list");
const makeScene = (entry, data, ...stepLists) => ({id: "scene-1", title: "T", template: entry.name, data,
                                                   animations: stepLists.map((steps) => ({words: "said", events: steps.map(([action, ...targets]) => ({action, targets}))}))});
const listSteps = (scene) => scene.animations.map(({events}) => events.map(({action, targets = []}) => [action, ...targets].join(" ")));
const change = (entry, scene, data) => followRules(entry, scene, changeSceneContent(entry, scene, data));
const say = (entry, scene, place, field) => listThingActions(entry, scene, place, field).map(({label, isOn}) => `${label}${isOn ? " (on)" : ""}`);

test("a list is played step by step, and a thing is known by its place at that moment", () => {
  const steps = [{action: "insert", targets: [1, "new"]}, {action: "swap", targets: [0, 2]}, {action: "remove", targets: [1]}];
  assert.deepEqual(playList(["a", "b", "c"], steps), ["b", "a", "c"]);
  assert.deepEqual([0, 1, 2].map((place) => findPlaceAtMoment(3, place, steps)), [1, 0, 2]);
  assert.equal(findPlaceAtMoment(3, 2, [{action: "pop"}]), -1, "it left the stack");
  assert.equal(findPlaceAtMoment(3, 1, [{action: "set", targets: [1, "x"]}]), 1, "a cell with a new value is still that cell");
});

test("the bar offers what the tool can do with the picked cell or node defect", () => {
  // Defect: swap, compare, push, pop, insert, remove and point stood only in the form, where they named cell 0 twice.
  // Fix: the contract's `on_picked` says what each does with the picked one, and the bar offers it with the other cell named.
  const array = makeScene(structure, {kind: "array", values: [5, 8, 12]}, [["show"]], []);
  assert.deepEqual(say(structure, array, 1, "values.0").slice(-4), ["Compare it with 8", "Swap it with 8", "Change its value", "Point “here” at it"]);
  assert.equal(say(structure, array, 1, "values.2").includes("Swap it with 8"), true, "the last cell with the one before it");
  const swapped = toggleThingAction(structure, array, 1, "values.0", "swap");
  assert.deepEqual(listSteps(swapped), [["show"], ["swap 0 1"]]);
  assert.equal(say(structure, swapped, 1, "values.1").includes("Swap it with 5 (on)"), true, "the other one says so too");
  assert.deepEqual(listSteps(toggleThingAction(structure, swapped, 1, "values.1", "swap")), [["show"], []]);
  const stack = makeScene(structure, {kind: "stack", values: [5, 8]}, [["show"]], []);
  assert.deepEqual(say(structure, stack, 1, "values.0").filter((words) => /top|off/.test(words)), [], "only the top cell leaves");
  assert.deepEqual(say(structure, stack, 1, "values.1").slice(-2), ["Put a new cell on top", "Take it off the stack"]);
  const popped = toggleThingAction(structure, stack, 1, "values.1", "pop");
  assert.deepEqual(listSteps(popped), [["show"], ["pop"]]);
  assert.equal(say(structure, popped, 1, "values.1").includes("Take it off the stack (on)"), true);
  assert.deepEqual(listSteps(toggleThingAction(structure, popped, 1, "values.1", "pop")), [["show"], []]);
});

test("a node's action names its place at that moment defect", () => {
  // Defect: after an insert before it, "Light it" for 12 lit the node beside it. Fix: the place is read from the list as it stands then.
  const scene = makeScene(list, {values: [3, 7, 12]}, [["show"], ["point", "head", 0]], [["insert", 1, 9]], []);
  assert.deepEqual(say(list, scene, 2, "values.2"), ["Light it up", "Mark it as done", "Point “current” at it", "Put a new node after it", "Take it out of the list"]);
  assert.deepEqual(listSteps(toggleThingAction(list, scene, 2, "values.2", "highlight"))[2], ["highlight 3"]);
  assert.deepEqual(listSteps(toggleThingAction(list, scene, 2, "values.2", "insert"))[2], ["insert 4 new"]);
  assert.deepEqual(listSteps(toggleThingAction(list, scene, 2, "values.2", "point"))[2], ["point current 3"]);
  const removed = toggleThingAction(list, scene, 2, "values.0", "remove");
  assert.deepEqual(listSteps(removed)[2], ["remove 0"]);
  assert.equal(say(list, removed, 2, "values.0").includes("Take it out of the list (on)"), true);
  assert.deepEqual(listSteps(toggleThingAction(list, removed, 2, "values.0", "remove"))[2], []);
});

test("a cell keeps its colour and its light when it moves or another one goes defect", () => {
  // Defect: the second cell's colour and light stayed at the second place when the cells changed places or one went. Fix: both follow the cell.
  const scene = makeScene(structure, {kind: "array", values: [5, 8, 12], cell_colours: ["", "success"]}, [["show"], ["highlight", 1]], [["swap", 1, 2]]);
  const moved = change(structure, scene, moveFieldItem(scene.data, "values.1", "values.0", structure.dataSchema));
  assert.deepEqual([moved.data.values, moved.data.cell_colours, listSteps(moved)], [[8, 5, 12], ["success"], [["show", "highlight 0"], ["swap 0 2"]]]);
  const without = change(structure, scene, removeFieldItem(scene.data, "values.0", structure.dataSchema));
  assert.deepEqual([without.data.values, without.data.cell_colours, listSteps(without)], [[8, 12], ["success"], [["show", "highlight 0"], ["swap 0 1"]]]);
  const gone = change(structure, scene, removeFieldItem(scene.data, "values.1", structure.dataSchema));
  assert.deepEqual([gone.data.values, gone.data.cell_colours, listSteps(gone)], [[5, 12], undefined, [["show"], []]]);
  const longer = change(structure, scene, {...scene.data, values: [5, "", 8, 12]});
  assert.deepEqual([longer.data.cell_colours, listSteps(longer)], [["", "", "success"], [["show", "highlight 2"], ["swap 2 3"]]]);
});

test("a cell or a node that holds a number is called by that number defect", () => {
  // Defect: the node 12 was called "Values in the nodes, number 3" by the bar and the notes. Fix: a number in a list that takes words too is its own name.
  const scene = makeScene(list, {values: [3, 7, 12, "end"]}, [["show"]]);
  const nameOf = (field) => sayPickedName(list.dataSchema, scene, field, field, list.actions);
  assert.deepEqual(["values.2", "values.3"].map(nameOf), ["12", "end"]);
  assert.equal(sayDrop(list.dataSchema, scene.data, {...scene.data, values: [12, 3, 7, "end"]}, "values.2"), "Moved 12");
  assert.equal(sayTyped(list.dataSchema, {field: "values.2", textField: "values.2"}, "12", true), "12 changed");
  const atom = readEntry("atom");      // the electrons of a ring are a count, no name
  const rings = Object.entries(atom.example.data).find(([, value]) => Array.isArray(value) && value.every(Number.isInteger));
  assert.match(sayPickedName(atom.dataSchema, makeScene(atom, atom.example.data, [["show"]]), `${rings[0]}.0`, `${rings[0]}.0`, atom.actions), /, number 1$/);
});

test("a word typed over a number cell is taken under the phone's picture defect", () => {
  // Defect: "Frankfurt" typed under the phone's picture for a cell that held 5 stayed in the box, and the picture kept 5. Fix: a box that takes a
  // number or a word reads both, as the form's box does, also for the value an action brings in.
  const scene = makeScene(structure, {kind: "array", values: [5, 8]}, [["show"]], [["set", 1, 9]]);
  const read = (path, text) => readNumberOrWord(structure.dataSchema, scene, path, structure.actions, text);
  assert.deepEqual(["Frankfurt", "12", "2.5", "12.", "35%"].map((text) => read("values.0", text)), ["Frankfurt", 12, 2.5, "12.", "35%"]);
  assert.equal(read("animations.1.events.0.targets.1", "ten"), "ten");
  assert.equal(read("animations.1.events.0.targets.0", "ten"), undefined, "a cell's place is chosen, no value");
  const gauge = readEntry("gauge");
  assert.equal(readNumberOrWord(gauge.dataSchema, makeScene(gauge, gauge.example.data, [["show"]]), "min", gauge.actions, "ten"), undefined, "a box of numbers alone");
});

test("a stack that loses all its cells has nothing left to pop", () => {
  const scene = makeScene(structure, {kind: "stack", values: [5]}, [["show"]], [["pop"]]);
  assert.deepEqual(listSteps(change(structure, scene, {...scene.data, values: []})), [["show"], []]);
});

test("one cell is coloured from the bar defect", () => {
  // Defect: a cell's colour stood in a list of colours of its own, deep in the form. Fix: `colours_in` offers it for the picked cell.
  const data = {kind: "array", values: [5, 8, 12]};
  const [choice] = listPickedChoices(structure.dataSchema, data, "values.2");
  assert.deepEqual([choice.path, choice.value, choice.isColour], ["cell_colours.2", "", true]);
  const coloured = writePickedChoice(data, choice, "danger");
  assert.deepEqual(coloured.cell_colours, ["", "", "danger"]);
  assert.equal(writePickedChoice(coloured, choice, "").cell_colours, undefined, "no colour left: no list");
});

test("the bar's move buttons say the way the picture shows defect", () => {
  // Defect: "Move earlier" moved a stack's cell down. Fix: `runs_across` says how each kind runs.
  const limitsOf = (kind, frame) => { const {isAcross, isUpwards} = findListLimits(structure.dataSchema, {kind, values: [1, 2]}, "values.0", frame); return {isAcross, isUpwards}; };
  assert.deepEqual(limitsOf("stack", [1920, 1080]), {isAcross: false, isUpwards: true});
  assert.deepEqual(limitsOf("array", [1920, 1080]), {isAcross: true, isUpwards: false});
  assert.deepEqual(limitsOf("array", [1080, 1920]), {isAcross: false, isUpwards: false});
});

test("a new action is not the list's Show again, and names two different cells defect", () => {
  // Defect: "+ Action" added a second "Show", and a swap of cell 0 with itself. Fix: a step on nothing that is played already is passed over.
  const data = {kind: "array", values: [5, 8]};
  assert.equal(findNextAction(structure, data, []).action, "show");
  assert.equal(findNextAction(structure, data, makeScene(structure, data, [["show"]]).animations).action, "highlight");
  assert.deepEqual(completeEvent(structure, data, {action: "swap", targets: []}).targets, [0, 1]);
});

test("a node or a cell an action brought in is a thing of its own with a bin defect", () => {
  // Defect: the inserted node and the arrow "head" could not be picked or removed. Fix: `picked_as` names them.
  const scene = makeScene(list, {values: [3, 7]}, [["show"], ["point", "head", 0]], [["insert", 1, 9]]);
  assert.equal(sayStep(list.dataSchema, scene, "animations.1.events.0", list.actions), "9");
  assert.equal(sayStep(list.dataSchema, scene, "animations.0.events.1", list.actions), "Arrow “head”");
  assert.deepEqual(listSteps(removeStep(scene, "animations.1.events.0", list.actions)), [["show", "point head 0"], []]);
  const stack = makeScene(structure, {kind: "stack", values: [5]}, [["show"]], [["push", 8]]);
  assert.equal(sayStep(structure.dataSchema, stack, "animations.1.events.0", structure.actions), "8");
});
