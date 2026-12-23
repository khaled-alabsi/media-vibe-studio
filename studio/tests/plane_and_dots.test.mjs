// The matrix that moves a grid and the dots on two axes, changed from the picture: an action keeps its own numbers, a new shape or dot stands at a free
// place, a dot is known by its two numbers and takes a note.
// Run: node --test studio/tests/plane_and_dots.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {addBeside, findListLimits, readNumberPair, sayMatrixPlace, sayNothingMoved, sayPickedName, showTypedPair} from "../web/src/field_pick.js";
import {buildEmptyValue, buildListItem} from "../web/src/new_item.js";
import {removeStep, sayStep} from "../web/src/picked_step.js";
import {buildSceneFromTemplate, keepHeldActions, switchEventAction} from "../web/src/project_model.js";
import {fillMatrix} from "../web/src/schema_rules.js";
import {findComingIn, listThingActions, toggleThingAction} from "../web/src/thing_actions.js";

function readEntry(name) {
  const contract = JSON.parse(readFileSync(new URL(`../../renderer_web/templates/${name}.contract.json`, import.meta.url), "utf8"));
  return {name, example: contract.example, dataSchema: contract.data_schema, actions: contract.actions, ids: contract.ids};
}

const plane = readEntry("transform_plane");
const dots = readEntry("scatter");
const PLANE = {dimension: "2d", range: 4, shapes: [{id: "fan", kind: "fan", count: 15, radius: 1}]};
const PLOT = {x_label: "Hours", y_label: "Score", x_range: [0, 100], y_range: [0, 100], groups: [{id: "a", points: [[10, 35], [50, 60], [90, 88]]}]};
const makeScene = (entry, data, ...eventLists) => ({id: "scene-1", title: "T", template: entry.name, data, animations: eventLists.map((events) => ({words: "said", events}))});
const switchTo = (event, action) => switchEventAction(plane, PLANE, event, action, []);

test("an action changed to another starts with that one's own numbers, and the ones it had come back defect", () => {
  // Defect: "Move by a matrix" changed to "Turn" turned by 1.75 degrees, the matrix's first number, and changed back the matrix was lost.
  // Fix: a number goes along only into a box of the same name; every action an event had is kept for the way back.
  const matrix = {action: "matrix", targets: [1.75, 1.25, 1.25, 1.75], text: "Apply A"};
  const turn = switchTo(matrix, "rotate");
  assert.deepEqual(turn.targets, [90]);
  const turnedMore = keepHeldActions(turn, {...turn, targets: [45]});
  const back = switchTo(turnedMore, "matrix");
  assert.deepEqual([back.targets, back.text], [[1.75, 1.25, 1.25, 1.75], "Apply A"]);
  assert.deepEqual(switchTo(back, "rotate").targets, [45], "the turn typed in between comes back too");
});

test("the words written over one move do not stand over another one defect", () => {
  // Defect: "Move by a matrix" with the words "Apply the matrix A" changed to "Turn" still said so over the turn. Fix: such words belong to their action.
  const turn = switchTo({action: "matrix", targets: [2, 0, 0, 1], text: "Apply the matrix A", seconds: 2}, "rotate");
  assert.deepEqual([turn.text, turn.seconds], [undefined, 2], "how long it takes goes along");
});

test("a ready shape stays on the plane when the example's matrix moves it defect", () => {
  // Defect: the new square stood at (1, 1), which the example's matrix sends out of the plane.
  const [[a, b], [c, d]] = [[1.75, 1.25], [1.25, 1.75]];
  const seen = plane.dataSchema.properties.shapes.starts_as["2d"].filter(({at, to}) => at || to).map(({id, at, to}) => {
    const [x, y] = at ?? to;
    return [id, a * x + b * y, c * x + d * y];
  });
  assert.deepEqual(seen.filter(([, x, y]) => Math.abs(x) > 4 || Math.abs(y) > 3.5), []);
});

test("a number goes along into a box of the same name", () => {
  const stretch = {action: "stretch", targets: ["y", 3]};
  assert.deepEqual(switchTo(stretch, "squeeze").targets, ["y", 3], "both have a factor");
  assert.deepEqual(switchTo(stretch, "shear").targets, ["y", 1], "a slant has an amount of its own");
});

test("what an action held of a thing that is gone does not come back", () => {
  const held = {action: "show", targets: ["fan", "square"]};
  const hidden = switchEventAction(plane, {...PLANE, shapes: [...PLANE.shapes, {id: "square", kind: "polygon"}]}, held, "rotate", []);
  assert.deepEqual(switchTo(hidden, "show").targets, ["fan"]);
});

