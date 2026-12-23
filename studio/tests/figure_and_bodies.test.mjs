// A figure of points and lines, and a world of balls, boxes and ramps (geometry, physics): a new point has a letter and a place of its own, a point is
// joined to another from its bar, and a part is called by what it is.
// Run: node --test studio/tests/figure_and_bodies.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {placeBar} from "../web/src/bar_place.js";
import {addBeside, sayPickedName} from "../web/src/field_pick.js";
import {drawJoin, listJoins} from "../web/src/figure_things.js";
import {buildListItem} from "../web/src/new_item.js";
import {changeSceneContent, collectTargetChoices} from "../web/src/project_model.js";

function readEntry(name) {
  const contract = JSON.parse(readFileSync(new URL(`../../renderer_web/templates/${name}.contract.json`, import.meta.url), "utf8"));
  return {name, hint: contract.hint, example: contract.example, dataSchema: contract.data_schema, actions: contract.actions, ids: contract.ids};
}

const makeScene = (entry, {data, events} = entry.example) => {
  const count = Math.max(...events.map((event) => event.animation));
  return {id: "scene-1", title: "T", template: entry.name, data, animations: Array.from({length: count}, (_, place) => (
    {words: "", mood: "calm", events: events.filter((event) => event.animation === place + 1).map(({animation, ...event}) => event)}))};
};

const figure = readEntry("geometry");
const distance = (first, second) => Math.hypot(first[0] - second[0], first[1] - second[1]);

test("a new point has the next free capital letter and stands on no other point defect", () => {
  // Defect: Add on a point put a point called "New" exactly on it.
  const made = addBeside(figure.example.data, "points.1", "id", figure.dataSchema);
  const point = made.data.points[2];
  assert.equal(point.id, "D");
  assert.equal(point.label, undefined);
  assert.ok(figure.example.data.points.every(({at}) => distance(at, point.at) > 1), JSON.stringify(point));
  const again = addBeside(made.data, "points.2", "id", figure.dataSchema).data.points[3];
  assert.equal(again.id, "E");
  assert.ok(made.data.points.every(({at}) => distance(at, again.at) > 1), JSON.stringify(again));
  const {points: listSchema} = figure.dataSchema.properties;
  const inForm = buildListItem({listSchema, itemList: figure.example.data.points, exampleList: figure.example.data.points, idWord: "point", record: figure.example.data,
                                dataSchema: figure.dataSchema, data: figure.example.data});
  assert.equal(inForm.id, "D", "the form's Add gives the same");
  assert.ok(figure.example.data.points.every(({at}) => distance(at, inForm.at) > 1), JSON.stringify(inForm));
});

test("a point beside one on a circle stands on that circle, at another angle", () => {
  const data = {points: [{id: "M", at: [0, 0]}, {id: "P", polar: ["M", 3, 40]}], parts: []};
  const point = addBeside(data, "points.1", "id", figure.dataSchema).data.points[2];
  assert.deepEqual([point.id, point.polar?.[0], point.polar?.[1], point.at], ["A", "M", 3, undefined]);
  assert.notEqual(point.polar[2], 40);
});

test("a point is joined to another one from its bar defect", () => {
  // Defect: no figure could be built with the mouse: a line, a circle or a triangle was made only by boxes of the form.
  const bare = {points: figure.example.data.points, parts: []};
  const labelList = listJoins(figure.dataSchema, bare, "points.0").map(({label}) => label);
  assert.deepEqual(labelList, ["Line to B", "Line to C", "Circle through B", "Circle through C", "Triangle with B and C", "Angle between B and C"]);
  const [line, , circle, , triangle, angle] = listJoins(figure.dataSchema, bare, "points.0").map(({value}) => drawJoin(figure.dataSchema, bare, "points.0", value));
  assert.deepEqual([line.data.parts, line.field], [[{id: "line", kind: "segment", from: "A", to: "B"}], "parts.0"]);
  assert.deepEqual(circle.data.parts, [{id: "circle", kind: "circle", centre: "A", through: "B"}]);
  assert.deepEqual(triangle.data.parts, [{id: "triangle", kind: "polygon", points: ["A", "B", "C"]}]);
  assert.deepEqual(angle.data.parts, [{id: "angle", kind: "angle", at: "A", from: "B", to: "C"}]);
  const drawn = changeSceneContent(figure, makeScene(figure), {...figure.example.data, parts: [...figure.example.data.parts, line.data.parts[0]]});
  assert.ok(drawn.animations.some(({events}) => events.some((event) => event.action === "draw" && event.targets.includes("line"))), "and a pen draws it");
});

const world = readEntry("physics");

