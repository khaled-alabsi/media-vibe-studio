// A thing tapped on a tool's drawing is an item of the scene's data, named by its dotted path ("nodes.2"); these read its
// words, write them, and remove the item, without touching the rest of the data.
// Run: node --test studio/tests/field_pick.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {findPictureBox, followTextField, writePicture, readFieldValue, writeFieldValue, removeFieldItem, readScenePath, writeScenePaths, findMovedField, joinFieldItems, sayDrop,
        sayActionNumber, sayNothingMoved, sayOrderUnseen, sayPickedName, sayPull} from "../web/src/field_pick.js";

const data = {centre: {label: "Food", children: [{id: "veg", label: "Vegetables", children: [{id: "kale", label: "Kale"}]}, {id: "fruit", label: "Fruit"}]},
              nodes: [{id: "a", label: "Start"}, {id: "b", label: "Stop"}]};

test("the words of a pulled thing go with it, also in a list of plain words defect", () => {
  // Defect: a cell of an array or a column of a heat map, pulled to another place, stayed picked there while its typing box and its name were
  // those of the thing that took its old place, so typing overwrote the wrong one. Fix: such a thing's words are the thing itself and move with it.
  assert.equal(followTextField("values.1", "values.1", "values.5"), "values.5");
  assert.equal(followTextField("nodes.1.label", "nodes.1", "nodes.3"), "nodes.3.label");
  assert.equal(followTextField("periods.0.values.a", "items.1", "items.2"), "periods.0.values.a", "a text of another part of the content keeps its place");
  assert.equal(followTextField("values.12", "values.1", "values.5"), "values.12", "another place that starts with the same figures");
  assert.equal(followTextField(undefined, "nodes.1", "nodes.3"), "");
});

test("the bar names a picked photo and a picked number in words a person reads defect", () => {
  // Defect: the bar called a photo "resource:picture-9bd8374238298542.jpg" and a record's year "This item".
  // Fix: a photo is called by its box ("The photo") or its item's name, a number by its item's name, else by its box and itself.
  const photo = {type: "string", title: "The photo", prefix_choices: [{value: "resource:"}]};
  const schema = {properties: {src: photo, born: {type: "integer", title: "Born"},
                               frames: {type: "array", shown_text: "id", items: {properties: {id: {type: "string"}, src: {...photo, title: "The picture"}}}},
                               records: {type: "array", items: {properties: {title: {type: "string"}, year: {type: "integer", title: "Year"}}}}}};
  const scene = {data: {src: "resource:a.jpg", born: 1931, frames: [{id: "captain", src: "resource:b.jpg"}],
                        records: [{title: "Morning Light", year: 1977}, {year: 1980}]},
                 animations: [{events: [{action: "matrix", targets: [1.75, 1]}]}]};
  const nameOf = (field, textField) => sayPickedName(schema, scene, field, textField);
  assert.equal(nameOf("src", "src"), "The photo");
  assert.equal(nameOf("frames.0", "frames.0.src"), "captain");
  assert.equal(nameOf("born", "born"), "Born 1931");
  assert.equal(nameOf("records.0", "records.0.year"), "Morning Light");
  assert.equal(nameOf("records.1", "records.1.year"), "Year 1980");
  assert.equal(nameOf("records.0", "records.0.title"), "Morning Light");
  assert.equal(nameOf("animations.0.events.0", "animations.0.events.0.targets.0"), "Number 1.75");
  assert.equal(nameOf("records.1", "records.1.title"), "This item");
});

test("the bar says which value of which animation a picked needle shows defect", () => {
  // Defect: a click on a gauge's needle gave a bar that said only "Number 92". Fix: the action's own words name the number.
  const actions = {set: {target_slots: [{title: "Needle value", shown_for: {kind: ["dial"]}}, {title: "Bar", shown_for: {kind: ["bars"]}}, {title: "Bar value", shown_for: {kind: ["bars"]}}]}};
  const sceneOf = (kind, targets) => ({data: {kind}, animations: [{events: []}, {events: [{action: "set", targets}]}]});
  const nameOf = (scene, place) => sayPickedName({}, scene, "animations.1.events.0", `animations.1.events.0.targets.${place}`, actions);
  assert.equal(nameOf(sceneOf("dial", [92]), 0), "Needle value in animation 2: 92");
  assert.equal(sayActionNumber(sceneOf("dial", [92]), "animations.1.events.0.targets.0", actions), "Needle value in animation 2", "the label of its box on the phone, which had none");
  assert.equal(sayActionNumber(sceneOf("dial", [92]), "max", actions), "");
  assert.equal(nameOf(sceneOf("bars", ["gpu", 40]), 1), "Bar value in animation 2: 40");
});

