// Times written as minutes and seconds (a countdown, a stopwatch), each kind of clock with its own times, the example's words left in the actions, and a list
// whose things follow one another (the commits of a git history).
// Run: node --test studio/tests/times_and_commits.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {addBeside, findListLimits, listPickedChoices, moveFieldItem, readNumberOrWord, removeFieldItem, sayActionNumber, sayPickedName, sayPull, sayPullHint, sayWhyStuck, writePickedChoice} from "../web/src/field_pick.js";
import {isTimeBox, readTime, sayTime} from "../web/src/clock_times.js";
import {listFollowedIds, listShownFollowed, listUnfollowable} from "../web/src/followed_items.js";
import {listExampleWordsLeft} from "../web/src/experience_model.js";
import {applyMatchingRules} from "../web/src/schema_rules.js";
import {sayStep} from "../web/src/picked_step.js";
import {writeTyped} from "../web/src/picture_typing.js";
import * as model from "../web/src/project_model.js";

function readEntry(name) {
  const contract = JSON.parse(readFileSync(new URL(`../../renderer_web/templates/${name}.contract.json`, import.meta.url), "utf8"));
  return {name, example: contract.example, dataSchema: contract.data_schema, actions: contract.actions, ids: contract.ids};
}

const clock = readEntry("clock");
const git = readEntry("git_history");
const makeScene = (data, ...eventLists) => ({id: "scene-1", data, animations: eventLists.map((events) => ({words: "", mood: "calm", events}))});
const history = git.example.data;
const readParents = (data) => Object.fromEntries(listFollowedIds({box: "parents", else_last_of: "branch"}, data.commits));
const changeCommits = (scene, commits) => model.changeSceneContent(git, scene, {...scene.data, commits}).data;

test("a time is typed and shown as minutes and seconds defect", () => {
  // Defect: "5:00" typed in a countdown's box became 500 seconds, and the box said 300 where the picture says 05:00.
  assert.deepEqual([0, 30, 90, 300, 3725, 59.5].map(sayTime), ["00:00", "00:30", "01:30", "05:00", "62:05", "00:59.5"]);
  assert.deepEqual(["5:00", "05:00", "1:30", "0:07", "90", " 90 ", "62:05", "1:02:05", "00:59.5"].map(readTime), [300, 300, 90, 7, 90, 90, 3725, 3725, 59.5]);
  assert.deepEqual(["", "5:", ":", "five", "5:75", "-5", "1:2:3:4"].map(readTime), [null, null, null, null, null, null, null]);
  const startOf = (mode) => applyMatchingRules(clock.dataSchema, {mode}).properties.start;
  assert.deepEqual(["clock", "countdown", "stopwatch"].map((mode) => isTimeBox(startOf(mode))), [false, true, true]);
  const slotOf = (mode) => model.listTargetSlots(clock, "run", {mode, start: 0});
  assert.deepEqual(["clock", "countdown", "stopwatch"].map((mode) => slotOf(mode).map((slot) => [slot.title, isTimeBox(slot)])), [[["Run to", false]], [["Run to", true]], [["Run to", true]]]);
});

test("a time typed on the picture goes into its box, a text that is none is said to be none defect", () => {
  // Defect: the digits of a countdown could not be typed on the picture.
  const writtenList = [];
  const type = (typed) => writeTyped({box: {type: "text", dataset: {takesTime: "yes"}, value: "05:00"}}, typed, {write: (_, text) => writtenList.push(text)});
  assert.deepEqual(["5", "5:", "5:3", "5:30"].map(type), ["", "", "", ""]);
  assert.deepEqual(writtenList, ["5", "5:3", "5:30"]);
  assert.match(type("five"), /“five” is no time.*It stays 05:00/);
  // under a phone's picture "2:15" was saved as a text, which stopped the scene
  const readTyped = (mode) => readNumberOrWord(clock.dataSchema, {data: {mode, start: 30}, animations: []}, "start", clock.actions, "2:15");
  assert.deepEqual(["clock", "countdown"].map(readTyped), ["2:15", undefined]);
});

