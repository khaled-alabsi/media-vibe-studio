// What the bar over the picture adds besides a neighbour, and what stays joined when a thing goes: a point inside a card, a side path under a
// step, a box in the middle of an arrow, the boxes round a removed one.
// Run: node --test studio/tests/bar_adds.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {addBeside, addUnder, findItemMark, findListLimits, findNamePath, findUnderButton, isNamedByItsWords, listPickedChoices, removeFieldItem, sayPickedName, sayPullHint} from "../web/src/field_pick.js";
import {changeSceneContent, collectTargetChoices, sayLostActions} from "../web/src/project_model.js";
import {findComingIn} from "../web/src/thing_actions.js";

function readEntry(name) {
  const contract = JSON.parse(readFileSync(new URL(`../../renderer_web/templates/${name}.contract.json`, import.meta.url), "utf8"));
  return {name, example: contract.example, dataSchema: contract.data_schema, actions: contract.actions, ids: contract.ids};
}

const makeScene = (entry, eventLists, data = entry.example.data) => ({id: "scene-1", title: "T", template: entry.name, data,
                                                                      animations: eventLists.map((events) => ({words: "", mood: "calm", events}))});
const targetsOf = (scene) => scene.animations.map((animation) => animation.events.map((event) => event.targets));

const breakdown = readEntry("breakdown");
const venn = readEntry("venn");
const processPath = readEntry("process_path");
const flowchart = readEntry("flowchart");
const stateMachine = readEntry("state_machine");

test("a thing is known by its own words, never by a name the person did not type defect", () => {
  // Defect: every item asked for a "Name to refer to it", and an action showed "app" for the box that reads "Build an app".
  // Fix: the form leaves that box out while the item has words, and a single thing's words name it in the actions too.
  const data = breakdown.example.data;
  assert.equal(isNamedByItsWords(breakdown.dataSchema, data, "parts.0"), true);
  assert.equal(isNamedByItsWords(breakdown.dataSchema, data, "whole"), true);
  assert.equal(isNamedByItsWords(breakdown.dataSchema, {...data, whole: {id: "app", title: " "}}, "whole"), false, "with no words the name is all there is");
  const geometry = readEntry("geometry");
  assert.equal(isNamedByItsWords(geometry.dataSchema, geometry.example.data, "points.0"), false, "a point's name is what is drawn");
  const whole = collectTargetChoices(breakdown, data).find((choice) => choice.id === data.whole.id);
  assert.equal(whole.label, data.whole.title);
});

test("the line under the picture says what a pull of the picked thing does defect", () => {
  // Defect: nothing on the page said that a box pulled onto another one draws an arrow, or that a card pulled onto another takes its place.
  const hintOf = (entry, path, isMovable = false) => sayPullHint(entry.dataSchema, entry.example.data, path, isMovable);
  assert.equal(hintOf(flowchart, "nodes.0"), "Pull it onto another one to draw an arrow there.");
  assert.equal(hintOf(breakdown, "parts.0"), "Pull it onto another one to take its place.");
  assert.equal(hintOf(breakdown, "whole"), "", "a thing that stands alone cannot be pulled");
  assert.equal(hintOf(flowchart, "edges.0"), "", "an arrow stands where its two boxes are");
  assert.equal(hintOf(processPath, "branches.0", true), "Pull it onto another step to let it leave from there.", "the tool's own words");
  assert.equal(hintOf(venn, "items.0", true), "Pull it into the part of the circles it belongs to.");
  assert.equal(hintOf(readEntry("gauge"), "bars.0", true), "Pull it to move it.");
});

test("the line under a picked recording says that a pull makes a place, and the place made is ready for its words defect", () => {
  // Defect: a place on a recording could be made in the form only, and the line under the picture said nothing of it. Fix: the recording has its own hint.
  const recording = readEntry("screen_recording");
  assert.equal(sayPullHint(recording.dataSchema, recording.example.data, "src", true), "Pull a frame over the recording to point at a place.");
  assert.equal(sayPullHint(recording.dataSchema, recording.example.data, "marks.0", true), "Pull it to move it.");
  assert.equal(sayPullHint(recording.dataSchema, recording.example.data, "texts.0", true), "Pull it to another corner, an edge or the middle.");
  assert.equal(findNamePath(recording.dataSchema, "marks.2"), "marks.2.label");
  assert.equal(findNamePath(recording.dataSchema, "crop"), "", "a thing with no words of its own");
});