test("the bar names a row of bits, a shell and a library drawing in words a person reads defect", () => {
  // Defect: the bar called a row of bits "100100", an atom's first shell "Number 2" and a library drawing "object:t-rex".
  // Fix: a text held to a pattern is called by its box, a bare number of a list by its place in it, a library drawing by its words.
  const schema = {properties: {bits: {type: "string", title: "The bits", pattern: "^[01]{1,12}$"}, drawing: {type: "string", title: "The drawing"},
                               shells: {type: "array", title: "Electrons on each shell", items: {type: "integer"}}}};
  const scene = {data: {bits: "100100", drawing: "object:t-rex", shells: [2, 8]}, animations: []};
  assert.deepEqual(["bits", "shells.0", "drawing"].map((field) => sayPickedName(schema, scene, field, field)),
                   ["The bits", "Electrons on each shell, number 1", "t-rex"]);
});

test("the words at a path are read, nested lists included", () => {
  assert.equal(readFieldValue(data, "nodes.1.label"), "Stop");
  assert.equal(readFieldValue(data, "centre.children.0.children.0.label"), "Kale");
  assert.equal(readFieldValue(data, "nodes.7.label"), undefined, "a path the data does not hold reads as nothing");
});

test("writing words at a path changes only that value, and leaves the old data as it was", () => {
  const changed = writeFieldValue(data, "centre.children.1.label", "Fruits");
  assert.equal(changed.centre.children[1].label, "Fruits");
  assert.equal(data.centre.children[1].label, "Fruit", "the old data is not changed");
  assert.equal(changed.nodes, data.nodes, "an untouched part is the same object");
});

test("removing the item at a path takes it out of its list; a path that is not a list item removes nothing", () => {
  const changed = removeFieldItem(data, "centre.children.0");
  assert.deepEqual(changed.centre.children.map((child) => child.id), ["fruit"]);
  assert.equal(data.centre.children.length, 2);
  assert.equal(removeFieldItem(data, "centre"), null, "the centre is no list item");
  assert.equal(removeFieldItem(data, "nodes.9"), null, "an item the list does not hold");
});

// The defect: after a stage of a ring or a line of a terminal was pulled to another place, nothing was picked, or the thing that
// took its old place was, so Delete took the wrong one. The fix finds the pulled thing's new place in the data the pull gave.
test("a pulled thing is found again at its new place defect", () => {
  const stages = {stages: [{label: "Sea"}, {label: "Clouds"}, {label: "Rain"}]};
  const pulled = {stages: [{label: "Clouds", note: ""}, {label: "Rain", note: ""}, {label: "Sea", note: ""}]};   // a page fills in defaults
  assert.equal(findMovedField(stages, pulled, "stages.0"), "stages.2");
  const lines = {lines: ["ls", "ls", "pwd"]};
  assert.equal(findMovedField(lines, {lines: ["ls", "pwd", "ls"]}, "lines.1"), "lines.2", "of two equal lines, the one pulled");
  const hung = {centre: {label: "Food", children: [{id: "veg", label: "Vegetables",
                                                    children: [{id: "kale", label: "Kale"}, {id: "fruit", label: "Fruit"}]}]}};
  assert.equal(findMovedField(data, hung, "centre.children.1"), "centre.children.0.children.1", "a branch hung under another");
});

// The defect: a state pulled onto another said "Order changed" while the picture stayed as it was, and a flow made by a drop said
// "Moved Toilet". The fix draws the arrow between two states, and the note says what the drop did.
test("a state pulled onto another gets an arrow to it, and the note names both defect", () => {
  const schema = {properties: {states: {shown_text: "label", joined_by: "transitions"},
                               transitions: {maxItems: 12, items: {required: ["from", "to", "event"], properties: {event: {type: "string"}}}}}};
  const shelf = {states: [{id: "a", label: "On the shelf"}, {id: "b", label: "Lent"}], transitions: []};
  const joined = joinFieldItems(shelf, "states.0", "states.1", schema);
  assert.deepEqual(joined.transitions, [{from: "a", to: "b", event: "New"}], "a move that needs a cause starts with one to type over");
  assert.equal(sayDrop(schema, shelf, joined, "states.0"), "Arrow from On the shelf to Lent added");
  assert.equal(sayDrop(schema, shelf, {...shelf, states: [...shelf.states].reverse()}, "states.0"), "Moved On the shelf");
  assert.equal(sayOrderUnseen({properties: {items: {order_unseen: "The actions decide"}}}, "items.1"), "The actions decide");
  assert.equal(sayOrderUnseen(schema, "states.1"), "");
});