test("the note of a pull and the name of a picked time say it as the picture does defect", () => {
  // Defect: "Set to 185" stood beside 03:05, over "Pull it to move it".
  const scene = makeScene({mode: "countdown", start: 300}, [{action: "show"}], [{action: "run", targets: [185]}]);
  const say = (box, value) => sayPull(clock.dataSchema, scene.data, scene.data, box, {[box]: value}, clock.actions);
  assert.equal(say("start", 185), "Set to 03:05");
  assert.equal(sayPull(clock.dataSchema, scene.data, scene.data, "animations.1.events.0", {"animations.1.events.0.targets.0": 185}, clock.actions, scene), "Set to 03:05");
  assert.equal(sayPickedName(clock.dataSchema, scene, "animations.1.events.0", "animations.1.events.0.targets.0", clock.actions), "Run to in animation 2: 03:05");
  assert.equal(sayActionNumber(scene, "animations.1.events.0.targets.0", clock.actions), "Run to in animation 2");
  assert.equal(sayPickedName(clock.dataSchema, scene, "start", "start", clock.actions), "Time it starts at 05:00");
  assert.equal(sayPullHint(clock.dataSchema, scene.data, "start", true), "Pull it to set the time.");
  assert.equal(clock.actions.run.pull_hint, "Pull it to set the time.");
});

test("each kind of clock gets its own times back defect", () => {
  // Defect: a clock from 08:00 to 12:30 made a countdown and a clock again ran from 09:00 to 17:00.
  const scene = makeScene({mode: "clock", start: "08:00"}, [{action: "show"}], [{action: "run", targets: ["12:30"]}]);
  const readTimes = ({data, animations}) => [data.start, ...animations.flatMap(({events}) => events).filter(({action}) => action === "run").map(({targets}) => targets[0])];
  const change = (from, mode) => model.changeSceneContent(clock, from, {...from.data, mode});
  const down = change(scene, "countdown");
  assert.deepEqual(readTimes(down), [30, 0]);
  const longer = model.changeSceneContent(clock, down, {...down.data, start: 45});
  const again = change(longer, "clock");
  assert.deepEqual(readTimes(again), ["08:00", "12:30"]);
  assert.deepEqual(readTimes(change(again, "countdown")), [45, 0]);
  const other = makeScene({mode: "countdown", start: 30}, [{action: "show"}], [{action: "run", targets: [0]}]);
  assert.deepEqual(readTimes(change(other, "clock")), ["09:00", "17:00"], "another scene has no times of this one");
});

test("the example's words left in an action are named too, a sign without letters is none defect", () => {
  // Defect: "logged out" stayed in the third animation and the line about the example's words did not name it; a terminal's `$` was named.
  const scene = makeScene({mode: "countdown", start: 20, caption: "the bread is ready"}, [{action: "show"}], [{action: "run", targets: [0]}], [{action: "mark", targets: ["logged out"]}]);
  assert.deepEqual(listExampleWordsLeft(scene, clock), ["logged out"]);
  assert.deepEqual(listExampleWordsLeft({...scene, animations: scene.animations.slice(0, 2)}, clock), []);
  const terminal = readEntry("terminal");
  assert.ok(!listExampleWordsLeft({data: terminal.example.data, animations: []}, terminal).includes("$"));
});

test("a new run starts with a time after the one shown defect", () => {
  // Defect: "+ Action" gave "Let the time run" an empty "Run to", which stopped the picture.
  const targetOf = (data, priorEvents = []) => model.completeEvent(clock, data, {action: "run", targets: []}, undefined, priorEvents).targets;
  assert.deepEqual(targetOf({mode: "clock", start: "09:00"}), ["10:00"]);
  assert.deepEqual(targetOf({mode: "clock", start: "09:00"}, [{action: "run", targets: ["23:30"]}]), ["00:30"]);
  assert.deepEqual(targetOf({mode: "countdown", start: 300}), [0]);
  assert.deepEqual(targetOf({mode: "countdown", start: 300}, [{action: "run", targets: [0]}]), [300], "at its end it starts again");
  assert.deepEqual(targetOf({mode: "stopwatch", start: 0}, [{action: "run", targets: [60]}]), [90]);
});

test("a commit is never moved before the one it follows defect", () => {
  // Defect: "Move earlier" put a commit before its parent, and the picture stopped with a sentence about "c4".
  const limitsOf = (place) => findListLimits(git.dataSchema, history, `commits.${place}`);
  assert.match(limitsOf(1).whyNotBack, /“add search box” follows “first page”/);
  assert.match(limitsOf(0).whyNotOn, /“add search box” follows “first page”/);
  assert.equal(limitsOf(3).whyNotBack, "", "rename menu again follows add search box, which stands two before it");
  assert.match(limitsOf(4).whyNotBack, /“keep both names” follows “rename menu again”/);
  assert.equal(moveFieldItem(history, "commits.4", "commits.1", git.dataSchema), null);
  assert.match(sayWhyStuck(git.dataSchema, history, "commits.4", "commits.1"), /“keep both names” follows/);
  assert.equal(sayWhyStuck(git.dataSchema, history, "commits.3", "commits.2"), "");
  assert.equal(sayWhyStuck(git.dataSchema, history, "commits.4.parents.0", "commits.4.parents.1"), "", "the two it follows may change places");
  assert.deepEqual(moveFieldItem(history, "commits.3", "commits.2", git.dataSchema).commits.map(({id}) => id), ["c1", "c2", "c4", "c3", "c5"]);
  assert.equal(findListLimits(readEntry("flowchart").dataSchema, readEntry("flowchart").example.data, "nodes.1").whyNotBack, "", "a list nothing follows in has no such reason");
});