test("a card's point and the whole's part are added from the bar defect", () => {
  // Defect: the small points of a card and the parts of the whole could only be added in the form.
  // Fix: a list says what is added inside its items (`adds_inside`), and the bar has a button for it.
  const {dataSchema, example} = breakdown;
  assert.deepEqual(findUnderButton(dataSchema, example.data, "parts.1"), {words: "Add a point", isFull: false});
  assert.deepEqual(findUnderButton(dataSchema, example.data, "whole"), {words: "Add a part", isFull: false});
  const pointed = addUnder(example.data, "parts.1", "title", dataSchema);
  assert.deepEqual(pointed.data.parts[1].points, ["New"]);
  assert.deepEqual([pointed.field, pointed.textField], ["parts.1.points.0", "parts.1.points.0"], "the new words are picked, to be typed over");
  assert.deepEqual(addUnder(pointed.data, "parts.1", "title", dataSchema).data.parts[1].points, ["New", "New 2"]);
  const full = {...example.data, parts: [{id: "a", title: "A", points: ["1", "2", "3"]}, {id: "b", title: "B"}]};
  assert.equal(findUnderButton(dataSchema, full, "parts.0").isFull, true);
  const parted = addUnder(example.data, "whole", "title", dataSchema);
  assert.deepEqual([parted.field, parted.textField, parted.data.parts.length], ["parts.3", "parts.3.title", 4]);
  assert.equal(parted.data.parts[3].title, "New");
});

test("a thing of a circle and a side path of a step belong to what was picked defect", () => {
  // Defect: a circle with no thing in it, and a step with no side path, could get their first one in the form only.
  const thing = addUnder(venn.example.data, "sets.1", "name", venn.dataSchema);
  assert.deepEqual([thing.data.items[3].text, thing.data.items[3].in, thing.textField], ["New", ["dogs"], "items.3.text"]);
  const {branches: dropped, ...bare} = processPath.example.data;
  const path = addUnder(bare, "steps.2", "title", processPath.dataSchema);
  assert.deepEqual([path.data.branches.length, path.data.branches[0].from, path.data.branches[0].title, path.field], [1, "order", "New", "branches.0"]);
  assert.deepEqual(findUnderButton(processPath.dataSchema, bare, "steps.2"), {words: "Add a side path", isFull: false});
  assert.equal(findUnderButton(processPath.dataSchema, processPath.example.data, "branches.0"), null);
});

test("a circle taken away takes the things that were in it alone, and the note names them defect", () => {
  // Defect: a thing left in no circle was refused by the program, and the picture stopped.
  // Fix: a thing whose needed list of circles is empty goes with the last of them; one that is in another circle too stays there.
  const three = {...venn.example.data, sets: [...venn.example.data.sets, {id: "fish", name: "Fish"}]};
  const scene = makeScene(venn, [[{action: "show", targets: []}], [{action: "place", targets: []}]], three);
  const changed = changeSceneContent(venn, scene, removeFieldItem(three, "sets.0", venn.dataSchema), {isRemoval: true});
  assert.deepEqual(changed.data.items.map(({id, in: circleList}) => [id, circleList]), [["bark", ["dogs"]], ["pets", ["dogs"]]]);
  assert.match(sayLostActions({scenes: [scene]}, {scenes: [changed]}, [venn]), /Gone with it: "Purr"/);
});

test("the boxes round a removed one are joined, in the content and in the actions defect", () => {
  // Defect: the diamond of a flowchart taken away left its boxes in pieces with no arrow between them.
  // Fix: each box before it leads to each box after it (`rejoins`), the new arrows come in where the old ones out of it did, and the note says so.
  const {data} = flowchart.example;
  const scene = makeScene(flowchart, [
    [{action: "show", targets: ["start", "start->check", "check"]}],
    [{action: "show", targets: ["check->session", "session", "check->retry", "retry", "retry->start"]}],
    [{action: "send", targets: ["start->check", "check->session"]}],
  ]);
  const changed = changeSceneContent(flowchart, scene, removeFieldItem(data, "nodes.1", flowchart.dataSchema), {isRemoval: true});
  assert.deepEqual(changed.data.edges, [{from: "start", to: "session"}, {from: "start", to: "retry"}, {from: "retry", to: "start"}]);
  assert.deepEqual(targetsOf(changed), [[["start"]], [["start->session", "session", "start->retry", "retry", "retry->start"]], [["start->session"]]]);
  assert.match(sayLostActions({scenes: [scene]}, {scenes: [changed]}, [flowchart]), /“User submits form” now leads to “Create session” and “Show error”/);
});