test("a pull that changes nothing names another place only when there is one defect", () => {
  // Defect: the number of a gauge's bar, pulled, said "It stays where it was: let it go on another one to take its place", with no
  // other one there. Fix: a thing that stands alone says how it is changed instead.
  const schema = {properties: {bars: {shown_text: "label"}, rooms: {order_unseen: "The actions decide"}}};
  const one = {bars: [{label: "CPU load"}], caption: "Load"};
  const two = {bars: [{label: "CPU load"}, {label: "Memory"}]};
  assert.equal(sayNothingMoved(schema, one, "animations.1.events.0", false), "This does not move: double-click it to type another");
  assert.equal(sayNothingMoved(schema, one, "caption", false), "Load does not move: double-click it to type another");
  assert.equal(sayNothingMoved(schema, one, "bars.0", false), "CPU load does not move: double-click it to type another");
  assert.equal(sayNothingMoved(schema, two, "bars.0", false), "CPU load stays where it was: let it go on another one to take its place");
  assert.equal(sayNothingMoved(schema, two, "bars.0", true), "CPU load stays where it was: it cannot stand there");
  assert.equal(sayNothingMoved(schema, {rooms: ["a", "b"]}, "rooms.0", false), "Nothing moved. The actions decide");
});

test("the note after a pull of a number says the number, not that a thing moved defect", () => {
  // Defect: a needle pulled to 62 said "Moved it". Fix: a pull that sets numbers names each with its thing, or the number alone.
  const schema = {properties: {slices: {shown_text: "label"}}};
  const pie = {slices: [{label: "Search", value: 52}, {label: "Social", value: 21}]};
  assert.equal(sayPull(schema, pie, pie, "animations.1.events.0", {"animations.1.events.0.targets.0": 62}), "Set to 62");
  assert.equal(sayPull(schema, pie, pie, "slices.0", {"slices.0.value": 60, "slices.1.value": 13}), "Search set to 60, Social set to 13");
  assert.equal(sayPull(schema, pie, pie, "zones.0", {"zones.0.to": 70}), "Set to 70");
  assert.equal(sayPull(schema, pie, pie, "slices.0", {"slices.0.left_value": 11, "slices.0.left_text": "11 of 14"}), "Search set to 11", "the words follow their number");
  assert.equal(sayPull(schema, pie, pie, "start", {start: "07:00"}), "Set to 07:00");
  assert.equal(sayPull(schema, pie, pie, "slices.0", {"slices.0.pulled_out": true}), "Moved Search");
  assert.equal(sayPull(schema, pie, pie, "slices.0", {"animations.1.events.0.targets.1": "repair"}), "Moved Search in animation 2", "a stop's name is no number, and the move belongs to that animation");
});

test("a thing with no words is named by its picture in the note", () => {
  const scene = {objects: [{id: "a", src: "photo:barista"}, {id: "b", src: "resource:IMG_1.png"}]};
  const moved = {objects: scene.objects.map((object) => ({...object, x: 9}))};
  assert.equal(sayDrop({properties: {}}, scene, moved, "objects.0"), "Moved barista");
  assert.equal(sayDrop({properties: {}}, scene, moved, "objects.1"), "Moved it");
  const ramps = {properties: {ramps: {title: "Ramps", type: "array"}}};
  assert.equal(sayDrop(ramps, {ramps: [{x: 1}]}, {ramps: [{x: 2}]}, "ramps.0"), "Moved Ramps, number 1");
  assert.equal(sayPickedName(ramps, {data: {ramps: [{x: 1}]}}, "ramps.0", ""), "Ramps, number 1");
  assert.equal(sayPickedName(ramps, {data: {}, animations: [{events: [{action: "matrix", text: "Lean"}]}]}, "animations.0.events.0", ""), "Lean");
});

test("a pull that changes a thing's own values leaves it at its place", () => {
  const tasks = {tasks: [{label: "Plan", start: 0}, {label: "Build", start: 2}]};
  assert.equal(findMovedField(tasks, {tasks: [{label: "Plan", start: 1}, {label: "Build", start: 2}]}, "tasks.0"), "tasks.0");
  assert.equal(findMovedField(data, {...data, nodes: [{id: "a", label: "Start", x: 4}, data.nodes[1]]}, "nodes.0"), "nodes.0");
  assert.equal(findMovedField(data, data, "animations.1.events.0"), "animations.1.events.0", "a point of a step is no place in the data");
});

