// The schedule and the task board changed from the picture: tasks that wait on a changed one follow it, the timeline grows, a task keeps its colour, and a
// column takes a new card.
// Run: node --test studio/tests/schedule_and_board.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {addBeside, addUnder, findListLimits, findUnderButton, listPickedChoices, moveFieldItem, writePickedChoice} from "../web/src/field_pick.js";
import {removeStep, sayStep} from "../web/src/picked_step.js";
import {changeSceneContent} from "../web/src/project_model.js";
import {settleSchedule} from "../web/src/schedule_follow.js";
import {isOverFit} from "../web/src/schema_rules.js";

function readEntry(name) {
  const contract = JSON.parse(readFileSync(new URL(`../../renderer_web/templates/${name}.contract.json`, import.meta.url), "utf8"));
  return {name, example: contract.example, dataSchema: contract.data_schema, actions: contract.actions, ids: contract.ids};
}

const gantt = readEntry("gantt");
const board = readEntry("board_mock");
const makeScene = (entry, data, ...eventLists) => ({id: "scene-1", title: "T", template: entry.name, data, animations: eventLists.map((events) => ({words: "said", events}))});
const PLAN = {span: 10, unit: "day", tasks: [{id: "plan", name: "Plan", start: 0, length: 2}, {id: "build", name: "Build", start: 2, length: 5, after: ["plan"]},
                                             {id: "ship", name: "Ship", start: 7, length: 1, after: ["build"]}, {id: "docs", name: "Docs", start: 0, length: 3}]};
const planScene = makeScene(gantt, PLAN, [{action: "show"}, {action: "grow"}], [{action: "delay", targets: ["build", 1]}]);
const changeTask = (scene, place, change) => ({...scene, data: {...scene.data, tasks: scene.data.tasks.map((task, at) => (at === place ? {...task, ...change} : task))}});
const startsOf = (scene) => scene.data.tasks.map(({start}) => start);

test("the tasks that wait on a longer one move along, and the timeline grows for the late run defect", () => {
  // Defect: Build made longer ran past Ship, which waits for it, and one day more stopped the scene, since the late run then left the timeline.
  // Fix: Ship starts when Build ends, the timeline holds the late run too, and the note says all of it.
  const {scene, label} = settleSchedule(gantt, planScene, changeTask(planScene, 1, {length: 7}), "tasks.1");
  assert.deepEqual(startsOf(scene), [0, 2, 9, 0]);
  assert.equal(scene.data.span, 11, "Ship ends on day 10, and one day later in the late run");
  assert.equal(label, "Build ends on day 9. Ship moves along. The timeline now ends on day 11");
});

test("a task moved to a free place moves nothing else defect", () => {
  // Defect and fix: as above; what does not wait on the moved task, or still has room, stays.
  const {scene, label} = settleSchedule(gantt, planScene, changeTask(planScene, 3, {start: 4}), "tasks.3");
  assert.deepEqual([startsOf(scene), scene.data.span], [[0, 2, 7, 4], 10]);
  assert.equal(label, "Docs starts on day 4");
  const shorter = settleSchedule(gantt, planScene, changeTask(planScene, 1, {length: 3}), "tasks.1").scene;
  assert.deepEqual(startsOf(shorter), [0, 2, 7, 0], "a shorter task pulls nothing back");
});

test("a task never starts before the one it waits for ends defect", () => {
  // Defect: Ship could be pulled to the first day, before the task it waits for. Fix: it stops where that one ends, and the note says why.
  const {scene, label} = settleSchedule(gantt, planScene, changeTask(planScene, 2, {start: 1}), "tasks.2");
  assert.deepEqual(startsOf(scene), [0, 2, 7, 0]);
  assert.equal(label, "Ship waits for Build, which ends on day 7");
});

test("tasks that wait for each other in a circle do not hang the page", () => {
  const circle = changeTask(planScene, 0, {after: ["ship"]});
  assert.equal(settleSchedule(gantt, circle, changeTask(circle, 1, {length: 6}), "tasks.1").scene.data.tasks.length, 4);
});

test("a tool with no schedule is left as it is", () => {
  const scene = makeScene(board, board.example.data, []);
  assert.deepEqual(settleSchedule(board, scene, scene, "columns.0"), {scene, label: ""});
});

test("a new task starts where the picked one ends defect", () => {
  // Defect: Add put the new task on the same days as the picked one. Fix: it starts at that one's end.
  const made = addBeside(PLAN, "tasks.1", "name", gantt.dataSchema);
  const {scene} = settleSchedule(gantt, planScene, changeSceneContent(gantt, planScene, made.data), made.field, {isNew: true});
  assert.equal(scene.data.tasks[2].start, 7);
  assert.equal(scene.data.tasks[2].after, undefined, "it waits for nothing until the person says so");
});

