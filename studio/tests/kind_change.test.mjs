// Features: a scene whose kind is changed in the form (a countdown to a clock, a dial to bars, a plane to space, a client with its server to
// several parties) keeps what the new kind can show and still draws; what is taken away leaves the actions too, and the note says so.
// Run: node --test studio/tests/kind_change.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import path from "node:path";
import {fileURLToPath} from "node:url";
import * as model from "../web/src/project_model.js";
import {carryKeyGroup} from "../web/src/kind_change.js";
import {findMissingTargets} from "../web/src/target_check.js";

const TEMPLATES_DIR = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../../renderer_web/templates");

function readEntry(name) {
  const contract = JSON.parse(readFileSync(path.join(TEMPLATES_DIR, `${name}.contract.json`), "utf8"));
  return {name: contract.template, useFor: contract.use_for, dataSchema: contract.data_schema, ids: contract.ids,
          actions: contract.actions, example: contract.example};
}

// Give me a scene of the tool whose animations hold the events of `eventLists`, one list for each animation.
function makeScene(entry, data, eventLists) {
  return {id: "scene-1", template: entry.name, data, animations: eventLists.map((events) => ({words: "", mood: "calm", events}))};
}

// Give me the scene a new scene of the tool is when it has every action of the example.
function makeExampleScene(entry) {
  return model.buildSceneFromTemplate({...entry, example: {...entry.example, starts_with: undefined}}, "scene-1", "Example");
}

const listEvents = (scene) => scene.animations.map((animation) => animation.events.map((event) => [event.action, ...(event.targets || [])]));

test("a countdown changed to a clock runs from one time of day to another defect", () => {
  // Defect: the clock kept "30" as its start and "0" as its run, so the picture went dark until two boxes far apart were filled in.
  // Fix: a value the new kind cannot read gets a first value of that kind.
  const clock = readEntry("clock");
  const scene = makeExampleScene(clock);
  const changed = model.changeSceneContent(clock, scene, {...scene.data, mode: "clock"});
  assert.equal(changed.data.start, "09:00");
  assert.equal(changed.data.caption, scene.data.caption);
  assert.deepEqual(listEvents(changed), [[["show"]], [["run", "17:00"]], [["mark", "logged out"]]]);
  const back = model.changeSceneContent(clock, changed, {...changed.data, mode: "countdown"});
  assert.equal(back.data.start, 30);
  assert.deepEqual(back.animations[1].events[0].targets, [0]);
});

test("a countdown of 90 seconds changed to a stopwatch counts the same 90 seconds up", () => {
  const clock = readEntry("clock");
  const scene = makeScene(clock, {mode: "countdown", start: 90}, [[{action: "show"}], [{action: "run", targets: [60]}], [{action: "run", targets: [0]}]]);
  const changed = model.changeSceneContent(clock, scene, {mode: "stopwatch", start: 90});
  assert.equal(changed.data.start, 0);
  assert.deepEqual(listEvents(changed), [[["show"]], [["run", 30]], [["run", 90]]]);
  const back = model.changeSceneContent(clock, changed, {...changed.data, mode: "countdown"});
  assert.deepEqual([back.data.start, listEvents(back)], [90, listEvents(scene)]);
  const typed = model.changeSceneContent(clock, scene, {mode: "clock", start: "07:15"});
  assert.equal(typed.data.start, "07:15", "a start given in the same change is kept");
});

test("a dial changed to bars starts with one bar that shows the dial's values defect", () => {
  // Defect: the scene stopped with "Bars that fill up is needed", and each set still named a value alone.
  // Fix: the dial becomes the first bar, named by its caption, and every set names that bar; back to a dial the same way.
  const gauge = readEntry("gauge");
  const scene = makeExampleScene(gauge);
  const bars = model.changeSceneContent(gauge, scene, {...scene.data, kind: "bars"});
  assert.deepEqual(bars.data.bars.map((bar) => bar.label), ["CPU load"]);
  const barId = bars.data.bars[0].id;
  assert.deepEqual(listEvents(bars), [[["show"], ["set", barId, 35]], [["set", barId, 92]]]);
  assert.deepEqual(findMissingTargets(gauge, bars), []);
  const dial = model.changeSceneContent(gauge, bars, {...bars.data, kind: "dial"});
  assert.deepEqual(listEvents(dial), listEvents(scene));
});

test("bars changed to a dial keep the first bar's values and leave the other bars' out", () => {
  const gauge = readEntry("gauge");
  const scene = makeScene(gauge, {kind: "bars", bars: [{id: "cpu", label: "CPU"}, {id: "disk", label: "Disk"}]},
                          [[{action: "show", targets: ["cpu"]}, {action: "show", targets: ["disk"]}],
                           [{action: "set", targets: ["cpu", 40], seconds: 2}, {action: "set", targets: ["disk", 70]}], [{action: "highlight", targets: ["cpu"]}]]);
  const dial = model.changeSceneContent(gauge, scene, {...scene.data, kind: "dial"});
  assert.equal(dial.data.caption, "CPU");
  assert.deepEqual(listEvents(dial), [[["show"]], [["set", 40]], []]);
  assert.equal(dial.animations[1].events[0].seconds, 2, "the action keeps its own seconds");
});