test("a removed box joins nothing twice, nor a box to itself", () => {
  const data = {nodes: ["a", "x", "b"].map((id) => ({id, label: id})), edges: [{from: "a", to: "x"}, {from: "x", to: "a"}, {from: "x", to: "b"}, {from: "a", to: "b", label: "ok"}]};
  const changed = changeSceneContent(flowchart, makeScene(flowchart, [[{action: "show", targets: []}]], data), removeFieldItem(data, "nodes.1", flowchart.dataSchema), {isRemoval: true});
  assert.deepEqual(changed.data.edges, [{from: "a", to: "b", label: "ok"}]);
});

test("Add on an arrow puts a box into its middle defect", () => {
  // Defect: Add with an arrow picked made another arrow between two boxes nobody chose.
  // Fix: the new box stands in the picked arrow (`adds_between`); the first half keeps the arrow's word and colour.
  const {data} = flowchart.example;
  const made = addBeside(data, "edges.1", "label", flowchart.dataSchema);
  const newId = made.data.nodes[2].id;
  assert.deepEqual([made.data.nodes.length, made.data.nodes[2].label, made.field, made.textField], [5, "New", "nodes.2", "nodes.2.label"]);
  assert.deepEqual(made.data.edges.slice(1, 3), [{from: "check", to: newId, label: "yes", colour: "success"}, {from: newId, to: "session"}]);
  const scene = makeScene(flowchart, [[{action: "show", targets: ["start", "start->check", "check"]}], [{action: "show", targets: ["check->session", "session"]}],
                                      [{action: "send", targets: ["start->check", "check->session"]}]]);
  assert.deepEqual(targetsOf(changeSceneContent(flowchart, scene, made.data)), [
    [["start", "start->check", "check"]], [[`check->${newId}`, newId, `${newId}->session`, "session"]], [["start->check", `check->${newId}`, `${newId}->session`]]]);
});

test("an arrow takes no box when the boxes or the arrows are full", () => {
  const nodes = Array.from({length: 10}, (_, place) => ({id: `n${place}`, label: `N${place}`}));
  const data = {nodes, edges: [{from: "n0", to: "n1"}]};
  assert.equal(findListLimits(flowchart.dataSchema, data, "edges.0").isFull, true);
  assert.equal(findListLimits(flowchart.dataSchema, flowchart.example.data, "edges.0").isFull, false);
});

test("the bar's Add says why a link takes no second one, and a thing alone in its list has no move defect", () => {
  // Defect: with the only two devices joined, Add on their link looked usable, did nothing and said nothing; two greyed move buttons stood beside it.
  // Fix: the bar and the form ask one rule why a list takes no more (`sayWhyFull`), and one thing alone is offered no move.
  const devices = readEntry("isometric");
  const {data} = devices.example;
  const linked = findListLimits(devices.dataSchema, data, "links.0");
  assert.deepEqual([linked.isFull, linked.whyFull], [true, "every two are joined"]);
  assert.notEqual(linked.orderUnseen, "");
  const third = {...data.tiles[0], id: "third", label: "Phone", column: 0, row: 3};
  assert.equal(findListLimits(devices.dataSchema, {...data, tiles: [...data.tiles, third]}, "links.0").isFull, false);
  const nodes = Array.from({length: 10}, (_, place) => ({id: `n${place}`, label: `N${place}`}));
  assert.equal(findListLimits(flowchart.dataSchema, {nodes, edges: [{from: "n0", to: "n1"}]}, "nodes.0").whyFull, "list full");
});

test("a state added after the end is the end, and the old one no longer defect", () => {
  // Defect: Add on the end state copied its double border, so the chart had two ends, one with an arrow out of it.
  // Fix: the mark of the end passes on to the state added after it (`passes_on`); the mark of the start stays where it is.
  const {data} = stateMachine.example;
  const after = addBeside(data, "states.2", "label", stateMachine.dataSchema);
  assert.deepEqual(after.data.states.map(({kind}) => kind), ["start", undefined, undefined, "end"]);
  assert.equal(after.data.states[2].style, "success", "its colour stays with it");
  assert.deepEqual(addBeside(data, "states.0", "label", stateMachine.dataSchema).data.states.map(({kind}) => kind), ["start", undefined, undefined, "end"]);
});

