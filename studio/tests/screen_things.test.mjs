// The things of an app's screen: what becomes of the press on a button that is no button any more, and where a new thing comes in.
// Run: node --test studio/tests/screen_things.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {listPickedChoices, sayPickedName} from "../web/src/field_pick.js";
import {changeSceneContent, sayLostActions} from "../web/src/project_model.js";

const contract = JSON.parse(readFileSync(new URL("../../renderer_web/templates/app_screen.contract.json", import.meta.url), "utf8"));
const entry = {name: "app_screen", example: contract.example, dataSchema: contract.data_schema, actions: contract.actions, ids: contract.ids};

function buildExample() {
  const animations = [1, 2, 3].map((number) => ({words: "Something is said", mood: "calm",
    events: contract.example.events.filter(({animation}) => animation === number).map(({action, targets}) => ({action, targets}))}));
  return {id: "one", template: "app_screen", data: structuredClone(contract.example.data), animations};
}

const changeElement = (scene, id, change) => ({...scene.data, elements: scene.data.elements.map((element) => (element.id === id ? {...element, ...change} : element))});
const listEvents = (scene) => scene.animations.map(({events}) => events.map(({action, targets}) => `${action} ${targets.join(" ")}`));

test("a button that becomes a text takes its press along, and the note says so defect", () => {
  // Defect: the press stayed with no target ("go (missing)"), so the video pressed a text. Fix: the action goes, as it does with a deleted button.
  const scene = buildExample();
  const changed = changeSceneContent(entry, scene, changeElement(scene, "go", {kind: "text"}));
  assert.deepEqual(listEvents(changed), [["show h email go"], ["type email"], ["show ok"]]);
  assert.match(sayLostActions({scenes: [scene]}, {scenes: [changed]}, [entry]), /Also gone: .* in animation 3/);
});

test("a box that becomes a notice is not typed into any more", () => {
  const scene = buildExample();
  assert.deepEqual(listEvents(changeSceneContent(entry, scene, changeElement(scene, "email", {kind: "notice"}))), [["show h email go"], [], ["click go", "show ok"]]);
});

test("a change that leaves the button a button keeps its press", () => {
  const scene = buildExample();
  assert.deepEqual(listEvents(changeSceneContent(entry, scene, changeElement(scene, "go", {text: "Log in"}))), listEvents(scene));
});

test("a new thing comes in with the one it stands beside defect", () => {
  // Defect: a second button beside "Sign in" came in with the notice of the last animation. Fix: it comes in where its neighbour does.
  const scene = buildExample();
  const place = scene.data.elements.findIndex(({id}) => id === "go") + 1;
  const elements = [...scene.data.elements.slice(0, place), {id: "new", kind: "button", text: "New"}, ...scene.data.elements.slice(place)];
  assert.deepEqual(listEvents(changeSceneContent(entry, scene, {...scene.data, elements})), [["show h email go new"], ["type email"], ["click go", "show ok"]]);
});

const cabinet = JSON.parse(readFileSync(new URL("../../renderer_web/templates/game_cabinet.contract.json", import.meta.url), "utf8"));
const listTitles = (schema, data, path) => listPickedChoices(schema, data, path).map(({title}) => title);

test("the bar offers what a picked thing is, and a colour only to a button and a message", () => {
  const {data} = buildExample();
  assert.deepEqual(listTitles(contract.data_schema, data, "elements.0"), ["What it is"]);
  assert.deepEqual(listTitles(contract.data_schema, data, "elements.2"), ["What it is", "Colour"]);
});

test("a thing of no list has its colour in the bar too defect", () => {
  // Defect: the cabinet and its phone could be changed in the form only. Fix: a choice that stands alone, and the boxes a single thing names, are offered.
  const [colour] = listPickedChoices(cabinet.data_schema, cabinet.example.data, "colour");
  assert.equal(colour.path, "colour");
  assert.equal(colour.value, "coral");
  assert.ok(colour.optionList.some(({value, label}) => value === "mint" && label === "Mint green"));
  assert.deepEqual(listPickedChoices(cabinet.data_schema, cabinet.example.data, "phone").map(({path}) => path), ["phone.colour"]);
});

test("a recording inside one thing is called by that thing defect", () => {
  // Defect: the phone and the cabinet's screen were both "The recording" in the bar. Fix: the thing's own title names it.
  const scene = {data: cabinet.example.data, animations: []};
  assert.equal(sayPickedName(cabinet.data_schema, scene, "phone", "phone.src"), "Recording on the phone");
  assert.equal(sayPickedName(cabinet.data_schema, scene, "desktop", "desktop.src"), "Recording on the cabinet's screen");
});

test("a chip keeps its colour when it moves", () => {
  const cabinetEntry = {name: "game_cabinet", example: cabinet.example, dataSchema: cabinet.data_schema, actions: cabinet.actions, ids: cabinet.ids};
  const scene = {id: "two", template: "game_cabinet", data: structuredClone(cabinet.example.data), animations: [{words: "", mood: "calm", events: [{action: "show"}]}]};
  const [build, rounds, tests] = scene.data.chips;
  const changed = changeSceneContent(cabinetEntry, scene, {...scene.data, chips: [rounds, build, tests]});
  assert.deepEqual(changed.data.chips.map(({id, tone}) => `${id} ${tone}`), ["rounds mint", "build sky", "tests good"]);
});

test("a new thing at the end comes in with the last one", () => {
  const scene = buildExample();
  const elements = [...scene.data.elements, {id: "new", kind: "text", text: "New"}];
  assert.deepEqual(listEvents(changeSceneContent(entry, scene, {...scene.data, elements})), [["show h email go"], ["type email"], ["click go", "show ok new"]]);
});
