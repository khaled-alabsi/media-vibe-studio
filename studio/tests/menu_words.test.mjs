// Every menu of every tool says a word a person uses: no action and no choice shows its code word, and no two of one menu read the same.
// Run: node --test studio/tests/menu_words.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync, readdirSync} from "node:fs";
import path from "node:path";
import {fileURLToPath} from "node:url";
import {sayAction, sayChoice, sayPart} from "../web/src/menu_words.js";

const TEMPLATE_DIR = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../../renderer_web/templates");
const contractList = readdirSync(TEMPLATE_DIR).filter((name) => name.endsWith(".contract.json")).map((name) => JSON.parse(readFileSync(path.join(TEMPLATE_DIR, name), "utf8")));
const MOST_CHARS = 40;                 // what a menu of the form shows whole at 390 px

// Give me every box with fixed choices, at any depth, with its place.
function listChoiceBoxes(node, place) {
  if (Array.isArray(node)) {
    return node.flatMap((item) => listChoiceBoxes(item, place));
  }
  if (node === null || typeof node !== "object") {
    return [];
  }
  return [...(Array.isArray(node.enum) ? [{schema: node, place}] : []), ...Object.entries(node).flatMap(([key, child]) => listChoiceBoxes(child, `${place}.${key}`))];
}

test("every action has words of its own in its tool's menu defect", () => {
  // Defect: the menus showed the contracts' code words ("show", "stake", "cross out", "frontier"), which say nothing to a first-time person.
  // Fix: each action has a phrase that starts with a capital letter, from its contract or from menu_words.js.
  for (const {template, actions} of contractList) {
    const wordList = Object.entries(actions).map(([name, action]) => sayAction(template, name, action));
    assert.ok(wordList.every((words) => /^[A-Z]/.test(words) && !/_/.test(words) && words.length <= MOST_CHARS), `${template}: ${wordList.join(" | ")}`);
    assert.equal(new Set(wordList).size, wordList.length, `${template}: two actions read the same: ${wordList.join(" | ")}`);
  }
});

test("a button for a fixed part of a tool says what the part is defect", () => {
  // Defect: the hologram's buttons read "rocket_launch" and the plane's "faint_grid". Fix: each fixed part and place has words, no two of one action the same.
  const listPlaceNames = (action) => [action.target_slots || []].flat(2).map((slot) => slot?.names).filter(Array.isArray);
  for (const {template, actions} of contractList) {
    for (const [actionName, action] of Object.entries(actions)) {
      for (const nameList of [action.fixed_targets || [], ...listPlaceNames(action)]) {
        const wordList = nameList.map(sayPart);
        assert.ok(wordList.every((words) => /^([A-Z]|[xyz]{2}$)/.test(words) && !/_/.test(words)), `${template} ${actionName}: ${wordList.join(" | ")}`);
        assert.equal(new Set(wordList).size, wordList.length, `${template} ${actionName}: ${wordList.join(" | ")}`);
      }
    }
  }
});

test("no choice of a menu shows its code word, and no two of one box read the same defect", () => {
  // Defect: "game_map", "input", "nod-yes" and "two-shot" stood in the menus. Fix: a word with no title of its own is written as a person writes it.
  for (const {schema, place} of contractList.flatMap(({template, data_schema: data, actions}) => [...listChoiceBoxes(data, template), ...listChoiceBoxes(actions, template)])) {
    const wordList = schema.enum.map((choice) => sayChoice(schema, choice));
    assert.ok(wordList.every((words) => words !== "" && !/_/.test(words) && !/^[a-z]/.test(words)), `${place}: ${wordList.join(" | ")}`);
    assert.equal(new Set(wordList).size, wordList.length, `${place}: ${wordList.join(" | ")}`);
  }
});

test("a contract's own words win, and a number stays a number", () => {
  assert.equal(sayAction("tree", "show", {menu_title: "Grow the tree"}), "Grow the tree");
  assert.equal(sayAction("tool of tomorrow", "pull_up", {}), "Pull up");
  assert.equal(sayChoice({enum: ["ram"], enum_titles: {ram: "The memory"}}, "ram"), "The memory");
  assert.equal(sayChoice({enum: [2]}, 2), "2");
});