test("the bar offers every box a list names, a shape and a colour defect", () => {
  // Defect: the shape and the colour of a flowchart's box were only in the form, far from the picture.
  const choiceList = listPickedChoices(flowchart.dataSchema, flowchart.example.data, "nodes.1");
  assert.deepEqual(choiceList.map(({path, value}) => [path, value]), [["nodes.1.shape", "decision"], ["nodes.1.style", ""]]);
  assert.deepEqual(listPickedChoices(flowchart.dataSchema, flowchart.example.data, "nodes.2")[0].value, "step", "a box with no shape written is the tool's usual one");
  assert.deepEqual(listPickedChoices(processPath.dataSchema, processPath.example.data, "branches.0").map(({path}) => path), ["branches.0.kind"]);
  assert.deepEqual(listPickedChoices(breakdown.dataSchema, breakdown.example.data, "parts.0").map(({path}) => path), ["parts.0.style"]);
});

test("a move is offered only where the picture shows it, and sideways only where the things stand side by side defect", () => {
  // Defect: "Move earlier" on a box of a chart, a state or a node changed nothing on the picture, and the cards beside each other moved "up" and "down".
  // Fix: only the arrows out of one box have an order that is seen (`order_among`), and cards in a row move left and right in a wide frame.
  const {dataSchema, example} = flowchart;
  assert.notEqual(findListLimits(dataSchema, example.data, "nodes.1").orderUnseen, "");
  assert.deepEqual([1, 2].map((place) => {
    const {isFirst, isLast, backPlace, onPlace, orderUnseen} = findListLimits(dataSchema, example.data, `edges.${place}`);
    return {isFirst, isLast, backPlace, onPlace, orderUnseen};
  }), [{isFirst: true, isLast: false, backPlace: undefined, onPlace: 2, orderUnseen: ""}, {isFirst: false, isLast: true, backPlace: 1, onPlace: undefined, orderUnseen: ""}]);
  assert.notEqual(findListLimits(dataSchema, example.data, "edges.0").orderUnseen, "", "the only arrow out of its box has no other to change places with");
  assert.equal(findListLimits(breakdown.dataSchema, breakdown.example.data, "parts.0", [1920, 1080]).isAcross, true);
  assert.equal(findListLimits(breakdown.dataSchema, breakdown.example.data, "parts.0", [1080, 1920]).isAcross, false);
});

test("the start of a search is set on the picture, and an arrow is named by its two ends defect", () => {
  // Defect: where a search starts was only in the form; a picked arrow with no word was called "Arrows between boxes, number 1".
  const graph = readEntry("graph_walk");
  assert.deepEqual(findItemMark(graph.dataSchema, graph.example.data, "nodes.1"), {key: "start", value: "b", title: "Search starts at", words: "Start the search here", isMarked: false});
  assert.equal(findItemMark(graph.dataSchema, graph.example.data, "nodes.0").isMarked, true);
  assert.equal(findItemMark(graph.dataSchema, graph.example.data, "edges.0"), null);
  const scene = {data: flowchart.example.data, animations: []};
  assert.equal(sayPickedName(flowchart.dataSchema, scene, "edges.0", "edges.0.label"), "User submits form → Password correct?");
  assert.equal(sayPickedName(flowchart.dataSchema, scene, "edges.1", "edges.1.label"), "yes");
});

test("the bar says since when a thing is there, and moves it from there to another animation defect", () => {
  // Defect: "In animation 3" stood on a box that is there since animation 1, and the box could be moved to another animation only from animation 1.
  const scene = makeScene(flowchart, [[{action: "show", targets: ["start", "check"]}], [{action: "show", targets: ["session"]}], []]);
  assert.deepEqual(findComingIn(flowchart, scene, "nodes.1"), {action: "show", place: 0, placeList: [1, 2]});
  assert.deepEqual(findComingIn(flowchart, scene, "nodes.2"), {action: "show", place: 1, placeList: [0, 2]});
  assert.equal(findComingIn(flowchart, scene, "nodes.3"), null, "no action brings it in");
  const together = makeScene(venn, [[{action: "show", targets: []}], []]);
  assert.deepEqual(findComingIn(venn, together, "sets.0"), {action: "show", place: 0, placeList: []}, "an action for all of them moves none alone");
});

test("a card and a circle keep their colour when the order changes defect", () => {
  // Defect: the colour belonged to the place in the list, so a moved card and a moved circle changed colour.
  const reorder = (entry, listKey) => {
    const {data} = entry.example;
    const [first, second, ...rest] = data[listKey];
    return changeSceneContent(entry, makeScene(entry, [[]]), {...data, [listKey]: [second, first, ...rest]}).data[listKey].map(({style}) => style);
  };
  assert.deepEqual(reorder(breakdown, "parts").slice(0, 2), ["primary", "success"]);
  assert.deepEqual(reorder(venn, "sets"), ["warning", "secondary"]);
});
