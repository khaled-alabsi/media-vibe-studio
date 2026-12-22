// A thing picked on the picture whose value is one of a list (a host, who says a bubble): the bar offers the list, and what it does stays with the new choice.
// Run: node --test studio/tests/picked_choice.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import path from "node:path";
import {fileURLToPath} from "node:url";
import {findItemChoice, findListLimits, isChoiceField, sayPickedName} from "../web/src/field_pick.js";
import {changeSceneContent, sayLostActions} from "../web/src/project_model.js";

const TEMPLATE_DIR = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../../renderer_web/templates");

function readEntry(name) {
  const contract = JSON.parse(readFileSync(path.join(TEMPLATE_DIR, `${name}.contract.json`), "utf8"));
  return {name, dataSchema: contract.data_schema, ids: contract.ids, actions: contract.actions, example: contract.example};
}

test("a picked host is changed by a list of the hosts not in the scene, never by typing defect", () => {
  // Defect: the box under a picked host took any name, and "Sara" stopped the scene. Fix: its value is one of a list, so the bar offers that list.
  const {dataSchema, example} = readEntry("hosts");
  const choice = findItemChoice(dataSchema, example.data, "cast.0");
  assert.equal(choice.path, "cast.0");
  assert.equal(choice.value, "ada");
  assert.deepEqual(choice.optionList.map((option) => option.label), ["Ada", "Bit", "Byte", "Vex", "Nova", "Pixel"], "Milo stands there already");
  assert.equal(isChoiceField(dataSchema, "cast.0"), true);
  assert.equal(sayPickedName(dataSchema, {data: example.data, animations: []}, "cast.0", "cast.0"), "Ada");
  assert.equal(findListLimits(dataSchema, example.data, "cast.0").isAcross, true, "hosts stand side by side");
});

test("a picked bubble offers who says it defect", () => {
  // Defect: a bubble's speaker was changed only in the form. Fix: the bar lists the people by the names the picture shows.
  const {dataSchema, example} = readEntry("dialogue");
  assert.deepEqual(findItemChoice(dataSchema, example.data, "lines.0"),
                   {path: "lines.0.by", title: "Who says it", value: "mia", optionList: [{value: "mia", label: "Mia"}, {value: "sam", label: "Sam"}]});
  assert.equal(findItemChoice(dataSchema, example.data, "characters.0"), null);
  assert.equal(isChoiceField(dataSchema, "lines.0.text"), false, "its words are typed");
  assert.notEqual(findListLimits(dataSchema, example.data, "characters.0").orderUnseen, "", "the order of the people is not seen, so no move is offered");
});

test("the note after a host is removed says who raises the picture now defect", () => {
  // Defect: a removed host's picture went to the other host without a word. Fix: the note names the box and its new host.
  const entry = readEntry("hosts");
  const {data} = entry.example;
  const talk = {id: "scene-1", template: "hosts", data, animations: [{words: "", events: [{action: "show"}]}, {words: "", events: [{action: "hologram", targets: ["earth"], from: "ada"}]}]};
  const alone = changeSceneContent(entry, talk, {...data, cast: ["milo"]});
  assert.equal(alone.animations[1].events[0].from, "milo");
  assert.equal(sayLostActions({scenes: [talk]}, {scenes: [alone]}, [entry]), "\"Raised by\" is now Milo in animation 2");
});

test("another host in one's place keeps what that one did defect", () => {
  // Defect: a host changed to another one lost its steps, its shots and its picture. Fix: every box and action that named the old host names the new one.
  const entry = readEntry("hosts");
  const {data, events} = entry.example;
  const animations = [1, 2, 3].map((number) => ({words: "", events: events.filter((event) => event.animation === number).map(({animation: _, ...event}) => event)}));
  const changed = changeSceneContent(entry, {id: "scene-1", template: "hosts", data, animations}, {...data, cast: ["bit", "milo"]});
  const rename = (name) => (name === "ada" ? "bit" : name);
  assert.deepEqual(changed.data.steps, data.steps.map((step) => ({...step, who: rename(step.who), ...(step.look ? {look: rename(step.look)} : {})})));
  assert.deepEqual(changed.data.shots.map((shot) => shot.on), [undefined, "bit", undefined]);
  assert.equal(changed.animations[1].events[0].from, "bit");
});