test("a plane changed to space keeps its matrices, its steps and its shapes defect", () => {
  // Defect: four numbers stood in the first four of nine boxes, the fan was refused, and the steps named what space does not have.
  // Fix: the third axis stays as it is ([a b 0; c d 0; 0 0 1]), each step becomes the same move in space, a shape its solid.
  const plane = readEntry("transform_plane");
  const scene = makeExampleScene(plane);
  const space = model.changeSceneContent(plane, scene, {...scene.data, dimension: "3d"});
  assert.deepEqual(space.data.shapes.map((shape) => [shape.id, shape.kind]), [["sphere", "sphere"]]);
  assert.deepEqual(listEvents(space), [[["show", "sphere"]], [["matrix", 1.75, 1.25, 0, 1.25, 1.75, 0, 0, 0, 1]], [], [], [], []],
                   "the eigenvector actions are drawn on a plane only");
  assert.deepEqual(findMissingTargets(plane, space), []);
});

test("every step of a plane becomes the same move in space and comes back as it was", () => {
  const plane = readEntry("transform_plane");
  const data = {start_matrix: [[1, 2], [0, 1]], shapes: [{id: "box", kind: "polygon", scale: 2, at: [1, 1]}, {id: "ring", kind: "circle", radius: 1.5},
                                                         {id: "v", kind: "vector", to: [2, 1], label: "v"}]};
  const steps = [["stretch", "x", 2], ["squeeze", "both", 0.5], ["shear", "y", 1], ["rotate", 90], ["flip", "x"], ["project", "y"], ["matrix", 1, 2, 3, 4]];
  const scene = makeScene(plane, data, steps.map(([action, ...targets]) => [{action, targets}]));
  const space = model.changeSceneContent(plane, scene, {...data, dimension: "3d"});
  assert.deepEqual(space.data.start_matrix, [[1, 2, 0], [0, 1, 0], [0, 0, 1]]);
  assert.deepEqual(space.data.shapes, [{id: "box", kind: "cube", size: 2, at: [1, 1, 0]}, {id: "ring", kind: "sphere", radius: 1.5},
                                       {id: "v", kind: "vector", to: [2, 1, 0], label: "v"}]);
  assert.deepEqual(listEvents(space).flat(), [["stretch", "x", 2], ["squeeze", "all", 0.5], ["shear", "yx", 1], ["rotate", "z", 90], ["flip", "xz"],
                                              ["project", "yz"], ["matrix", 1, 2, 0, 3, 4, 0, 0, 0, 1]]);
  const back = model.changeSceneContent(plane, space, {...space.data, dimension: "2d"});
  assert.deepEqual(listEvents(back), listEvents(scene));
  assert.deepEqual([back.data.start_matrix, back.data.shapes], [data.start_matrix, data.shapes]);
});

test("a flip over a slanted line becomes its matrix in space, and a move along the third axis leaves the plane", () => {
  const plane = readEntry("transform_plane");
  const scene = makeScene(plane, {dimension: "2d"}, [[{action: "flip", targets: ["diagonal"]}], [{action: "project", targets: ["anti"], text: "Flat"}]]);
  const space = model.changeSceneContent(plane, scene, {dimension: "3d"});
  assert.deepEqual(listEvents(space).flat(), [["matrix", 0, 1, 0, 1, 0, 0, 0, 0, 1], ["matrix", 0.5, -0.5, 0, -0.5, 0.5, 0, 0, 0, 1]]);
  assert.deepEqual(space.animations.map((animation) => animation.events[0].text), ["Flip over the line y = x", "Flat"]);
  const solid = makeScene(plane, {dimension: "3d"}, [[{action: "rotate", targets: ["x", 90]}, {action: "undo"}], [{action: "stretch", targets: ["y", 3]}, {action: "undo"}],
                                                     [{action: "camera", targets: [10, 50]}]]);
  const flat = model.changeSceneContent(plane, solid, {dimension: "2d"});
  assert.deepEqual(listEvents(flat), [[], [["stretch", "y", 3], ["undo"]], []], "an undo goes with the step it took back");
});

test("the plane offers the eigenvector actions and space the camera", () => {
  const plane = readEntry("transform_plane");
  const offered = (data) => model.listOfferedActions(plane, data);
  assert.deepEqual([offered({}).includes("eigen"), offered({}).includes("camera")], [true, false], "with no choice made it is a plane");
  assert.deepEqual([offered({dimension: "3d"}).includes("eigen"), offered({dimension: "3d"}).includes("camera")], [false, true]);
});

