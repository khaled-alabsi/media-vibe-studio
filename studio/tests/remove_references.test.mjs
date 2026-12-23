// Removing a thing on the picture takes what points at it along, so the drawing never names a thing that is gone, and what is left still draws.
// Run: node --test studio/tests/remove_references.test.mjs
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

const makeExampleScene = (entry) => buildSceneFromTemplate({...entry, example: {...entry.example, starts_with: undefined}}, "scene-1", "Example");

// Give me the scene after the bin is pressed on the thing at `field`, as the page saves it.
const takeAway = (entry, scene, field) => followRules(entry, scene, changeSceneContent(entry, scene, removeFieldItem(scene.data, field, entry.dataSchema), {isRemoval: true}));

// Give me the content after the bin is pressed on the thing at `field` of a scene that holds `data` and does nothing with it.
const leaveContent = (name, data, field) => takeAway(readEntry(name), {id: "scene-1", template: name, data, animations: [{words: "said", events: []}]}, field).data;

const listSteps = (scene) => scene.animations.map((animation) => animation.events.map((event) => [event.action, ...(event.targets || [])].join(" ")));

test("a removed box takes its arrows with it defect", () => {
  // Defect: the box went and its edges stayed, so the page refused the whole drawing.
  const data = {nodes: [{id: "a"}, {id: "b"}, {id: "c"}], edges: [{from: "a", to: "b"}, {from: "a", to: "c"}]};
  assert.deepEqual(leaveContent("flowchart", data, "nodes.1").edges, [{from: "a", to: "c"}]);
});

test("a removed commit leaves no child naming it, and a removed body takes its pendulum", () => {
  const history = {branches: ["main"], commits: [{id: "c1", branch: "main"}, {id: "c2", branch: "main", parents: ["c1"]}, {id: "c3", branch: "main", parents: ["c2", "c1"]}]};
  assert.deepEqual(leaveContent("git_history", history, "commits.0").commits.map((commit) => commit.parents ?? []), [[], ["c2"]]);
  const world = {bodies: [{id: "ball"}, {id: "bob"}], pendulums: [{id: "swing", pivot: [1000, 140], body: "bob"}]};
  assert.deepEqual(leaveContent("physics", world, "bodies.1").pendulums, []);
});

test("a removed place takes its flight, and a removed tile its link", () => {
  assert.deepEqual(leaveContent("globe", {places: [{id: "fra"}, {id: "tyo"}], arcs: [{id: "f", from: "fra", to: "tyo"}]}, "places.1").arcs, []);
  assert.deepEqual(leaveContent("isometric", {tiles: [{id: "a"}, {id: "b"}], links: [{from: "a", to: "b"}]}, "tiles.0").links, []);
});

test("a removed memory block is no place for a part any more, and a part that lay in it alone goes too defect", () => {
  // Defect: the bin emptied the places of a part itself, so the part stayed with none and the laptop was not drawn. Fix: one rule takes both.
  const part = {id: "model", title: "Model", place: [{block: "gpu", gb: 4}, {block: "ram", gb: 8}]};
  const blocks = [{id: "gpu", kind: "gpu"}, {id: "ram", kind: "ram"}];
  assert.deepEqual(leaveContent("laptop_xray", {blocks, parts: [part]}, "blocks.0").parts, [{...part, place: [{block: "ram", gb: 8}]}]);
  assert.deepEqual(leaveContent("laptop_xray", {blocks, parts: [part, {id: "own", title: "On the card", place: [{block: "gpu", gb: 2}]}]}, "blocks.0").parts.map(({id}) => id), ["model"]);
});

test("a figure that has too few corners left goes, and one with enough keeps the others defect", () => {
  // Defect: a triangle was left with two corners, "is too short", and nothing was drawn. Fix: it goes with its corner; a square turns into a triangle.
  const points = ["A", "B", "C", "D"].map((id, at) => ({id, at: [at, at * at]}));
  const data = {points, parts: [{id: "tri", kind: "polygon", points: ["A", "B", "C"]}, {id: "four", kind: "polygon", points: ["A", "B", "C", "D"]}]};
  assert.deepEqual(leaveContent("geometry", data, "points.0").parts, [{id: "four", kind: "polygon", points: ["B", "C", "D"]}]);
});

test("the next box takes the flows of a removed one when none would be left defect", () => {
  // Defect: without "Salary" the picture had no flow at all, which it cannot draw. Fix: the box after it stands in its place.
  const entry = readEntry("sankey");
  const changed = takeAway(entry, makeExampleScene(entry), "nodes.0");
  assert.deepEqual(changed.data.links, [{from: "rent", to: "food", value: 500}, {from: "rent", to: "save", value: 300}]);
});

