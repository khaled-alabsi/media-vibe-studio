// An action that names the things of a list by their number follows when one of them is taken away.
// Run: node --test studio/tests/removed_places.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import path from "node:path";
import {fileURLToPath} from "node:url";
import {removeFieldItem} from "../web/src/field_pick.js";
import {buildSceneFromTemplate, changeSceneContent} from "../web/src/project_model.js";
import {followRules} from "../web/src/tool_rules.js";

const TEMPLATE_DIR = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../../renderer_web/templates");

function readEntry(name) {
  const contract = JSON.parse(readFileSync(path.join(TEMPLATE_DIR, `${name}.contract.json`), "utf8"));
  return {name, dataSchema: contract.data_schema, ids: contract.ids, actions: contract.actions, example: contract.example};
}

// The events of each animation after the thing at `field` is taken away, in short: "light 1", "insert 1 9".
function listEventsWithout(entry, scene, field) {
  const changed = followRules(entry, scene, changeSceneContent(entry, scene, removeFieldItem(scene.data, field, entry.dataSchema), {isRemoval: true}));      // as the page does
  return changed.animations.map((animation) => animation.events.map(({action, targets = []}) => [action, ...targets].join(" ")));
}

test("a stop taken away takes its light along, and the later stops are lit by their new number defect", () => {
  // Defect: the light of the third of three stops named stop 3 after one was taken away, so the scene was not drawn.
  // Fix: the action of the stop that went goes with it, and each number after it goes down by one.
  const entry = readEntry("agenda");
  const scene = buildSceneFromTemplate(entry, "scene-1", "Agenda");
  assert.deepEqual(listEventsWithout(entry, scene, "stops.1"), [["show", "light 1"], ["light 2"]]);
  assert.deepEqual(listEventsWithout(entry, scene, "stops.0"), [["show"], ["light 1"], ["light 2"]]);
  assert.deepEqual(listEventsWithout(entry, scene, "stops.2"), [["show", "light 1"], ["light 2"]]);
});

test("an action on two cells goes with one of them, and an action on several keeps the others", () => {
  const array = readEntry("data_structure");
  const swapping = {id: "scene-1", template: "data_structure", data: {kind: "array", values: [4, 7, 2, 9]},
                    animations: [[{action: "swap", targets: [1, 3]}], [{action: "swap", targets: [0, 2]}], [{action: "swap", targets: [1, 3]}]].map((events) => ({words: "said", events}))};
  assert.deepEqual(listEventsWithout(array, swapping, "values.1"), [[], ["swap 0 1"], []], "the 7 stood at place 3 by then, so the third swap was about it too");
  const atom = readEntry("atom");
  const shining = {id: "scene-1", template: "atom", data: {...atom.example.data, shells: [2, 8, 1]}, animations: [{words: "said", events: [{action: "highlight", targets: [1, 3]}]}]};
  assert.deepEqual(listEventsWithout(atom, shining, "shells.2"), [["highlight 1"]]);
});

test("a piece or a stop taken away takes the walks that name it along defect", () => {
  // Defect: "27B walks to Check" was left with the piece alone once Check went, and the page stopped. Fix: the walk needs both.
  const entry = readEntry("board_path");
  const scene = buildSceneFromTemplate(entry, "scene-1", "Path");
  assert.deepEqual(listEventsWithout(entry, scene, "stops.1"), [["show"]]);
  assert.deepEqual(listEventsWithout(entry, scene, "pieces.1"), [["show"], ["move big check"]]);
});