test("a client and its server become the first two parties and their requests the messages defect", () => {
  // Defect: "Several parties and their messages" emptied the names, the texts and both animations. Fix: they are carried over, and back.
  const request = readEntry("request_response");
  const scene = makeExampleScene(request);
  const [pair, several] = request.dataSchema.anyOf;
  const parties = carryKeyGroup(scene.data, several.required);
  assert.deepEqual(parties.parties.map((party) => party.label), ["Browser", "Shop API"]);
  assert.deepEqual(parties.messages, [{...scene.data.exchanges[0], from: parties.parties[0].id, to: parties.parties[1].id}]);
  const {client, server, exchanges, ...rest} = scene.data;
  const changed = model.changeSceneContent(request, scene, {...rest, ...parties});
  assert.deepEqual(listEvents(changed), listEvents(scene), "the actions name the same messages");
  assert.deepEqual(findMissingTargets(request, changed), []);
  assert.deepEqual(carryKeyGroup(changed.data, pair.required), {client, server, exchanges});
  assert.equal(carryKeyGroup({}, several.required), null, "nothing to carry: the form starts it empty");
});

test("a phone taken away leaves the actions and takes its marks along defect", () => {
  // Defect: the scene stopped with "a show names the phone, and the scene has no phone recording" until two actions were mended by hand.
  // Fix: a part of the content that actions name by its own name leaves them with it.
  const cabinet = readEntry("game_cabinet");
  const example = makeExampleScene(cabinet);
  const marks = [...example.data.marks, {id: "thumb", on: "phone", x: 0.1, y: 0.1, width: 0.2, height: 0.2}];
  const scene = {...example, data: {...example.data, marks},
                 animations: [...example.animations, {words: "", mood: "calm", events: [{action: "pause", targets: ["phone"]}, {action: "point", targets: ["thumb"]}]}]};
  const {phone, ...rest} = scene.data;
  const changed = model.changeSceneContent(cabinet, scene, rest);
  assert.ok(phone);
  assert.deepEqual(changed.data.marks.map((mark) => mark.id), ["score"]);
  assert.deepEqual(changed.animations[0].events.map((event) => event.targets), [["cabinet"], ["desktop"]]);
  assert.equal(changed.animations.length, scene.animations.length - 1, "a pause of the phone alone would pause every recording, so its animation goes");
  assert.ok(!model.listActionTargetIds(cabinet, "show", changed.data).includes("phone"), "no button for a part that is not there");
  assert.ok(model.listActionTargetIds(cabinet, "show", scene.data).includes("phone"));
});

test("a host taken away leaves the steps, the shots and the actions defect", () => {
  // Defect: the hologram was still raised by the host who had left. Fix: the setting goes to a host who is there, or to its start value.
  const hosts = readEntry("hosts");
  const example = makeExampleScene(hosts);
  const scene = {...example, animations: example.animations.map((animation) => ({...animation, events: animation.events.map((event) => (
    event.action === "hologram_move" ? {...event, to: "ada"} : event))}))};
  const changed = model.changeSceneContent(hosts, scene, {...scene.data, cast: ["milo"]});
  const events = changed.animations.flatMap((animation) => animation.events);
  assert.equal(events.find((event) => event.action === "hologram").from, "milo");
  assert.equal(events.find((event) => event.action === "hologram_move").to, "middle");
  assert.deepEqual(changed.data.steps.map((step) => step.who), ["milo", "milo", "milo"]);
  assert.deepEqual(changed.data.steps.map((step) => step.look), [undefined, undefined, undefined], "nobody looks at the host who left");
  assert.deepEqual(changed.data.shots.map((shot) => shot.size), ["two-shot", "two-shot"], "a shot of the host alone goes with the host");
});

test("the note names the actions a change took away defect", () => {
  // Defect: an array changed to a stack lost its swap, and a cycle whose first stage was deleted its start, with no word.
  const structure = readEntry("data_structure");
  const array = makeScene(structure, structure.example.data, [[{action: "show"}], [{action: "swap", targets: [0, 1]}, {action: "highlight", targets: [1]}], [{action: "swap", targets: [1, 2]}]]);
  const stack = model.changeSceneContent(structure, array, {...array.data, kind: "stack"});
  const say = (before, after, entry) => model.sayLostActions({scenes: [before]}, {scenes: [after]}, [entry]);
  assert.equal(say(array, stack, structure), "Also gone: \"Swap two cells\" in animation 2 and \"Swap two cells\" in animation 3. Animation 3 now does nothing");
  const cycle = readEntry("cycle");
  const walk = makeExampleScene(cycle);
  const shorter = model.changeSceneContent(cycle, walk, {...walk.data, stages: walk.data.stages.slice(1)});
  assert.equal(say(walk, shorter, cycle), "Animation 2 went too, since it showed nothing else");
  assert.equal(say(walk, walk, cycle), "");
  const swapped = {...walk, animations: [walk.animations[1], walk.animations[0], walk.animations[2]]};
  assert.equal(say(walk, swapped, cycle), "", "an animation moved loses nothing");
  assert.equal(say(walk, {...walk, animations: walk.animations.slice(1)}, cycle), "", "an animation deleted is said by its own button");
});
