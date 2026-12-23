// Pictures that move about the frame, and people in a 3D place (motion, scene_3d): what a picked one does is switched on and off in its bar, a new one
// stands on a free place under no name of the example, and a removal says which steps went with it.
// Run: node --test studio/tests/people_and_pictures.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {findDataStepWords, listDataSteps, sayDataStep, toggleDataStep} from "../web/src/data_steps.js";
import {addBeside, findListLimits, listPickedChoices, sayPickedName} from "../web/src/field_pick.js";
import {sayCheckerSentence} from "../web/src/form_problem.js";
import {buildListItem} from "../web/src/new_item.js";
import {canResize, resizePicture} from "../web/src/picture_size.js";
import {changeSceneContent, sayEmptiedAnimations, sayLostActions} from "../web/src/project_model.js";

const WIDE = [1920, 1080];
const TALL = [1080, 1920];

function readEntry(name) {
  const contract = JSON.parse(readFileSync(new URL(`../../renderer_web/templates/${name}.contract.json`, import.meta.url), "utf8"));
  return {name, hint: contract.hint, example: contract.example, dataSchema: contract.data_schema, actions: contract.actions, ids: contract.ids};
}

const makeScene = (entry, data, eventLists) => ({id: "scene-1", title: "T", template: entry.name, data, animations: eventLists.map((events) => ({words: "", mood: "calm", events}))});

const motion = readEntry("motion");
const place = readEntry("scene_3d");
const cup = {id: "cup", src: "object:cup", width: 200, height: 200, x: 400, y: 500, label: "Cup"};
const cat = {id: "cat", src: "object:cat", width: 200, height: 200, x: 1500, y: 500};
const pictures = (moves = [], objects = [cup, cat]) => makeScene(motion, {objects, moves}, [[{action: "show", targets: ["cup"]}], [], []]);
const lena = {id: "lena", model: "woman-d", name: "Lena", x: 2, z: 1};
const omar = {id: "omar", model: "man-a", name: "Omar", x: -8, z: 2};
const taxi = {id: "taxi", model: "car-taxi", x: 0, z: -4.4};
const bench = {id: "bench", model: "bench", x: 4, z: -1};
const people = (moves = []) => makeScene(place, {place: "park", people: [lena, omar], objects: [bench, taxi], moves}, [[{action: "show", targets: ["lena"]}], [], []]);
const labelsOf = (stepList) => stepList.map(({label}) => label);
const switchOn = (entry, scene, at, field, action, frame = WIDE) => toggleDataStep(entry, scene, at, field, action, frame);

test("a picked picture offers the moves of the tool in its bar defect", () => {
  // Defect: the bar offered only Show and Highlight; a walk, a hop or a bubble was added in the form, with places in pixels.
  const stepList = listDataSteps(motion, pictures(), 1, "objects.0");
  assert.deepEqual(labelsOf(stepList), ["Move to a place", "Hop to a place", "Say in a speech bubble", "Think in a cloud", "Vanish", "Bob up and down", "Shake", "Grow and shrink", "Spin"]);
  assert.ok(stepList.every(({isOn}) => !isOn));
  assert.deepEqual(listDataSteps(motion, pictures([{object: ["cup", "cat"], animation: 2, kind: "bob"}]), 1, "objects.0").filter(({isOn}) => isOn).map(({action}) => action), ["moves:bob"]);
  assert.deepEqual(listDataSteps(motion, pictures([{object: "cup", animation: 2, to: [900, 500]}]), 1, "objects.0").filter(({isOn}) => isOn).map(({action}) => action), ["moves:move"],
                   "a move with no kind is a move");
  assert.deepEqual(listDataSteps(readEntry("pie"), {data: {slices: [{label: "A", value: 1}]}, animations: [{events: []}]}, 0, "slices.0"), [], "a tool with no steps in its data");
});

