// Features: the form's rules of round 12 (scatter, the 3D scene, state machine, terminal): a box that names a person or a thing chooses from both lists, a renamed
// person follows into the moves and the shots, a place that exists only while its choice shows it, the help of the chosen option, a new person that starts with a
// name, the checker's words about a move said in the form's words, and the typed note of a scatter.
// Run: node --test studio/tests/round12_tool_rules.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import path from "node:path";
import {fileURLToPath} from "node:url";
import * as model from "../web/src/project_model.js";
import * as rules from "../web/src/schema_rules.js";
import {sayFormProblem} from "../web/src/form_problem.js";

const TEMPLATES_DIR = path.resolve(path.dirname(fileURLToPath(import.meta.url)),
                                   "../../renderer_web/templates");

// Give me a tool as the studio's catalogue gives it, read from the tool's own contract file.
function readEntry(name) {
  const contract = JSON.parse(readFileSync(path.join(TEMPLATES_DIR, `${name}.contract.json`), "utf8"));
  return {name: contract.template, useFor: contract.use_for, dataSchema: contract.data_schema, ids: contract.ids,
          actions: contract.actions, example: contract.example};
}

const scene3d = readEntry("scene_3d");
const scatter = readEntry("scatter");
const moveSchema = scene3d.dataSchema.properties.moves.items;
const BOTH_LISTS = ["people[].id", "objects[].id"];

const SCENE_DATA = {
  place: "park",
  people: [{id: "lena", model: "woman-d", name: "Lena", x: 2, z: 1}, {id: "omar", model: "man-a", name: "Omar", x: -8, z: 2}],
  objects: [{id: "bench", model: "bench", label: "Bench", x: 4, z: -1}],
  moves: [{who: "lena", animation: 1, do: "wave"}, {who: "omar", animation: 1, do: "walk", to: [-1, 1.5]}, {who: "bench", animation: 2, do: "idle", toward: "lena"}],
  shots: [{animation: 1, on: ["lena", "bench"]}],
};

test("a box that names a person or a thing offers the people first and then the things defect", () => {
  // Defect: a move's person was a typed text, so any word was taken and the scene refused it later. Fix: `choose_from` takes a list of id paths, and the
  // choices are the people's ids and then the things' ids, each shown by its own text.
  const choiceList = model.listChoicesFrom(scene3d.dataSchema, SCENE_DATA, BOTH_LISTS);
  assert.deepEqual(choiceList, [{id: "lena", label: "Lena"}, {id: "omar", label: "Omar"}, {id: "bench", label: "Bench"}]);
  assert.deepEqual(model.listChoicesFrom(scene3d.dataSchema, SCENE_DATA, "people[].id").map((choice) => choice.id), ["lena", "omar"], "one path still works");
  assert.deepEqual(rules.readChoicePaths({choose_from: BOTH_LISTS}), BOTH_LISTS);
  assert.deepEqual(rules.readChoicePaths({choose_from: "a[].id"}), ["a[].id"]);
  assert.deepEqual(rules.readChoicePaths({}), [], "a box with no choice");
});

test("a new move starts on the first person and a new shot keeps its list of framed ones defect", () => {
  // Defect: a new move had an empty person box. Fix: it starts with the first person or thing, a different one for each move's other boxes.
  const newMove = model.chooseNewItemIds({who: "", animation: 1, do: "idle"}, moveSchema, scene3d.dataSchema, SCENE_DATA, [], undefined);
  assert.equal(newMove.who, "lena");
  assert.equal(newMove.toward, undefined, "a box the item does not hold is not made");
  const withToward = model.chooseNewItemIds({who: "", toward: "", animation: 1, do: "idle"}, moveSchema, scene3d.dataSchema, SCENE_DATA, [], undefined);
  assert.deepEqual([withToward.who, withToward.toward], ["lena", "omar"], "two boxes of one list start on two different ones");
});

