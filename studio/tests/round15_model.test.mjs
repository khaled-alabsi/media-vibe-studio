// Features: the page's rules of round 15 (the stage): the timeline's numbers (scenes laid end to end, animations inside, the animation before and after
// one), the groups of the tool picker (every tool of the program is in exactly one), the bar's tools (the most used first), and how long ago a
// project changed in words.
// Run: node --test studio/tests/round15_model.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {readdirSync} from "node:fs";
import path from "node:path";
import {fileURLToPath} from "node:url";
import * as model from "../web/src/project_model.js";
import {listBarTools, QUICK_TOOL_COUNT} from "../web/src/bar_tools.js";
import {sayChangedAgo} from "../web/src/time_words.js";
import {buildTimeline, listSceneAnimations, sayPlayTime, stepAnimation} from "../web/src/timeline_model.js";
import {findToolGroup, groupTools, OTHER_GROUP, TOOL_GROUPS} from "../web/src/tool_groups.js";

const TEMPLATE_DIR = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../../renderer_web/templates");

const sceneOf = (template, wordsList) => ({id: `s-${template}`, template, title: template, animations: wordsList.map((words) => ({words}))});

test("a scene's animations follow one another, each as long as its words and the pause after it", () => {
  const animationList = listSceneAnimations(sceneOf("pie", ["one two three", "four five six seven eight nine"]), null);
  assert.equal(animationList.length, 2);
  assert.equal(animationList[0].start, 0);
  assert.ok(Math.abs(animationList[1].start - animationList[0].seconds) < 1e-9, "the second animation starts where the first ends");
  assert.ok(animationList[1].seconds > animationList[0].seconds, "more words take longer");
});

test("a scene's timing from the live view replaces the page's estimate", () => {
  const scene = sceneOf("pie", ["one two three"]);
  const timed = listSceneAnimations(scene, {animations: [{start: 0, end: 4}]});
  assert.ok(Math.abs(timed[0].seconds - (4 + model.ANIMATION_GAP_SECONDS)) < 1e-9);
});

test("the timeline lays the scenes end to end and its total is their sum", () => {
  const project = {scenes: [sceneOf("pie", ["a b c", "d e f"]), sceneOf("tree", ["g h i j k l m n"])]};
  const timeline = buildTimeline(project, [null, null]);
  assert.equal(timeline.sceneList.length, 2);
  assert.equal(timeline.sceneList[0].start, 0);
  assert.ok(Math.abs(timeline.sceneList[1].start - timeline.sceneList[0].seconds) < 1e-9);
  assert.ok(Math.abs(timeline.total - (timeline.sceneList[0].seconds + timeline.sceneList[1].seconds)) < 1e-9);
});

test("a scene with no animations still has one block of the empty animation's length", () => {
  const timeline = buildTimeline({scenes: [{id: "s", template: "pie", title: "x", animations: []}]}, [null]);
  assert.equal(timeline.sceneList[0].animationList.length, 1);
  assert.equal(timeline.total, model.EMPTY_ANIMATION_SECONDS);
});

test("the animation after and the animation before pass from one scene to the next and stop at the ends", () => {
  const project = {scenes: [sceneOf("pie", ["a", "b"]), sceneOf("tree", ["c"])]};
  const timeline = buildTimeline(project, [null, null]);
  assert.deepEqual(stepAnimation(timeline, 0, 1, 1), {sceneIndex: 1, animationIndex: 0});
  assert.deepEqual(stepAnimation(timeline, 1, 0, -1), {sceneIndex: 0, animationIndex: 1});
  assert.equal(stepAnimation(timeline, 0, 0, -1), null);
  assert.equal(stepAnimation(timeline, 1, 0, 1), null);
});

test("the play time says minutes and seconds of the second and of the total", () => {
  assert.equal(sayPlayTime(7.9, 81), "0:07 / 1:21");
  assert.equal(sayPlayTime(-3, 0), "0:00 / 0:00");
});

test("every web tool of the program is the home of exactly one use case of the tool picker", () => {
  const programTools = readdirSync(TEMPLATE_DIR).filter((name) => name.endsWith(".contract.json")).map((name) => name.replace(".contract.json", ""));
  assert.ok(programTools.length >= 43, `the program has ${programTools.length} tools`);
  const missing = programTools.filter((name) => findToolGroup(name) === OTHER_GROUP);
  assert.deepEqual(missing, [], `these tools are the home of no use case of tool_groups.json: ${missing.join(", ")}`);
  const homes = TOOL_GROUPS.flatMap((group) => group.homeTools);
  assert.equal(new Set(homes).size, homes.length, "no tool is the home of two use cases");
});

test("the groups of a catalogue keep the picker's order and leave out the empty ones", () => {
  const groups = groupTools([{name: "pie"}, {name: "chapter"}, {name: "brand_new_tool"}]);
  assert.deepEqual(groups.map((group) => group.name), ["Numbers, shares and rankings", "Titles, section cards and plain text", OTHER_GROUP]);
});

test("the bar offers the tools the project uses most first, then the usual ones, six in all", () => {
  const names = ["chalkboard", "text_card", "pie", "flowchart", "terminal", "map", "tree", "matrix"];
  const project = {scenes: ["tree", "pie", "matrix", "pie", "tree", "pie"].map((template) => ({template}))};
  const list = listBarTools(project, names);
  assert.deepEqual(list.slice(0, 3), ["pie", "tree", "matrix"]);
  assert.equal(list.length, QUICK_TOOL_COUNT);
  assert.equal(new Set(list).size, list.length, "no tool twice");
  assert.deepEqual(listBarTools({scenes: []}, names), ["chalkboard", "text_card", "pie", "flowchart", "terminal", "map"]);
});

test("how long ago a project changed is said in minutes, hours and days, and a date after a month", () => {
  const now = Date.parse("2026-11-26T12:00:00Z");
  const before = (seconds) => new Date(now - seconds * 1000).toISOString();
  assert.equal(sayChangedAgo(before(20), now), "just now");
  assert.equal(sayChangedAgo(before(60 * 5), now), "5 minutes ago");
  assert.equal(sayChangedAgo(before(3600), now), "1 hour ago");
  assert.equal(sayChangedAgo(before(86400 * 2), now), "2 days ago");
  assert.match(sayChangedAgo(before(86400 * 90), now), /^on /);
  assert.equal(sayChangedAgo("not a time", now), "");
});