test("a move switched on goes one step from where the picture stands, inside the frame", () => {
  const first = switchOn(motion, pictures(), 0, "objects.0", "moves:move");
  assert.deepEqual(first.data.moves, [{object: "cup", animation: 1, kind: "move", to: [880, 500]}]);
  const second = switchOn(motion, first, 1, "objects.0", "moves:hop");
  assert.equal(second.data.moves[1].kind, "hop");
  assert.notDeepEqual(second.data.moves[1].to, [880, 500], "from the end of the first move");
  assert.ok(second.data.moves[1].to[0] < 1500 - 200, `it stops before the cat: ${second.data.moves[1].to}`);
  const tall = switchOn(motion, pictures([], [{...cup, x: 800, y: 900}]), 0, "objects.0", "moves:move", TALL);
  const [x, y] = tall.data.moves[0].to;
  assert.ok(x >= 100 && x <= 980 && y >= 100 && y <= 1820 && Math.hypot(x - 800, y - 900) > 100, `${x}, ${y}`);
  const swapped = switchOn(motion, first, 0, "objects.0", "moves:hop");
  assert.deepEqual(swapped.data.moves, [{object: "cup", animation: 1, kind: "hop", to: [880, 500]}], "a hop takes the place of the move, and goes to the same place");
});

test("words are begun with New, and their box is named for the cursor", () => {
  const said = switchOn(motion, pictures(), 1, "objects.1", "moves:say");
  assert.deepEqual(said.data.moves, [{object: "cat", animation: 2, kind: "say", text: "New"}]);
  assert.equal(findDataStepWords(motion, said, 1, "objects.1", "moves:say"), "moves.0.text");
  assert.equal(findDataStepWords(motion, switchOn(motion, pictures(), 1, "objects.1", "moves:spin"), 1, "objects.1", "moves:spin"), "");
});

test("a step switched off goes, and one of several pictures leaves only the picked one out", () => {
  const scene = pictures([{object: ["cup", "cat"], animation: 1, kind: "bob"}, {object: "cup", animation: 2, kind: "bob"}]);
  assert.deepEqual(switchOn(motion, scene, 0, "objects.0", "moves:bob").data.moves, [{object: "cat", animation: 1, kind: "bob"}, {object: "cup", animation: 2, kind: "bob"}]);
  assert.deepEqual(switchOn(motion, scene, 1, "objects.0", "moves:bob").data.moves, [{object: ["cup", "cat"], animation: 1, kind: "bob"}]);
  assert.equal(sayDataStep(motion, scene, 1, "objects.0", "moves:bob", "Cup"), "Cup: \"Bob up and down\" taken out of animation 2");
  assert.equal(sayDataStep(motion, scene, 2, "objects.0", "moves:bob", "Cup"), "Cup: \"Bob up and down\" added to animation 3");
});

test("a person is told what to do in the bar, a car only drives and a bench does nothing defect", () => {
  // Defect: what a person does could not be chosen on the picture.
  const offered = labelsOf(listDataSteps(place, people(), 0, "people.0"));
  assert.ok(["Walk", "Run", "Jump", "Wave", "Sit"].every((label) => offered.includes(label)) && !offered.includes("Drive"), offered.join());
  assert.deepEqual(labelsOf(listDataSteps(place, people(), 0, "objects.1")), ["Drive"]);
  assert.deepEqual(listDataSteps(place, people(), 0, "objects.0"), []);
  const walked = switchOn(place, people(), 0, "people.1", "moves:walk");
  assert.equal(walked.data.moves[0].who, "omar");
  assert.ok(Math.hypot(walked.data.moves[0].to[0] + 8, walked.data.moves[0].to[1] - 2) >= 2, JSON.stringify(walked.data.moves));
  const waved = switchOn(place, walked, 0, "people.1", "moves:wave");
  assert.ok(waved.data.moves[1].start > 0 && waved.data.moves[1].start < 1, "one after the other, never at the same moment");
});

test("a new picture stands on a free place with no name defect", () => {
  // Defect: Add put the new picture exactly on the picked one and wrote "New" in the video.
  for (const frame of [WIDE, TALL]) {
    const objects = [{...cup, x: 500}];
    const made = addBeside({objects}, "objects.0", "label", motion.dataSchema, [], frame).data.objects[1];
    assert.equal(made.label, undefined);
    assert.equal(made.src, cup.src, "it is seen at once: with no picture and no name it would be an empty spot");
    assert.ok(Math.abs(made.x - 500) >= 200 || Math.abs(made.y - 500) >= 200, JSON.stringify(made));
    assert.ok(made.x >= 100 && made.x <= frame[0] - 100 && made.y >= 100 && made.y <= frame[1] - 100, JSON.stringify(made));
    const {objects: listSchema} = motion.dataSchema.properties;
    const inForm = buildListItem({listSchema, itemList: objects, exampleList: motion.example.data.objects, idWord: "object", record: {objects}, dataSchema: motion.dataSchema, data: {objects}, frame});
    assert.equal(inForm.label, undefined);
    assert.ok(Math.abs(inForm.x - 500) >= 200 || Math.abs(inForm.y - 500) >= 200, JSON.stringify(inForm));
  }
});