test("a renamed person follows into the moves, the faced one and the framed ones defect", () => {
  // Defect: a person renamed in the list left the moves and the shots naming a person nobody held. Fix: the rename follows into every box that chooses from the list.
  const scene = {...model.buildSceneFromTemplate(scene3d, "s1", "People"), data: SCENE_DATA, animations: [{words: "", mood: "calm", events: [{action: "show", targets: ["lena", "bench"]}]}]};
  const renamedData = {...SCENE_DATA, people: SCENE_DATA.people.map((person) => (person.id === "lena" ? {...person, id: "lina"} : person))};
  const renamed = model.changeSceneContent(scene3d, scene, renamedData);
  assert.equal(renamed.data.moves[0].who, "lina", "the person of a move follows");
  assert.equal(renamed.data.moves[2].toward, "lina", "the person to face follows");
  assert.deepEqual(renamed.data.shots[0].on, ["lina", "bench"], "the shot's framed ones follow");
  assert.deepEqual(renamed.animations[0].events[0].targets, ["lina", "bench"], "the action's targets follow");
});

test("a box that exists only while its choice shows it starts empty when shown and loses its value when hidden", () => {
  const buildEmpty = (schema) => (schema.prefixItems ? schema.prefixItems.map((place) => place.default ?? 0) : "");
  const walking = {who: "omar", animation: 1, do: "walk"};
  const shown = rules.followShownBoxes(moveSchema, walking, "do", buildEmpty);
  assert.deepEqual(shown.to, [0, 0], "a walk gets a place to go to");
  const idle = rules.followShownBoxes(moveSchema, {...walking, do: "idle", to: [-1, 1.5]}, "do", buildEmpty);
  assert.equal(Object.hasOwn(idle, "to"), false, "a move that stays in place loses its place");
  assert.equal(rules.followShownBoxes(moveSchema, {...walking, to: [3, 4]}, "do", buildEmpty).to[0], 3, "a place already given stays");
  const other = {...walking, do: "run"};
  assert.equal(rules.followShownBoxes(moveSchema, other, "who", buildEmpty), other, "another box changing leaves the record as it was");
});

test("followShownBoxes keeps every shape of record the form builds", () => {
  const buildEmpty = () => [0, 0];
  const keep = {properties: {kind: {enum: ["a", "b"]}, box: {type: "array", shown_for: {kind: ["a"]}, only_while_shown: true}, plain: {type: "string"}}};
  assert.deepEqual(rules.followShownBoxes(keep, {kind: "a"}, "kind", buildEmpty), {kind: "a", box: [0, 0]}, "an object item");
  assert.deepEqual(rules.followShownBoxes(keep, {kind: "b", box: [1, 1]}, "kind", buildEmpty), {kind: "b"}, "an object item that hides its box");
  assert.deepEqual(rules.followShownBoxes(keep, {kind: "a", box: [7, 7]}, "kind", buildEmpty), {kind: "a", box: [7, 7]}, "a held value stays");
  assert.deepEqual(rules.followShownBoxes(keep, {}, "kind", buildEmpty), {box: [0, 0]}, "a missing choice takes the first option, which shows the box");
  assert.deepEqual(rules.followShownBoxes({type: "string"}, {}, "kind", buildEmpty), {}, "a plain value with no fields");
  assert.deepEqual(rules.followShownBoxes({type: "array", items: {type: "string"}}, {}, "kind", buildEmpty), {}, "a list has no boxes of its own");
  assert.deepEqual(rules.followShownBoxes({properties: {box: {shown_for: {kind: ["a"]}}}}, {kind: "b", box: 1}, "kind", buildEmpty), {kind: "b", box: 1},
                   "a box with no only_while_shown keeps its hidden value");
  const pair = {type: "array", prefixItems: [{type: "string"}, {type: "number"}]};
  assert.deepEqual(rules.followShownBoxes(pair, ["a", 1], "0", buildEmpty), ["a", 1], "a pair is left as it is");
});