test("the next thing takes the actions of a removed one when the scene would do nothing defect", () => {
  // Defect: the strip stopped on one sketch, and without it "animation 1 shows nothing". Fix: it stops on the next one.
  const strip = readEntry("sketch_strip");
  assert.deepEqual(listSteps(takeAway(strip, makeExampleScene(strip), "sketches.2")), [["run four"]]);
  const world = readEntry("physics");
  assert.deepEqual(listSteps(takeAway(world, makeExampleScene(world), "bodies.0")), [["highlight box"], ["release box"]]);
  const last = {...makeExampleScene(strip), animations: [{words: "", events: [{action: "run", targets: ["four"]}]}]};
  assert.deepEqual(listSteps(takeAway(strip, last, "sketches.3")), [["run three"]], "the last one's place is taken by the one before it");
});

test("a first animation that is left with nothing goes, though a backdrop starts with it defect", () => {
  // Defect: the backdrop named animation 1, so it stayed and showed nothing, and the video was refused. Fix: what began there begins with the next one.
  const entry = readEntry("motion");
  const changed = takeAway(entry, makeExampleScene(entry), "objects.0");
  assert.deepEqual(listSteps(changed), [["show cup"], ["show guest"]]);
  assert.deepEqual(changed.data.sceneries.map((scenery) => scenery.animation), [1, 2]);
  assert.deepEqual(changed.data.moves.map((move) => move.animation), [1, 1, 1, 2]);
});

test("a card pulled into a column goes back to no pull when either of them is gone defect", () => {
  // Defect: the pull was left with one of its two names, "undefined, which is not a column". Fix: it needs both.
  const entry = readEntry("board_mock");
  const scene = makeExampleScene(entry);
  const listPulls = (field) => listSteps(takeAway(entry, scene, field)).flat().filter((step) => step.startsWith("drag"));
  assert.deepEqual([listPulls("columns.0"), listPulls("columns.1"), listPulls("columns.0.cards.0"), listPulls("columns.2")], [[], [], [], ["drag r1 ok"]]);
});

test("a key taken out of the table is not looked up any more, and a renamed one is looked up by its new name defect", () => {
  // Defect: "get dog, which is not in the table" stopped the scene. Fix: the steps on a key follow the key.
  const table = readEntry("hash_table");
  const scene = makeExampleScene(table);
  assert.deepEqual(listSteps(takeAway(table, scene, "entries.1")), [["put owl 3"], ["get eagle 1"], ["put eagle 1"], ["resize"]]);
  const renamed = followRules(table, scene, changeSceneContent(table, scene, {...scene.data, entries: [["cat", 3], ["fox", 3]]}));
  assert.deepEqual(listSteps(renamed)[1], ["get fox", "get eagle 1"]);
});

test("a speed goes with the last screen that has a number defect", () => {
  // Defect: the spill changed the number of a screen that was gone, and the laptop was not drawn. Fix: its speed goes with that screen.
  const entry = readEntry("laptop_xray");
  const scene = makeExampleScene(entry);
  const changed = takeAway(entry, scene, "screens.0");
  assert.deepEqual([changed.data.spills[0].speed, changed.data.dials[0].positions[1].speed], [undefined, undefined]);
  assert.deepEqual(takeAway(entry, scene, "screens.1").data.spills[0].speed, scene.data.spills[0].speed);
});

test("a part left alone by a removed card keeps its colour defect", () => {
  // Defect: the card took its part of the file along, and the part in the main memory turned from blue to the accent colour. Fix: the colours
  // are kept after everything that goes with the removed thing is gone.
  const entry = readEntry("laptop_xray");
  const changed = takeAway(entry, makeExampleScene(entry), "blocks.0");
  assert.deepEqual(changed.data.parts.map(({id, tint}) => [id, tint]), [["inram", "blue"]]);
});

test("removing the right quiz answer on the picture marks no other as right defect", () => {
  // Defect: the number of the right answer stayed, so the next answer took its place and the video taught it as right.
  const schema = {properties: {choices: {type: "array"}, answer: {type: "integer", index_of: "choices"}}};
  const quiz = {choices: ["Venus", "Mercury", "Mars"], answer: 1};
  assert.deepEqual(removeFieldItem(quiz, "choices.1", schema), {choices: ["Venus", "Mars"]});
  assert.equal(removeFieldItem(quiz, "choices.0", schema).answer, 0, "the right answer follows its words");
  assert.equal(removeFieldItem(quiz, "choices.2", schema).answer, 1);
});

test("a removed plain word of a list changes nothing else", () => {
  assert.deepEqual(removeFieldItem({choices: ["x", "y"], edges: [{from: "x", to: "y"}]}, "choices.0", {}),
                   {choices: ["y"], edges: [{from: "x", to: "y"}]});
});
