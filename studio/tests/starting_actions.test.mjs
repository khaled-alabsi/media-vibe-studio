// A newly chosen tool starts with its content and the actions that show it, never with the example's effects: an effect
// written for the example's content states something false about a person's own (a flipped bit, a lit third shell, a
// look-up of a key that is gone).
// Run: node --test studio/tests/starting_actions.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";

import * as model from "../web/src/project_model.js";

const STARTS = {bits: ["show"], atom: ["show"], hash_table: ["put"],function_plot: ["draw"], scatter: ["show", "trend"], data_structure: ["show"],
                duel_rows: ["show", "reveal"], hardware_stack: ["show", "fill"], film_reel: ["roll", "caption"]};

function loadEntry(name) {
  const contract = JSON.parse(readFileSync(new URL(`../../renderer_web/templates/${name}.contract.json`, import.meta.url), "utf8"));
  return {name, dataSchema: contract.data_schema, actions: contract.actions, example: contract.example};
}

const actionsOf = (scene) => [...new Set(scene.animations.flatMap((animation) => animation.events.map((event) => event.action)))];

test("a new scene holds only the actions that show its content defect", () => {
  for (const [name, expected] of Object.entries(STARTS)) {
    const scene = model.buildSceneFromTemplate(loadEntry(name), "scene-1", name, [1920, 1080]);
    assert.deepEqual(actionsOf(scene), expected, name);
    assert.ok(scene.animations.length >= 1, name);
    assert.ok(scene.animations.every((animation) => animation.events.length > 0), `${name} has an animation that does nothing`);
  }
});

test("changing to such a tool brings no effect either", () => {
  const card = {name: "card", ids: {}, actions: {show: {}}, dataSchema: {type: "object", properties: {}},
                example: {data: {}, events: [{animation: 1, action: "show"}]}};
  const scene = model.buildSceneFromTemplate(card, "scene-1", "Card", [1920, 1080]);
  const changed = model.changeSceneTemplate(scene, loadEntry("atom"), [1920, 1080]);
  assert.deepEqual(actionsOf(changed), ["show"]);
});

test("a tool that names no starting actions keeps its whole example", () => {
  const entry = loadEntry("terminal");
  const scene = model.buildSceneFromTemplate(entry, "scene-1", "T", [1920, 1080]);
  assert.equal(scene.animations.flatMap((animation) => animation.events).length, entry.example.events.length);
});