test("a picked photo, or a thing that has one, offers another picture for it defect", () => {
  // Defect: a photo picked on the picture could be changed only in the form, whose box for it stood far down or under "More settings".
  // Fix: the bar names the picture box of the picked thing: the photo itself, or the one its item holds.
  const photo = {type: "string", prefix_choices: [{value: "resource:"}]};
  const schema = {properties: {src: photo, title: {type: "string"},
                               cans: {type: "array", items: {properties: {name: {type: "string"}, photo}}},
                               games: {type: "array", items: {properties: {name: {type: "string"}, src: {...photo, media: "recording"}}}},
                               footage: {type: "array", items: {properties: {kind: {enum: ["clip", "photo"]}, src: {...photo, media: "recording", takes_pictures: true, sets_kind: {field: "kind", recording: "clip", picture: "photo"}}}}},
                               moves: {type: "array", items: {properties: {kind: {enum: ["walk", "think"]}, src: {...photo, shown_for: {kind: ["think"]}}}}}}};
  const content = {src: "resource:a.jpg", title: "Rome", cans: [{name: "Alfred", photo: "resource:b.jpg"}, {name: "Harry"}], games: [{name: "Pong", src: "resource:c.mp4"}],
                   footage: [{kind: "clip", src: "resource:c.mp4"}], moves: [{kind: "walk"}, {kind: "think"}]};
  const say = (field, textField) => {
    const box = findPictureBox(schema, content, field, textField);
    return box && [box.path, box.words];
  };
  assert.deepEqual(say("src", "src"), ["src", "Change picture"]);
  assert.deepEqual(say("cans.0", "cans.0.name"), ["cans.0.photo", "Change picture"]);
  assert.deepEqual(say("cans.1", "cans.1.name"), ["cans.1.photo", "Add picture"]);
  assert.deepEqual(say("games.0", "games.0.src"), ["games.0.src", "Change recording"]);
  assert.deepEqual(say("moves.1", ""), ["moves.1.src", "Add picture"]);
  assert.equal(say("moves.0", ""), null, "a walk has no picture");
  assert.equal(say("title", "title"), null);
  assert.equal(say("animations.0.events.0", "animations.0.events.0.text"), null);
  // the new file goes into the box, and a photo in place of a clip makes the thing a photo
  assert.equal(writePicture(schema, content, "cans.1.photo", "resource:d.jpg").cans[1].photo, "resource:d.jpg");
  assert.deepEqual(writePicture(schema, content, "footage.0.src", "resource:d.jpg").footage[0], {kind: "photo", src: "resource:d.jpg"});
});

test("a photo put into a clip's place from the picture leaves no setting of a clip behind defect", () => {
  // Defect: "Change clip or photo" in the bar kept the clip's start second on the photo, or the photo's camera move on the clip, and the scene stopped being drawn.
  // Fix: the bar takes the boxes of the other kind away with the kind, as the form does.
  const contract = JSON.parse(readFileSync(new URL("../../renderer_web/templates/footage_mix.contract.json", import.meta.url), "utf8"));
  const content = contract.example.data;
  const toPhoto = writePicture(contract.data_schema, content, "footage.0.src", "resource:d.jpg").footage[0];
  assert.deepEqual(toPhoto, {id: "first-clip", kind: "photo", src: "resource:d.jpg"});
  const toClip = writePicture(contract.data_schema, content, "footage.1.src", "resource:e.mp4").footage[1];
  assert.deepEqual(toClip, {id: "region", kind: "clip", src: "resource:e.mp4"});
  const sameKind = writePicture(contract.data_schema, content, "footage.2.src", "resource:f.mp4").footage[2];
  assert.deepEqual(sameKind, {...content.footage[2], src: "resource:f.mp4"}, "another clip keeps the clip's settings");
});

// A point a step of the animations names ("At x" of a function plot's trace) is marked "animations.1.events.0": it is read
// and written in the scene's animations, never in its data.
const scene = {data: {curves: [{formula: "x^2"}]}, animations: [{events: [{action: "draw"}]}, {events: [{action: "trace", at_x: 2}]}]};

test("a path that starts with animations reads and writes the scene's animation steps, others its data", () => {
  assert.equal(readScenePath(scene, "animations.1.events.0.at_x"), 2);
  assert.equal(readScenePath(scene, "curves.0.formula"), "x^2");
  const moved = writeScenePaths(scene, {"animations.1.events.0.at_x": 3, "curves.0.formula": "x^3"});
  assert.equal(moved.animations[1].events[0].at_x, 3);
  assert.equal(moved.data.curves[0].formula, "x^3");
  assert.equal(scene.animations[1].events[0].at_x, 2, "the old scene stays as it was");
  assert.equal(writeScenePaths(scene, {"curves.0.formula": "x"}).animations, scene.animations, "the steps stay the same when only data moves");
});