test("Add on a shape gives another shape at a free place defect", () => {
  // Defect: Add put a copy exactly on the picked shape, so nothing was seen to come. Fix: the list's ready things (`starts_as`) are taken one after another.
  let data = PLANE;
  for (let count = 1; count < 8; count += 1) {
    data = addBeside(data, `shapes.${count - 1}`, "label", plane.dataSchema).data;
  }
  const placeList = data.shapes.map(({kind, preset, at, to}) => JSON.stringify([kind === "fan" ? "fan" : at ?? to, kind === "fan" ? "" : preset]));
  assert.equal(data.shapes.length, 8);
  assert.equal(new Set(data.shapes.map(({at, to, id}) => JSON.stringify(at ?? to ?? id))).size, 8, `each stands at a place of its own: ${placeList}`);
  assert.equal(new Set(data.shapes.map(({id}) => id)).size, 8, "each has a name of its own");
  assert.equal(data.shapes[1].kind, "polygon");
  assert.notEqual(data.shapes[1].id, "item", "it is called by what it is");
  assert.ok(data.shapes.every(({kind}) => ["polygon", "circle", "vector", "fan"].includes(kind)), "each is one a plane can hold");
});

test("the form's Add gives the same ready shape, and space gets a solid", () => {
  const listSchema = plane.dataSchema.properties.shapes;
  const build = (data) => buildListItem({listSchema, itemList: data.shapes, exampleList: plane.example.data.shapes, idWord: "shape", record: data, dataSchema: plane.dataSchema, data});
  assert.deepEqual(build(PLANE), addBeside(PLANE, "shapes.0", "label", plane.dataSchema).data.shapes[1]);
  assert.equal(build({dimension: "3d", shapes: []}).kind, "cube");
});

test("the order of shapes and of dots is not seen, so no button moves them defect", () => {
  // Defect: "Move earlier" and "Move later" on a dot changed nothing on the picture.
  assert.notEqual(findListLimits(dots.dataSchema, PLOT, "groups.0.points.1").orderUnseen, "");
  assert.notEqual(findListLimits(plane.dataSchema, {...PLANE, shapes: [...PLANE.shapes, {id: "f", kind: "polygon"}]}, "shapes.0").orderUnseen, "");
});

test("a thing that stays where it is asks for no typing defect", () => {
  // Defect: a pulled fan of arrows, which has no words, said "fan does not move: double-click it to type another".
  const words = sayNothingMoved(plane.dataSchema, PLANE, "shapes.0", false);
  assert.ok(!/type another/.test(words), words);
});

test("a dot is called by its two numbers, which are typed as a pair defect", () => {
  // Defect: a picked dot was "Points of the group, number 2", with no values, and a phone had no box for them.
  assert.equal(sayPickedName(dots.dataSchema, makeScene(dots, PLOT, []), "groups.0.points.1", "groups.0.points.1", dots.actions), "50, 60");
  assert.equal(sayPickedName(dots.dataSchema, makeScene(dots, PLOT, []), "groups.0.points.1", undefined, dots.actions), "50, 60");
  assert.deepEqual([readNumberPair("55, 62"), readNumberPair("55 62.5"), readNumberPair("-5; 3"), readNumberPair("55,"), readNumberPair("55, 6, 7"), readNumberPair("a, 5")],
                   [[55, 62], [55, 62.5], [-5, 3], null, null, null]);
});

test("the box of a picked dot keeps what is typed while it is no pair yet", () => {
  const show = (typed) => showTypedPair(dots.dataSchema, "groups.0.points.1", [50, 60], typed);
  assert.deepEqual(show(undefined), {title: "Across, Up", value: "50, 60", problem: ""});
  assert.deepEqual([show("50,").value, show("50,").problem], ["50,", ""], "on its way to a pair");
  assert.equal(show("50.0, 60").value, "50.0, 60", "the same pair, on the way to 50.05");
  assert.equal(show("10, 20").value, "50, 60", "a pull after the typing shows the new place");
  assert.equal(show("fifty").problem, "Two numbers are needed here, such as 50, 60");
});