test("a new body has no word on it and is held where it is put defect", () => {
  // Defect: Add on the box made one with "New" written on it in the video, and pulled into the air it was drawn on the floor again.
  const fromBar = addBeside(world.example.data, "bodies.1", "label", world.dataSchema).data.bodies[2];
  const {bodies: listSchema} = world.dataSchema.properties;
  const inForm = buildListItem({listSchema, itemList: world.example.data.bodies, exampleList: world.example.data.bodies, idWord: "body", record: world.example.data,
                                dataSchema: world.dataSchema, data: world.example.data});
  for (const [who, body] of [["the bar", fromBar], ["the form", inForm]]) {
    assert.deepEqual([body.label, body.held], [undefined, true], `${who}: ${JSON.stringify(body)}`);
    assert.ok(body.id && body.shape && body.size > 0, JSON.stringify(body));
  }
});

test("a body, a ramp and a pendulum are called by what they are defect", () => {
  // Defect: the bar called a box without a word "Balls and boxes, number 2".
  const scene = makeScene(world);
  const say = (field) => sayPickedName(world.dataSchema, scene, field, "", world.actions);
  assert.deepEqual(["bodies.0", "bodies.1", "bodies.2", "ramps.0", "pendulums.0"].map(say), ["1 kg", "Box 2", "Ball 3", "Ramp 1", "Pendulum 1"]);
  assert.deepEqual(collectTargetChoices(world, scene.data).map(({label}) => label), ["1 kg", "Box 2", "Ball 3"]);
});

test("the friction of a body and of a ramp is asked for as grip, whose 0 is ice defect", () => {
  // Defect: "How slippery it is" stood over a number whose 0 is ice and 1 is rubber.
  const {bodies, ramps} = world.dataSchema.properties;
  assert.deepEqual([bodies, ramps].map(({items}) => items.properties.friction.title), ["How much it grips", "How much the ramp grips"]);
});

test("the bar leaves the picture's foot to the note that says why a scene cannot be drawn defect", () => {
  // Defect: "This scene cannot be drawn ..." lay over the bar at the foot, so its buttons could not be read or pressed.
  const frame = {titleBottom: 100, itemTop: 150, itemBottom: 700, barHeight: 90, frameHeight: 1080};
  assert.deepEqual(placeBar({...frame, itemBottom: 1000}), {}, "without a note it stands at the foot");
  assert.deepEqual(placeBar({...frame, itemBottom: 1000, isFootTaken: true}), {top: 100});
  assert.deepEqual(placeBar({...frame, roomBelow: 200, isFootTaken: true}), {top: 100}, "the note takes the strip under the picture too");
});

test("what is drawn already is not offered again, and a crowd of points offers lines and circles alone", () => {
  const labelList = listJoins(figure.dataSchema, figure.example.data, "points.0").map(({label}) => label);
  assert.ok(!labelList.includes("Triangle with B and C") && !labelList.includes("Angle between B and C"), labelList.join());
  const joined = {...figure.example.data, parts: [{id: "ba", kind: "segment", from: "B", to: "A"}]};
  assert.ok(!listJoins(figure.dataSchema, joined, "points.0").some(({label}) => label === "Line to B"), "a line back is the same line");
  const crowd = {points: ["A", "B", "C", "D", "E"].map((id, at) => ({id, at: [at, at * at]})), parts: []};
  assert.ok(listJoins(figure.dataSchema, crowd, "points.0").every(({label}) => /^(Line|Circle)/.test(label)));
  assert.deepEqual(listJoins(figure.dataSchema, figure.example.data, "parts.0"), [], "a part joins nothing");
});

test("a part of a figure is called by what it is and where defect", () => {
  // Defect: the bar and the buttons of the actions said "tri" and "angA".
  const scene = makeScene(figure);
  assert.equal(sayPickedName(figure.dataSchema, scene, "parts.0", "", figure.actions), "Triangle ABC");
  assert.equal(sayPickedName(figure.dataSchema, scene, "parts.1", "parts.1.text", figure.actions), "α (Angle at A)");
  const partLabels = collectTargetChoices(figure, scene.data).filter(({idKind}) => idKind === "part").map(({label}) => label);
  assert.deepEqual(partLabels, ["Triangle ABC", "Angle at A", "Angle at B", "Angle at C"]);
  const partList = [{id: "q", kind: "polygon", points: ["A", "B", "C", "D"]}, {id: "r", kind: "circle", centre: "M", radius: 2}, {id: "s", kind: "circle", through_three: ["A", "B", "C"]},
                    {id: "t", kind: "segment", from: "A", to: "B"}, {id: "u", kind: "angle"}, {id: "v", kind: "equal", of: ["t"]}];
  const data = {points: scene.data.points, parts: partList};
  assert.deepEqual(partList.map((_, at) => sayPickedName(figure.dataSchema, {...scene, data}, `parts.${at}`, "", figure.actions)),
                   ["Shape ABCD", "Circle round M", "Circle through ABC", "Line AB", "Angle", "Equal-length ticks"]);
});
