// A thing picked on the picture whose value is one of a list (a host, who says a bubble): the bar offers the list, and what it does stays with the new choice.
// Run: node --test studio/tests/picked_choice.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import path from "node:path";
import {fileURLToPath} from "node:url";
import {findListLimits, listPickedChoices, isChoiceField, sayPickedName} from "../web/src/field_pick.js";
import {changeSceneContent, listActionTargetIds, sayLostActions} from "../web/src/project_model.js";
import {findSpeakerOfThing, listSpeakers, listThingSteps, writeThingStep} from "../web/src/thing_steps.js";

const TEMPLATE_DIR = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../../renderer_web/templates");

function readEntry(name) {
  const contract = JSON.parse(readFileSync(path.join(TEMPLATE_DIR, `${name}.contract.json`), "utf8"));
  return {name, dataSchema: contract.data_schema, ids: contract.ids, actions: contract.actions, example: contract.example};
}

test("a picked host is changed by a list of the hosts not in the scene, never by typing defect", () => {
  // Defect: the box under a picked host took any name, and "Sara" stopped the scene. Fix: its value is one of a list, so the bar offers that list.
  const {dataSchema, example} = readEntry("hosts");
  const [choice] = listPickedChoices(dataSchema, example.data, "cast.0");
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
  assert.deepEqual(listPickedChoices(dataSchema, example.data, "lines.0"),
                   [{path: "lines.0.by", title: "Who says it", value: "mia", optionList: [{value: "mia", label: "Mia"}, {value: "sam", label: "Sam"}]}]);
  assert.deepEqual(listPickedChoices(dataSchema, example.data, "characters.0"), []);
  assert.equal(isChoiceField(dataSchema, "lines.0.text"), false, "its words are typed");
  assert.notEqual(findListLimits(dataSchema, example.data, "characters.0").orderUnseen, "", "the order of the people is not seen, so no move is offered");
});

test("a picked colour offers the colours of its box, and names carry no stars defect", () => {
  // Defect: a half's colour was changed only in a folded form box, and a word made large stood with its stars in the bar and the notes.
  // Fix: the bar lists the colours of a box that holds one, and a name is said without the stars.
  const schema = {type: "object", properties: {left_colour: {type: "string", title: "Colour of the left half", colour: {primary: "Main colour", green: "Green"}},
                                               phrases: {type: "array", title: "Phrases", shown_text: "text",
                                                         items: {type: "object", properties: {id: {type: "string"}, text: {type: "string", title: "Words"}}}}}};
  const data = {left_colour: "green", phrases: [{id: "a", text: "Copied to **three** places"}]};
  const [choice] = listPickedChoices(schema, data, "left_colour");
  assert.equal(choice?.value, "green");
  assert.equal(choice.isNamed, true);
  assert.equal(isChoiceField(schema, "left_colour"), true);
  assert.equal(sayPickedName(schema, {data, animations: []}, "phrases.0", "phrases.0.text").includes("*"), false);
});

test("a host speaks an animation, and makes a face or a move in it, from the bar defect", () => {
  // Defect: who speaks was Narrator, Woman or Man, never a host, and the bar said nothing of what a host does. Fix: the hosts are speakers, and the bar writes the host's step.
  const entry = readEntry("hosts");
  const {data} = entry.example;
  const talk = {id: "scene-1", template: "hosts", data, animations: [{words: "", events: []}, {words: "", speaker: "ada", events: []}, {words: "", events: []}]};
  assert.deepEqual(listSpeakers(entry, data), [{value: "ada", label: "Ada"}, {value: "milo", label: "Milo"}]);
  assert.equal(findSpeakerOfThing(entry, data, "cast.0"), "ada");
  assert.equal(findSpeakerOfThing(readEntry("dialogue"), readEntry("dialogue").example.data, "characters.0"), "");
  const stepBoxes = listThingSteps(entry, talk, 1, "cast.0");
  assert.deepEqual(stepBoxes.map(({key, value}) => [key, value]), [["feeling", ""], ["move", ""]]);
  const smiling = writeThingStep(entry, talk, 1, "cast.0", "feeling", "happy");
  assert.deepEqual(smiling.data.steps.filter((step) => step.animation === 2 && step.who === "ada"), [{animation: 2, who: "ada", look: "camera", feeling: "happy"}], "the step she has there takes it");
  const waving = writeThingStep(entry, talk, 2, "cast.0", "move", "wave");
  assert.deepEqual(waving.data.steps.at(-1), {animation: 3, who: "ada", move: "wave"});
  assert.deepEqual(writeThingStep(entry, waving, 2, "cast.0", "move", "").data.steps, data.steps, "taken away again, no empty step is left");
  assert.equal(changeSceneContent(entry, talk, {...data, cast: ["bit", "milo"]}).animations[1].speaker, "bit", "another host in her place says her lines");
  assert.equal(changeSceneContent(entry, talk, {...data, cast: ["milo"]}).animations[1].speaker, undefined, "without her the narrator speaks");
});

test("a picture of one's own opens over a host's hand defect", () => {
  // Defect: the glowing picture showed rockets and planets only. Fix: pictures added to the scene stand in the same list of shows.
  const entry = readEntry("hosts");
  const {data} = entry.example;
  const talk = {id: "scene-1", template: "hosts", data, animations: [{words: "", events: [{action: "show"}]}]};
  const added = changeSceneContent(entry, talk, {...data, pictures: [{id: "loaf", src: "sample:example-photo.jpg"}]});
  const shown = added.animations.flatMap((animation) => animation.events).find((event) => event.action === "hologram");
  assert.deepEqual({targets: shown?.targets, from: shown?.from}, {targets: ["loaf"], from: "ada"}, "a new picture is shown at once");
  assert.ok(listActionTargetIds(entry, "hologram", added.data).includes("loaf"));
  assert.ok(listActionTargetIds(entry, "hologram", added.data).includes("earth"));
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