test("what a task waits for is chosen in the bar defect", () => {
  // Defect: the arrows were set in the form only. Fix: "Waits for" lists the other tasks, each ticked or not, without those that wait for this one.
  const choice = listPickedChoices(gantt.dataSchema, PLAN, "tasks.3").find(({path}) => path === "tasks.3.after");
  assert.equal(choice.isMany, true);
  assert.deepEqual([choice.title, choice.value, choice.optionList.map(({label}) => label)], ["Waits for", [], ["Plan", "Build", "Ship"]]);
  const written = writePickedChoice(PLAN, choice, "build");
  assert.deepEqual(written.tasks[3].after, ["build"]);
  const again = listPickedChoices(gantt.dataSchema, written, "tasks.3").find(({path}) => path === "tasks.3.after");
  assert.equal("after" in writePickedChoice(written, again, "build").tasks[3], false, "a second press takes it off");
  const first = listPickedChoices(gantt.dataSchema, PLAN, "tasks.0").find(({path}) => path === "tasks.0.after");
  assert.deepEqual(first.optionList.map(({label}) => label), ["Docs"], "Build and Ship wait for Plan");
  const {scene, label} = settleSchedule(gantt, planScene, {...planScene, data: written}, "tasks.3");
  assert.deepEqual(startsOf(scene), [0, 2, 7, 7], "it starts when the one it waits for ends");
  assert.equal(label, "Docs starts on day 7. The timeline now ends on day 11", "the late run of Build now makes Docs late too");
});

test("a task keeps its colour in another place defect", () => {
  // Defect: the bars were coloured by their rows, so a moved or removed task changed the colours of others. Fix: each keeps the colour it was drawn in.
  const moved = changeSceneContent(gantt, planScene, moveFieldItem(PLAN, "tasks.0", "tasks.1", gantt.dataSchema)).data.tasks;
  assert.deepEqual(moved.map(({id, colour}) => [id, colour]), [["build", "success"], ["plan", "secondary"], ["ship", "warning"], ["docs", "primary"]]);
});

test("a task that starts too late marks the box of its start too defect", () => {
  // Defect: 12 typed as the start of a one-day task turned only the length red. Fix: both boxes make the task run past the timeline, so both are marked.
  const box = gantt.dataSchema.properties.tasks.items.properties;
  const late = {id: "ship", start: 12, length: 1};
  assert.equal(isOverFit(box.start, 12, late, PLAN), true);
  assert.equal(isOverFit(box.start, 3, {...late, start: 3}, PLAN), false);
});

test("the today line and the done part are picked with their actions defect", () => {
  // Defect: both were set in the form only. Fix: each is a thing of its action, with a name and a bin.
  const scene = makeScene(gantt, PLAN, [{action: "show"}], [{action: "today", targets: [4]}, {action: "progress", targets: ["build", 0.4]}]);
  assert.equal(sayStep(gantt.dataSchema, scene, "animations.1.events.0", gantt.actions), "The today line");
  assert.equal(sayStep(gantt.dataSchema, scene, "animations.1.events.1", gantt.actions), "Done part of Build");
  assert.deepEqual(removeStep(scene, "animations.1.events.0", gantt.actions).animations[1].events, [{action: "progress", targets: ["build", 0.4]}]);
});

test("a column takes a new card from the bar, and moves left and right defect", () => {
  // Defect: Add on a column added a column, so an empty one got its first card in the form only; columns moved "earlier" and "later".
  // Fix: "Add a card" beside "Add", and left and right.
  const data = board.example.data;
  assert.deepEqual(findUnderButton(board.dataSchema, data, "columns.1"), {words: "Add a card", isFull: false});
  const made = addUnder(data, "columns.1", "title", board.dataSchema);
  assert.equal(made.field, "columns.1.cards.0");
  assert.equal(made.textField, "columns.1.cards.0.title");
  assert.equal(made.data.columns[1].cards[0].title, "New");
  const scene = makeScene(board, data, board.example.events.filter(({animation}) => animation === 1).map(({animation, ...event}) => event));
  const shown = changeSceneContent(board, scene, made.data).animations[0].events[0].targets;
  assert.equal(shown.includes(made.data.columns[1].cards[0].id), true, "the new card comes in with the others");
  assert.equal(findListLimits(board.dataSchema, data, "columns.1", [1920, 1080]).isAcross, true);
  assert.equal(findListLimits(gantt.dataSchema, PLAN, "tasks.1").isDownwards, true, "a schedule's rows move up and down");
});

test("a card without a small line offers one defect", () => {
  // Defect: the small line of a card was a box of the form only. Fix: a card without one offers it.
  const data = {columns: [{id: "a", title: "A", cards: [{id: "c", title: "Card"}]}, {id: "b", title: "B"}]};
  assert.equal(findUnderButton(board.dataSchema, data, "columns.0.cards.0").words, "Add a small line");
  assert.equal(addUnder(data, "columns.0.cards.0", "title", board.dataSchema).data.columns[0].cards[0].note, "New");
});

test("the note on the board is picked with its action defect", () => {
  // Defect: a click on the note did nothing. Fix: it is a thing of its action, with a name and a bin.
  const scene = makeScene(board, board.example.data, [{action: "note", targets: ["ok"], text: "Here"}]);
  assert.equal(sayStep(board.dataSchema, scene, "animations.0.events.0", board.actions), "Note on Approved");
});