test("a commit moved or removed leaves no other one hanging defect", () => {
  // Defect: a commit whose neighbour was deleted, and one put on a branch without commits, had no line at all.
  const scene = makeScene(history, git.example.events);
  assert.deepEqual(readParents(history), {c1: [], c2: ["c1"], c3: ["c2"], c4: ["c2"], c5: ["c4", "c3"]});
  const without = model.changeSceneContent(git, scene, removeFieldItem(history, "commits.1", git.dataSchema)).data;
  assert.deepEqual(readParents(without), {c1: [], c3: ["c1"], c4: ["c1"], c5: ["c4", "c3"]});
  assert.deepEqual(readParents(changeCommits(scene, history.commits.filter(({id}) => id !== "c3"))).c5, ["c4"], "c2 is behind c4 already: no second line to it");
  const moved = changeCommits(scene, history.commits.map((commit) => (commit.id === "c4" ? {...commit, branch: "tidy-up"} : commit)));
  assert.deepEqual(readParents(moved).c4, ["c3"], "on a branch with commits it follows the last of them");
  const lone = changeCommits(scene, history.commits.map((commit) => (commit.id === "c2" ? {...commit, branch: "main"} : commit)));
  assert.deepEqual(readParents(lone).c4, ["c2"], "the one after it keeps its line");
  const parted = changeCommits(scene, history.commits.map((commit) => (commit.id === "c2" ? {...commit, parents: []} : commit)));
  assert.deepEqual(readParents(parted).c2, [], "a line the person took away stays away");
});

test("a new commit follows the one it was added beside defect", () => {
  // Defect: a commit added on another branch hung on nothing.
  const scene = makeScene(history, git.example.events);
  const beside = model.changeSceneContent(git, scene, addBeside(history, "commits.2", "message", git.dataSchema).data).data;
  assert.equal(beside.commits[3].message, "New");
  assert.deepEqual(readParents(beside)[beside.commits[3].id], ["c3"]);
  const branched = {...history, branches: [...history.branches, "hotfix"]};
  const added = model.changeSceneContent(git, makeScene(branched, git.example.events), {...branched, commits: [...branched.commits, {id: "c6", branch: "hotfix", message: "New"}]}).data;
  assert.deepEqual(readParents(added).c6, ["c5"]);
});

test("what a commit follows is chosen in its bar and shown in its box defect", () => {
  // Defect: no merge and no parent could be made with the mouse, and the box said "0 of at most 2" beside a drawn line.
  const [follows, branch] = listPickedChoices(git.dataSchema, history, "commits.3");
  assert.deepEqual([follows.title, follows.value, branch.value], ["Follows", ["c2"], "search"]);
  assert.deepEqual(follows.optionList.map(({label}) => label), ["first page", "add search box", "rename menu"], "only commits before it");
  const merged = writePickedChoice(history, follows, "c3");
  assert.deepEqual(merged.commits[3].parents, ["c2", "c3"]);
  const [again] = listPickedChoices(git.dataSchema, merged, "commits.3");
  assert.deepEqual(writePickedChoice(merged, again, "c1").commits[3].parents, ["c2", "c1"], "a third takes the place of the last");
  assert.deepEqual(writePickedChoice(history, listPickedChoices(git.dataSchema, history, "commits.3")[0], "c2").commits[3].parents, [], "none at all is kept as none");
  assert.deepEqual([3, 1, 0].map((place) => listShownFollowed(git.dataSchema, history, `commits.${place}.parents`)), [["c2"], ["c1"], []], "the form's box shows each drawn line");
  assert.equal(listShownFollowed(git.dataSchema, history, "branches"), undefined);
  assert.deepEqual(listUnfollowable(git.dataSchema, history, "commits.3.parents"), ["c4", "c5"], "itself and the later ones are not offered");
});

test("HEAD and a branch's tag have names of their own", () => {
  const scene = makeScene(history, git.example.events.slice(0, 4).map(({animation, ...event}) => event));
  assert.equal(sayStep(git.dataSchema, scene, "animations.0.events.3", git.actions), "HEAD");
  assert.equal(sayStep(git.dataSchema, scene, "animations.0.events.1", git.actions), "Tag of main");
  assert.equal(git.actions.head.pull_hint, "Pull it onto another commit.");
});