test("the help under a box follows the chosen option and falls back to its own hint", () => {
  const place = scene3d.dataSchema.properties.place;
  assert.equal(rules.readHintOf(place, "park", true), "Grass with trees behind, a park to stand and walk in");
  assert.match(rules.readHintOf(place, "beach", true), /beach/i);
  assert.equal(rules.readHintOf(place, undefined, true), place.enum_hints.street, "a missing value shows the first option's help");
  assert.equal(rules.readHintOf({enum: ["a"], hint: "Own"}, "a", true), "Own", "a box with no option help keeps its hint");
  assert.equal(rules.readHintOf({type: "string", description: "Desc"}, "x", false), "Desc", "a box with no hint shows its description");
  assert.equal(rules.readHintOf({enum: ["a", "b"], enum_hints: {a: "A"}}, undefined, false), undefined, "an empty optional choice has no help");
});

test("a new person that leaves its name out starts with the example's name defect", () => {
  // Defect: a new person had no name above the head. Fix: a name that may be left out but never empty (`minLength` 1) starts as the example's.
  const peopleSchema = scene3d.dataSchema.properties.people;
  const example = scene3d.example.data.people[0];
  const made = model.chooseNewShownText({id: "p3", model: "man-a", x: 0, z: 0}, peopleSchema, peopleSchema.items, example, SCENE_DATA.people);
  assert.equal(typeof made.name, "string");
  assert.notEqual(made.name, "");
  const named = model.chooseNewShownText({id: "p3", model: "woman-d", name: "Sam", x: 0, z: 0}, peopleSchema, peopleSchema.items, example, SCENE_DATA.people);
  assert.equal(named.name, "Sam", "a name already given stays");
  assert.deepEqual(model.chooseNewShownText({id: "q", x: 1}, {shown_text: "label"}, {properties: {label: {type: "string"}}}, {label: "L"}, []), {id: "q", x: 1},
                   "a text with no minLength stays left out");
});

test("the checker's words about a move are said in the form's words defect", () => {
  // Defect: the live view showed "animation 2: `walk` of lena has no `to`" and "no person or object has that id", words of the checker. Fix: the form says
  // which box of which move it is.
  const entry = scene3d;
  const data = {...SCENE_DATA, moves: [{who: "lena", animation: 1, do: "wave"}, {who: "ghost", animation: 2, do: "walk"}]};
  const noPerson = sayFormProblem(entry, data, {code: "EVENT_TARGET_UNKNOWN", detail: "scene_3d: animation 2: `walk` of ghost: no person or object has that id"});
  assert.equal(noPerson, "Who does it (What people do 2) names nobody the scene holds");
  const noPlace = sayFormProblem(entry, data, {code: "MOVE_UNSUITED", detail: "scene_3d: animation 2: `walk` of ghost has no `to`"});
  assert.equal(noPlace, "Place they go to (What people do 2) is needed");
  assert.equal(sayFormProblem(entry, data, {code: "MOVE_UNSUITED", detail: "scene_3d: animation 9: `walk` of ghost has no `to`"}), "", "a move the content lacks says nothing");
});

test("a scatter note is three typed places and its curve needs its data defect", () => {
  // Defect: a scatter note was one typed line of ids, and a curve could be played with no data for it. Fix: a note has an across, an up and a
  // words place; the curve is offered only once the data holds it. The trend line needs no data: it is worked out from the dots.
  const slotList = scatter.actions.note.target_slots;
  assert.deepEqual(slotList.map((slot) => slot.title), ["Across", "Up", "Words of the note"]);
  const scene = model.buildSceneFromTemplate(scatter, "s1", "Dots");
  assert.equal(scatter.actions.trend.needs_data, undefined);
  assert.equal(scene.data.trend, undefined, "a new scatter has no typed line");
  assert.equal(scatter.actions.curve.needs_data, "curve");
  assert.equal(scene.animations.length >= 1, true);
});