test("a new person is one nobody is yet, with no name, and a thing is called by its kind defect", () => {
  // Defect: Add made a second Lena with "New" over the head, and a bench was called "Things in the scene, number 1".
  const {data} = people();
  const made = addBeside(data, "people.0", "name", place.dataSchema).data.people[1];
  assert.equal(made.name, undefined);
  assert.ok(!["woman-d", "man-a"].includes(made.model), made.model);
  assert.equal(sayPickedName(place.dataSchema, {data}, "objects.0", ""), "Bench");
  assert.equal(sayPickedName(place.dataSchema, {data}, "objects.1", ""), "Taxi");
  assert.equal(sayPickedName(place.dataSchema, {data: {...data, objects: [bench, taxi, {...bench, id: "bench2"}]}}, "objects.2", ""), "Bench 2");
  assert.equal(sayPickedName(place.dataSchema, {data: {...data, people: [{...lena, name: undefined}]}}, "people.0", ""), "Woman in a purple suit");
  assert.deepEqual(listPickedChoices(place.dataSchema, data, "people.0").map(({path}) => path), ["people.0.model"]);
  assert.deepEqual(listPickedChoices(place.dataSchema, data, "objects.0").map(({path}) => path), ["objects.0.model"]);
  assert.ok(findListLimits(place.dataSchema, data, "people.0", WIDE).orderUnseen, "Move earlier and later changed nothing on the picture");
  assert.ok(findListLimits(place.dataSchema, data, "objects.0", WIDE).orderUnseen);
});

test("a removal names the steps that went, and says does nothing only of an animation left with none defect", () => {
  // Defect: the note called an animation empty while a picture still moved in it, and left out the moves that went.
  const before = pictures([{object: "cup", animation: 1, kind: "hop", to: [800, 500]}, {object: "cat", animation: 1, kind: "bob"}, {object: "cup", animation: 2, kind: "spin"}]);
  const after = changeSceneContent(motion, before, {...before.data, objects: [cat]});
  const words = sayLostActions({scenes: [before]}, {scenes: [after]}, [motion]);
  assert.match(words, /"Hop to a place" in animation 1/);
  assert.match(words, /"Spin" in animation 2/);
  assert.doesNotMatch(words, /Animations? 1/);
  assert.match(words, /Animation 2 now does nothing/);
  const walked = people([{who: "omar", animation: 2, do: "walk", to: [0, 1]}]);
  const alone = changeSceneContent(place, walked, {...walked.data, people: [lena]});
  assert.match(sayLostActions({scenes: [walked]}, {scenes: [alone]}, [place]), /Also gone: "Walk" in animation 2/);
  assert.equal(sayEmptiedAnimations({scenes: [before]}, {scenes: [before]}), "");
});

test("a place takes a picture of one's own, and a search that fails says what to do", () => {
  const source = motion.dataSchema.properties.sceneries.items.properties.src;
  assert.deepEqual(source.prefix_choices.map(({value}) => value), ["scenery:", "resource:"]);
  assert.match(sayCheckerSentence(motion, {code: "PICTURE_SEARCH_FAILED", detail: "HTTP Error 429: Too many requests"}), /^The photo search .* in a minute, or choose a picture of your own\.$/);
});

test("a picture pulled at its corner keeps its shape and its middle, and stays inside the frame", () => {
  const data = {objects: [{...cup, width: 200, height: 100}, {...cat, x: 1700, width: 300, height: 300}]};
  assert.deepEqual(resizePicture(motion.dataSchema, data, "objects.0", 1.5, WIDE), {"objects.0.width": 300, "objects.0.height": 150});
  assert.deepEqual(resizePicture(motion.dataSchema, data, "objects.0", 0.01, WIDE), {"objects.0.width": 80, "objects.0.height": 40}, "no side under the least the box takes");
  assert.deepEqual(resizePicture(motion.dataSchema, data, "objects.1", 9, WIDE), {"objects.1.width": 440, "objects.1.height": 440}, "to the nearer edge of the frame");
  assert.equal(canResize(motion.dataSchema, data, "objects.0"), true);
  assert.equal(canResize(place.dataSchema, people().data, "people.0"), false);
});