test("Add on a dot takes a free place inside the axes defect", () => {
  // Defect: after the last dot the line of dots went on to (130, 116), off the chart, and with one dot the new one lay on it.
  const isFree = ([x, y], others) => x >= 0 && x <= 100 && y >= 0 && y <= 100 && others.every(([a, b]) => Math.hypot(a - x, b - y) >= 4);
  let data = PLOT;
  for (const place of [2, 3, 4, 0, 0, 0]) {
    const old = data.groups[0].points;
    const made = addBeside(data, `groups.0.points.${place}`, "label", dots.dataSchema);
    assert.ok(isFree(made.data.groups[0].points[place + 1], old), JSON.stringify([made.data.groups[0].points[place + 1], old]));
    data = made.data;
  }
  const alone = {...PLOT, x_range: undefined, y_range: undefined, groups: [{id: "a", points: [[5, 5]]}]};
  assert.notDeepEqual(addBeside(alone, "groups.0.points.0", "label", dots.dataSchema).data.groups[0].points[1], [5, 5]);
  const two = {...PLOT, groups: [{id: "a", points: [[20, 20], [60, 60]]}, {id: "b", points: [[40, 40]]}]};
  assert.ok(isFree(addBeside(two, "groups.0.points.0", "label", dots.dataSchema).data.groups[0].points[1], [[20, 20], [60, 60], [40, 40]]), "nor on a dot of another group");
});

test("a dot takes a note from its bar, which stands on that dot defect", () => {
  // Defect: a note was added in the form alone and stood at (0, 0). Fix: the dot's bar offers it, with the dot's own numbers.
  const scene = makeScene(dots, PLOT, [{action: "show"}], [{action: "trend"}]);
  const offered = listThingActions(dots, scene, 1, "groups.0.points.1").find(({action}) => action === "note");
  assert.equal(offered?.isOn, false);
  const noted = toggleThingAction(dots, scene, 1, "groups.0.points.1", "note");
  assert.deepEqual(noted.animations[1].events, [{action: "trend"}, {action: "note", targets: [50, 60, "Note"]}]);
  assert.equal(listThingActions(dots, noted, 1, "groups.0.points.1").find(({action}) => action === "note").isOn, true);
  assert.equal(listThingActions(dots, noted, 1, "groups.0.points.0").find(({action}) => action === "note").isOn, false, "another dot has none");
  assert.deepEqual(toggleThingAction(dots, noted, 1, "groups.0.points.1", "note"), scene, "a second press takes it off");
  assert.equal(findComingIn(dots, noted, "groups.0.points.1"), null, "a dot does not come in with its note");
  assert.deepEqual(listThingActions(dots, scene, 1, "groups.0").map(({action}) => action), ["show", "highlight"], "a group takes no note");
});

test("a note on the picture has a name and a bin defect", () => {
  // Defect: the ring and the words of a note could not be picked.
  const scene = makeScene(dots, PLOT, [{action: "show"}, {action: "note", targets: [50, 60, "practice"]}]);
  assert.equal(sayStep(dots.dataSchema, scene, "animations.0.events.1", dots.actions), "Note “practice”");
  assert.deepEqual(removeStep(scene, "animations.0.events.1", dots.actions).animations[0].events, [{action: "show"}]);
});

test("a new scene of dots draws the trend line its card promises defect", () => {
  // Defect: the card says "Dots on two axes with a trend line", and the added scene had no line.
  const scene = buildSceneFromTemplate(dots, "scene-1", "Dots", [1920, 1080]);
  assert.deepEqual(scene.animations.map(({events}) => events.map(({action}) => action)), [["show"], ["trend"]]);
});

test("a matrix of the form has the size of its kind, filled up as the unmoved one defect", () => {
  // Defect: the start matrix was two rows called x and y with a button for a third number, which stopped a plane; no box had a place the picture could reach.
  assert.deepEqual(fillMatrix([[2, 1], [0, 3]], 3), [[2, 1, 0], [0, 3, 0], [0, 0, 1]]);
  assert.deepEqual(buildEmptyValue(plane.dataSchema.properties.start_matrix), [[1, 0], [0, 1]], "turned on, it moves nothing yet");
  assert.deepEqual(plane.dataSchema.properties.start_matrix.matrix_by, {"2d": 2, "3d": 3});
  assert.equal(addBeside(plane.example.data, "start_matrix.0", "", plane.dataSchema), null, "no third row");
  assert.deepEqual([sayMatrixPlace(plane.dataSchema, "start_matrix.0.1"), sayMatrixPlace(plane.dataSchema, "shapes.0.at.1")], ["Row 1, column 2", undefined], "the phone's box says which number it is");
});

test("the plane's example holds the matrix it starts with, so its numbers can be typed", () => {
  assert.deepEqual(plane.example.data.start_matrix, [[1, 0], [0, 1]]);
});
